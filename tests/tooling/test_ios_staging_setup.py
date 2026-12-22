"""Local-only iOS configuration repair tests; no Firebase login or network calls."""

import contextlib
import importlib.util
import io
from pathlib import Path
import plistlib
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prepare_ios_staging", ROOT / "scripts/prepare-ios-staging.py")
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class StagingSetupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.destination = self.folder / "GoogleService-Info-TK2.plist"
        self.expected = setup.expected_configuration()
        self.config = {**self.expected, "API_KEY": "synthetic-client-configuration-not-a-real-key"}
        self.downloads = []

    def fetch(self, expected, destination):
        self.assertEqual(expected, self.expected)
        self.downloads.append(destination)
        destination.write_bytes(plistlib.dumps(self.config))

    def test_existing_correct_app_needs_no_network_or_file_changes(self):
        original = plistlib.dumps(self.config)
        self.destination.write_bytes(original)
        self.assertEqual(setup.prepare(self.destination, fetcher=self.fetch), "existing")
        self.assertEqual(self.destination.read_bytes(), original)
        self.assertFalse(self.downloads)
        self.assertFalse(list(self.folder.glob("*.previous-*")))

    def test_clean_checkout_downloads_correct_staging_configuration(self):
        self.assertEqual(setup.prepare(self.destination, fetcher=self.fetch), "downloaded")
        self.assertEqual(plistlib.loads(self.destination.read_bytes()), self.config)
        self.assertEqual(len(self.downloads), 1)
        self.assertFalse(self.downloads[0].exists())
        self.assertFalse(list(self.folder.glob(".tk2-firebase-*")))

    def test_old_mobile_bundle_is_repaired_and_preserved_in_ignored_backup(self):
        previous = plistlib.dumps({**self.config, "BUNDLE_ID": "com.trustkeyper.mobile",
            "GOOGLE_APP_ID": "1:882743913919:ios:a8c6b642121dd325d4c50a"})
        self.destination.write_bytes(previous)
        setup.prepare(self.destination, fetcher=self.fetch)
        self.assertEqual(plistlib.loads(self.destination.read_bytes()), self.config)
        backups = list(self.folder.glob("*.previous-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), previous)
        self.assertEqual(setup.prepare(self.destination, fetcher=self.fetch), "existing")
        self.assertEqual(len(self.downloads), 1)

    def test_truncated_plist_is_repaired_without_asking_for_manual_deletion(self):
        previous = b'<?xml version="1.0"?><plist><dict>'
        self.destination.write_bytes(previous)
        setup.prepare(self.destination, fetcher=self.fetch)
        self.assertTrue(setup.valid_configuration(self.destination.read_bytes(), self.expected))
        self.assertEqual(next(self.folder.glob("*.previous-*")).read_bytes(), previous)

    def test_wrong_download_never_replaces_existing_file(self):
        previous = b"existing local fixture"
        self.destination.write_bytes(previous)
        for field, wrong in [("PROJECT_ID", "trustkeyper"), ("BUNDLE_ID", "com.trustkeyper.mobile"),
            ("GOOGLE_APP_ID", "1:882743913919:ios:a8c6b642121dd325d4c50a"),
            ("STORAGE_BUCKET", "trustkeyper.firebasestorage.app"), ("GCM_SENDER_ID", "123"), ("API_KEY", "")]:
            with self.subTest(field=field):
                def wrong_fetch(expected, destination):
                    destination.write_bytes(plistlib.dumps({**self.config, field: wrong}))
                with self.assertRaisesRegex(setup.SetupError, "does not match"):
                    setup.prepare(self.destination, fetcher=wrong_fetch)
                self.assertEqual(self.destination.read_bytes(), previous)
        self.assertFalse(list(self.folder.glob("*.previous-*")))
        self.assertFalse(list(self.folder.glob(".tk2-firebase-*")))

    def test_failed_download_preserves_local_configuration(self):
        self.destination.write_bytes(b"original")
        def fail(expected, destination):
            raise setup.SetupError("Firebase configuration download failed.")
        with self.assertRaises(setup.SetupError):
            setup.prepare(self.destination, fetcher=fail)
        self.assertEqual(self.destination.read_bytes(), b"original")

    def test_wrong_checked_in_project_or_callback_stops_before_download(self):
        settings = self.folder / "TK2.xcconfig"
        original = setup.SETTINGS.read_text(encoding="utf-8")
        for source in [original.replace("trustkeyper-app-staging", "trustkeyper"),
                       original.replace("app-1-882743913919-ios-0e6387885a884e92d4c50a", "wrong-callback")]:
            settings.write_text(source, encoding="utf-8")
            with self.assertRaisesRegex(setup.SetupError, "inconsistent"):
                setup.prepare(self.destination, settings, self.fetch)
        self.assertFalse(self.downloads)

    def test_cli_request_uses_selected_app_and_explicit_staging_without_printing_output(self):
        path = self.folder / "downloaded.plist"
        def run(command, **options):
            self.assertEqual(command[1:4], ["apps:sdkconfig", "IOS", self.expected["GOOGLE_APP_ID"]])
            self.assertEqual(command[4:7], ["--project", "trustkeyper-app-staging", "--non-interactive"])
            self.assertEqual(command[-2:], ["--out", str(path)])
            self.assertIsNotNone(options["stdout"])
            self.assertIsNotNone(options["stderr"])
            path.write_bytes(plistlib.dumps(self.config))
            return SimpleNamespace(returncode=0)
        with patch.object(setup.shutil, "which", return_value="/usr/local/bin/firebase"), \
             patch.object(setup.subprocess, "run", side_effect=run), contextlib.redirect_stdout(io.StringIO()) as output:
            setup.download_configuration(self.expected, path)
        self.assertEqual(output.getvalue(), "")

    def test_provider_failure_and_unexpected_exceptions_are_redacted(self):
        with patch.object(setup.shutil, "which", return_value="/usr/local/bin/firebase"), \
             patch.object(setup.subprocess, "run", return_value=SimpleNamespace(returncode=1, stderr=b"synthetic-private-diagnostic")):
            with self.assertRaises(setup.SetupError) as error:
                setup.download_configuration(self.expected, self.folder / "missing.plist")
            self.assertNotIn("synthetic-private-diagnostic", str(error.exception))
        with patch.object(setup, "prepare", side_effect=RuntimeError("synthetic-private-diagnostic")), \
             contextlib.redirect_stderr(io.StringIO()) as output:
            self.assertEqual(setup.main(), 1)
        self.assertNotIn("synthetic-private-diagnostic", output.getvalue())


if __name__ == "__main__":
    unittest.main()
