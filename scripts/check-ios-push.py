"""Check a signed Runner.app on macOS. Never print plist contents."""
import argparse
import datetime as dt
import hashlib
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile


def validate(info, config, signed, profile, *, production=False):
    bundle = "com.trustkeyper.mobile" if production else "com.trustkeyper.tk2"
    project = "trustkeyper" if production else "trustkeyper-app-staging"
    if (info.get("CFBundleIdentifier") != bundle or config.get("BUNDLE_ID") != bundle
            or config.get("PROJECT_ID") != project):
        raise ValueError("Wrong bundle or Firebase project for the selected environment")
    if (info.get("FirebaseAppDelegateProxyEnabled", True) is not True
            or "remote-notification" not in info.get("UIBackgroundModes", [])):
        raise ValueError("Enable Firebase callbacks and remote background notifications")
    environment = signed.get("aps-environment")
    if environment not in ("development", "production"):
        raise ValueError("Enable Push Notifications on the signed app")
    allowed = profile.get("Entitlements", {})
    if allowed.get("aps-environment") != environment:
        raise ValueError("Push environment differs from provisioning profile")
    team = signed.get("com.apple.developer.team-identifier")
    identifier = signed.get("application-identifier", "")
    if (not team or team not in profile.get("TeamIdentifier", [])
            or identifier != allowed.get("application-identifier")
            or not identifier.endswith("." + bundle)):
        raise ValueError("Signed application identity differs from the Apple profile")
    expiry = profile.get("ExpirationDate")
    if not isinstance(expiry, dt.datetime) or expiry.replace(tzinfo=dt.timezone.utc) <= dt.datetime.now(dt.timezone.utc):
        raise ValueError("Renew the provisioning profile")
    return environment


def fresh_ipa(directory, marker):
    started = marker.stat().st_mtime_ns
    files = [p for p in directory.glob("*.ipa") if p.is_file() and p.stat().st_mtime_ns > started]
    if len(files) != 1:
        raise ValueError("Expected one newly exported IPA. Check signing and export in Xcode Organizer.")
    return files[0]


def validate_export(archive, exported, number):
    # Xcode may archive with development signing and re-sign during export.
    old_info, old_config, old_signed, _ = archive
    info, config, signed, profile = exported
    if validate(*exported, production=True) != "production":
        raise ValueError("Export requires production push notifications")
    if (signed.get("get-task-allow") or profile.get("ProvisionedDevices")
            or profile.get("ProvisionsAllDevices") or profile.get("Entitlements", {}).get("get-task-allow")):
        raise ValueError("Use an App Store distribution profile")
    if signed.get("com.apple.developer.devicecheck.appattest-environment") != "production":
        raise ValueError("Enable production App Attest on the exported app")
    if (signed.get("com.apple.developer.team-identifier") != old_signed.get("com.apple.developer.team-identifier")
            or not config.get("GOOGLE_APP_ID") or config["GOOGLE_APP_ID"] != old_config.get("GOOGLE_APP_ID")):
        raise ValueError("Export changed the Apple team or Firebase app")
    if (not info.get("CFBundleShortVersionString")
            or info["CFBundleShortVersionString"] != old_info.get("CFBundleShortVersionString")
            or info.get("CFBundleVersion") != number or old_info.get("CFBundleVersion") != number):
        raise ValueError("Archive and IPA must match the requested build and version")


def signed_app(app):

    def run(*args):
        return subprocess.run(args, capture_output=True, check=True).stdout

    try:
        run("/usr/bin/codesign", "--verify", "--strict", str(app))
        signed = plistlib.loads(run("/usr/bin/codesign", "-d", "--entitlements", ":-", str(app)))
        profile = plistlib.loads(run("/usr/bin/security", "cms", "-D", "-i", str(app / "embedded.mobileprovision")))
        info = plistlib.loads((app / "Info.plist").read_bytes())
        config = plistlib.loads((app / "GoogleService-Info.plist").read_bytes())
    except (OSError, subprocess.CalledProcessError, ValueError, plistlib.InvalidFileException):
        raise ValueError("Check the signature, embedded profile and Firebase plist") from None
    return info, config, signed, profile


def check_export(archive, marker, number):
    ipa = fresh_ipa(Path("build/ios/ipa"), marker)
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(ipa), folder], check=True, capture_output=True)
        apps = list((Path(folder) / "Payload").glob("*.app"))
        if len(apps) != 1:
            raise ValueError("Expected one exported iOS app")
        validate_export(archive, signed_app(apps[0]), number)
    print(f"App Store IPA verified locally. Upload manually with Transporter.\n{ipa.resolve()}")
    print(f"SHA-256 {hashlib.sha256(ipa.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("--production", action="store_true", help="Expect the live Runner identity")
    parser.add_argument("--export-after", type=Path, help="Check an IPA created after this marker from apps/flutter_app")
    parser.add_argument("--build-number", help="Expected iOS build number")
    args = parser.parse_args()
    app = args.app.resolve()
    if sys.platform != "darwin" or not app.is_dir() or app.suffix != ".app":
        raise SystemExit("Pass the signed .app from Xcode on macOS")
    if args.export_after and (not args.production or not args.build_number):
        parser.error("IPA verification requires --production and --build-number")
    try:
        archive = signed_app(app)
        environment = validate(*archive, production=args.production)
        if args.export_after:
            check_export(archive, args.export_after, args.build_number)
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("Could not read the new IPA. Check export and available disk space.") from None
    except ValueError as failure:
        raise SystemExit(str(failure)) from None
    target = "production" if args.production else "staging"
    print(f"Signed {target} archive uses {environment} push." if args.export_after else
          f"Signed {target} app and {environment} push entitlement match.")
    print("On iPhone check Profile → Notifications and receive a background Plan reminder.")


if __name__ == "__main__":
    main()
