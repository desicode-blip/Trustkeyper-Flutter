#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:-device}"
[[ $# -le 1 && ( "$mode" == simulator || "$mode" == device || "$mode" == ipa ) ]] || {
  echo 'Usage: bash scripts/build-ios-production.sh [device|simulator|ipa]' >&2
  exit 1
}
echo 'Building Runner with the live TrustKeyper Firebase project.'
bash "$root/scripts/bootstrap-macos.sh"
cd "$root/apps/flutter_app"
case "$mode" in
  simulator) flutter build ios --simulator --debug --target lib/main.dart --no-pub
             app=build/ios/iphonesimulator/Runner.app ;;
  device)    flutter build ios --release --no-codesign --target lib/main.dart --no-pub
             app=build/ios/iphoneos/Runner.app ;;
  ipa)       started="$(mktemp)"
             trap 'rm -f "$started"' EXIT
             flutter build ipa --release --target lib/main.dart --no-pub
             app=build/ios/archive/Runner.xcarchive/Products/Applications/Runner.app ;;
esac

python3 - "$app" <<'PY'
from pathlib import Path
import plistlib
import sys

app = Path(sys.argv[1])
info = plistlib.loads((app / "Info.plist").read_bytes())
firebase = plistlib.loads((app / "GoogleService-Info.plist").read_bytes())
expected = plistlib.loads(Path("ios/Runner/GoogleService-Info.plist").read_bytes())
if (info.get("CFBundleIdentifier") != "com.trustkeyper.mobile"
        or firebase.get("BUNDLE_ID") != "com.trustkeyper.mobile"
        or firebase.get("PROJECT_ID") != "trustkeyper"
        or not firebase.get("GOOGLE_APP_ID")
        or firebase["GOOGLE_APP_ID"] != expected["GOOGLE_APP_ID"]):
    raise SystemExit("Unexpected Firebase or Apple app identity. Do not distribute this build.")
print("Production identity checked for", app, "build", info["CFBundleVersion"])
PY
if [[ "$mode" == ipa ]]; then
  python3 "$root/scripts/check-ios-push.py" --production "$app"
  [[ -d build/ios/ipa && -n "$(find build/ios/ipa -name '*.ipa' -type f -newer "$started" -print -quit)" ]] || {
    echo 'Archive created but IPA export failed. Check signing in Xcode Organizer.' >&2
    exit 1
  }
fi
