#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:-device}"
number="${2:-}"
if [[ $# -gt 2 || ( "$mode" != simulator && "$mode" != device && "$mode" != ipa ) ||
      ( $# -eq 2 && ( "$mode" != ipa || ! "$number" =~ ^[1-9][0-9]*$ ) ) ]]; then
  echo 'Usage: bash scripts/build-ios-production.sh [device|simulator|ipa [build-number]]' >&2
  exit 1
fi
echo 'Building Runner with the live TrustKeyper Firebase project.'
if command -v node >/dev/null; then
  node "$root/scripts/check-ios-configuration.cjs" >/dev/null
fi
bash "$root/scripts/bootstrap-macos.sh"
cd "$root/apps/flutter_app"
export BUNDLE_GEMFILE="$PWD/ios/Gemfile"
case "$mode" in
  simulator) bundle exec flutter build ios --simulator --debug --target lib/main.dart --no-pub
             app=build/ios/iphonesimulator/Runner.app ;;
  device)    bundle exec flutter build ios --release --no-codesign --target lib/main.dart --no-pub
             app=build/ios/iphoneos/Runner.app ;;
  ipa)       flutter test --no-pub test/mobile_platform_parity_test.dart test/push_token_readiness_test.dart \
               test/broker_access_gate_test.dart test/tk2/production_workspace_test.dart \
               test/tk2/tenant_visit_history_test.dart test/live_visit_gateway_test.dart \
               test/tk2/visit_payment_repository_test.dart
             number="${number:-$(sed -nE 's/^version: [^+]+\+([0-9]+)[[:space:]]*$/\1/p' pubspec.yaml)}"
             [[ "$number" =~ ^[1-9][0-9]*$ ]] || { echo 'Pass the App Store build number.' >&2; exit 1; }
             started="$(mktemp)"
             trap 'rm -f "$started"' EXIT
             bundle exec flutter build ipa --release --target lib/main.dart --no-pub \
               --build-number="$number" --export-options-plist="$root/scripts/ExportOptions-AppStore.plist"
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
  python3 "$root/scripts/check-ios-push.py" --production "$app" --export-after "$started" --build-number "$number"
fi
