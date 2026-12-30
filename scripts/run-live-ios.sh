#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -gt 1 || "${1:-}" == -* ]]; then
  echo 'Usage: bash scripts/run-live-ios.sh [exact-ios-device-id]' >&2
  exit 1
fi
echo 'LIVE TrustKeyper • real accounts, data and visit payments. Use staging for tests.'
if command -v node >/dev/null; then
  node "$root/scripts/check-ios-configuration.cjs" >/dev/null
fi
bash "$root/scripts/bootstrap-macos.sh"
cd "$root/apps/flutter_app"

# Never silently choose a physical phone, Chrome, or another connected device.
device="$(flutter devices --machine | python3 -c '
import json, sys
requested = sys.argv[1]
ios = [d for d in json.load(sys.stdin)
       if d.get("targetPlatform") == "ios" and d.get("isSupported")
       and d.get("id")]
if requested:
    matches = [d for d in ios if d["id"] == requested]
else:
    matches = [d for d in ios if d.get("emulator")]
if len(matches) != 1:
    sys.exit("Open one iPhone simulator or run flutter devices and pass the exact iOS device ID.")
print(matches[0]["id"])
' "${1:-}")"

# The pinned Flutter tool selects Runner when no flavor is supplied.
revision="$(git rev-parse --short HEAD 2>/dev/null || echo 'source snapshot')"
echo "Runner • lib/main.dart • trustkeyper • $revision"
# Expose the pinned CocoaPods executable even without a global pod install.
export BUNDLE_GEMFILE="$PWD/ios/Gemfile"
exec bundle exec flutter run --no-pub --debug --target lib/main.dart -d "$device"
