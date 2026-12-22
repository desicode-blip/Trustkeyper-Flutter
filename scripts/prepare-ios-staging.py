#!/usr/bin/env python3
"""Fetch and atomically validate the existing staging iOS client configuration.

Uses the Firebase CLI's existing login; creates no app, key or cloud resource.
Client API configuration is never printed or checked into source control.
"""

import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4
from xml.parsers.expat import ExpatError

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = ROOT / "apps/flutter_app/ios/Flutter/TK2.xcconfig"
DESTINATION = ROOT / "apps/flutter_app/ios/Runner/GoogleService-Info-TK2.plist"
FIELDS = {
    "PROJECT_ID": "TRUSTKEYPER_FIREBASE_PROJECT_ID",
    "GOOGLE_APP_ID": "TRUSTKEYPER_FIREBASE_APP_ID",
    "BUNDLE_ID": "TRUSTKEYPER_FIREBASE_BUNDLE_ID",
    "STORAGE_BUCKET": "TRUSTKEYPER_FIREBASE_STORAGE_BUCKET",
    "GCM_SENDER_ID": "TRUSTKEYPER_FIREBASE_SENDER_ID",
}


class SetupError(Exception):
    """Only fixed, non-secret diagnostics may reach the terminal."""


def expected_configuration(settings=SETTINGS):
    source = settings.read_text(encoding="utf-8")
    values = dict(re.findall(r"^([A-Z_]+)\s*=\s*([^\r\n]+)$", source, re.MULTILINE))
    values = {key: value.strip() for key, value in values.items()}
    expected = {field: values.get(setting) for field, setting in FIELDS.items()}
    if (expected["PROJECT_ID"] != "trustkeyper-app-staging"
            or expected["BUNDLE_ID"] != "com.trustkeyper.tk2"
            or expected["STORAGE_BUCKET"] != "trustkeyper-app-staging.firebasestorage.app"
            or expected["GCM_SENDER_ID"] != "882743913919"
            or not re.fullmatch(r"1:882743913919:ios:[a-f0-9]{16,40}", expected["GOOGLE_APP_ID"] or "")
            or values.get("TRUSTKEYPER_FIREBASE_AUTH_SCHEME") != "app-" + expected["GOOGLE_APP_ID"].replace(":", "-")):
        raise SetupError("The checked-in staging identity/callback settings are inconsistent.")
    return expected


def valid_configuration(content, expected):
    try:
        value = plistlib.loads(content)
        return (isinstance(value, dict) and isinstance(value.get("API_KEY"), str)
                and bool(value["API_KEY"].strip())
                and all(value.get(key) == wanted for key, wanted in expected.items()))
    except (ValueError, TypeError, plistlib.InvalidFileException, ExpatError, OverflowError):
        return False


def download_configuration(expected, destination):
    cli = shutil.which("firebase")
    if not cli:
        raise SetupError("Install Firebase CLI and sign in with staging access, or supply the matching staging plist.")
    try:
        result = subprocess.run([
            cli, "apps:sdkconfig", "IOS", expected["GOOGLE_APP_ID"],
            "--project", expected["PROJECT_ID"], "--non-interactive", "--out", str(destination),
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise SetupError("Firebase configuration download could not finish; retry after checking CLI login/network access.") from None
    if result.returncode != 0 or not destination.is_file():
        raise SetupError("Firebase configuration download failed. Run firebase login with an account that has staging access, then retry.")


def prepare(destination=DESTINATION, settings=SETTINGS, fetcher=download_configuration):
    expected = expected_configuration(settings)
    if destination.is_symlink():
        raise SetupError("The local staging plist must be a regular file, not a symbolic link.")
    if destination.is_file() and valid_configuration(destination.read_bytes(), expected):
        return "existing"
    # Fetch outside the checkout. A failed/incorrect download never replaces
    # an existing local file, and provider output never reaches stdout/stderr.
    with tempfile.TemporaryDirectory(prefix="trustkeyper-ios-") as directory:
        downloaded = Path(directory) / "GoogleService-Info.plist"
        fetcher(expected, downloaded)
        content = downloaded.read_bytes()
        if not valid_configuration(content, expected):
            raise SetupError("Downloaded Firebase plist does not match the approved staging app/project/bundle.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".tk2-firebase-", dir=destination.parent, delete=False) as staged:
            temporary = Path(staged.name)
            staged.write(content)
            staged.flush()
            os.fsync(staged.fileno())
        if destination.exists():
            backup = destination.with_name(destination.name + ".previous-" + uuid4().hex)
            descriptor = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as file:
                file.write(destination.read_bytes())
        os.replace(temporary, destination)
        destination.chmod(0o600)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return "downloaded"


def main():
    try:
        status = prepare()
    except SetupError as error:
        print("iOS staging setup: " + str(error), file=sys.stderr)
        return 1
    except Exception:
        print("iOS staging setup could not read/write its local configuration. Check file permissions and retry.", file=sys.stderr)
        return 1
    print("Verified " + status + " Firebase configuration for TrustKeyper iOS staging (com.trustkeyper.tk2).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
