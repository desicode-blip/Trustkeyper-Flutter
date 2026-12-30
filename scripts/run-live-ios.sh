#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode=debug
if [[ "${1:-}" == --iphone ]]; then
  mode=iphone
  shift
fi
if [[ $# -gt 1 || "${1:-}" == -* ]]; then
  echo 'Usage: bash scripts/run-live-ios.sh [--iphone] [exact-ios-device-id]' >&2
  exit 1
fi
echo 'LIVE TrustKeyper • real accounts, data and visit payments. Use staging for tests.'
if command -v node >/dev/null; then
  node "$root/scripts/check-ios-configuration.cjs" >/dev/null
fi
bash "$root/scripts/bootstrap-macos.sh"
cd "$root/apps/flutter_app"

# Physical installs must be explicitly requested. Flutter lists iPads as iOS too.
device="$( {
  printf '['
  flutter devices --machine || exit 1
  if [[ "$mode" == iphone ]]; then
    printf ','
    xcrun xcdevice list --timeout 8 || exit 1
  fi
  printf ']'
} | python3 -c '
import json, sys
mode, requested = sys.argv[1:]
try:
    devices = json.load(sys.stdin)
except ValueError:
    sys.exit("Could not read the device list. Check flutter doctor and Xcode pairing.")
ios = [d for d in devices[0]
       if d.get("targetPlatform") == "ios" and d.get("isSupported") is True
       and d.get("id") and d["id"].lower() != "all"]
if mode == "iphone":
    phones = {d["identifier"].lower() for d in devices[1]
              if d.get("identifier") and d.get("simulator") is False
              and d.get("platform") == "com.apple.platform.iphoneos"
              and (d.get("modelCode") or d.get("modelName") or "").startswith("iPhone")}
    matches = [d for d in ios if d.get("emulator") is False and d["id"].lower() in phones
               and (not requested or d["id"] == requested)]
    if not matches:
        sys.exit("No matching iPhone. Unlock it, trust the Mac, enable Developer Mode and check Xcode pairing.")
    if len(matches) > 1:
        sys.exit("Several iPhones detected. Use --iphone followed by the intended ID from flutter devices.")
elif requested:
    matches = [d for d in ios if d["id"] == requested]
else:
    matches = [d for d in ios if d.get("emulator")]
if len(matches) != 1:
    sys.exit("Open one iPhone simulator or run flutter devices and pass the exact iOS device ID.")
print(matches[0]["id"])
' "$mode" "${1:-}")"

# The pinned Flutter tool selects Runner when no flavor is supplied.
revision="$(git rev-parse --short HEAD 2>/dev/null || echo 'source snapshot')"
echo "Runner • lib/main.dart • trustkeyper • $revision"
# Expose the pinned CocoaPods executable even without a global pod install.
export BUNDLE_GEMFILE="$PWD/ios/Gemfile"
if [[ "$mode" == iphone ]]; then
  # Build for the selected phone so automatic signing can use its provisioning profile.
  bundle exec flutter run --release --no-resident --no-pub --target lib/main.dart -d "$device"
  python3 "$root/scripts/check-ios-push.py" --production build/ios/iphoneos/Runner.app
  echo 'Flutter reported launch on iPhone. Open TrustKeyper again after disconnecting to confirm.'
  exit 0
fi
exec bundle exec flutter run --no-pub --debug --target lib/main.dart -d "$device"
