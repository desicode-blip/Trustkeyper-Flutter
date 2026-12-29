"""Check a signed Runner.app on macOS. Never print plist contents."""
import argparse
import datetime as dt
from pathlib import Path
import plistlib
import subprocess
import sys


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("--production", action="store_true", help="Expect the live Runner identity")
    args = parser.parse_args()
    app = args.app.resolve()
    if sys.platform != "darwin" or not app.is_dir() or app.suffix != ".app":
        raise SystemExit("Pass the signed .app from Xcode on macOS")

    def run(*args):
        return subprocess.run(args, capture_output=True, check=True).stdout

    try:
        run("/usr/bin/codesign", "--verify", "--strict", str(app))
        signed = plistlib.loads(run("/usr/bin/codesign", "-d", "--entitlements", ":-", str(app)))
        profile = plistlib.loads(run("/usr/bin/security", "cms", "-D", "-i", str(app / "embedded.mobileprovision")))
        info = plistlib.loads((app / "Info.plist").read_bytes())
        config = plistlib.loads((app / "GoogleService-Info.plist").read_bytes())
    except (OSError, subprocess.CalledProcessError, ValueError, plistlib.InvalidFileException):
        raise SystemExit("Check the signature, embedded profile and staging Firebase plist") from None
    try:
        environment = validate(info, config, signed, profile, production=args.production)
    except ValueError as failure:
        raise SystemExit(str(failure)) from None
    target = "production" if args.production else "staging"
    print(f"Signed {target} app and {environment} push entitlement match.")
    print("On iPhone check Profile → Notifications and receive a background Plan reminder.")


if __name__ == "__main__":
    main()
