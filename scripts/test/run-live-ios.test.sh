#!/usr/bin/env bash
# Exercise the launcher with synthetic devices and no Xcode, accounts or network.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
fixture="$(mktemp -d)"
cleanup() {
  rm -f -- "$fixture/trace" "$fixture/flutter" "$fixture/bundle" "$fixture/xcrun" \
    "$fixture/scripts/check-ios-push.py" "$fixture/scripts/run-live-ios.sh" \
    "$fixture/scripts/bootstrap-macos.sh" "$fixture/scripts/check-ios-configuration.cjs"
  rmdir "$fixture/apps/flutter_app" "$fixture/apps" "$fixture/scripts" "$fixture"
}
trap cleanup EXIT
mkdir -p "$fixture/scripts" "$fixture/apps/flutter_app"
cp "$root/scripts/run-live-ios.sh" "$fixture/scripts/"
printf '%s\n' '[[ $# == 0 ]]' > "$fixture/scripts/bootstrap-macos.sh"
printf '%s\n' 'process.exit(0)' > "$fixture/scripts/check-ios-configuration.cjs"
printf '%s\n' 'import sys' 'assert sys.argv[1:] == ["--production", "build/ios/iphoneos/Runner.app"]' > "$fixture/scripts/check-ios-push.py"
cat > "$fixture/xcrun" <<'STUB'
#!/usr/bin/env bash
[[ "$*" == "xcdevice list --timeout 8" ]] || exit 1
echo "$XCDEVICES"
STUB
cat > "$fixture/flutter" <<'STUB'
#!/usr/bin/env bash
if [[ "$*" == 'devices --machine' ]]; then
  echo "$DEVICES"
else
  echo "$*" > "$TRACE"
fi
STUB
cat > "$fixture/bundle" <<'STUB'
#!/usr/bin/env bash
[[ "$BUNDLE_GEMFILE" == "$PWD/ios/Gemfile" && "$1" == exec ]] || exit 1
shift
exec "$@"
STUB
chmod +x "$fixture/flutter" "$fixture/bundle" "$fixture/xcrun"
export PATH="$fixture:$PATH" TRACE="$fixture/trace"
launcher="$fixture/scripts/run-live-ios.sh"
sim='{"id":"simulator","targetPlatform":"ios","isSupported":true,"emulator":true}'
phone='{"id":"phone","targetPlatform":"ios","isSupported":true,"emulator":false}'
web='{"id":"chrome","targetPlatform":"web-javascript","isSupported":true,"emulator":false}'
export DEVICES="[$sim,$phone,$web]"
bash "$launcher"
[[ "$(cat "$TRACE")" == 'run --no-pub --debug --target lib/main.dart -d simulator' ]]
bash "$launcher" phone
[[ "$(cat "$TRACE")" == 'run --no-pub --debug --target lib/main.dart -d phone' ]]

reject() {
  : > "$TRACE"
  if bash "$launcher" "$@" 2>/dev/null || [[ -s "$TRACE" ]]; then
    echo "Unexpected launch for $*" >&2
    exit 1
  fi
}
reject chrome
reject --flavor tk2
DEVICES="[$phone]" reject
DEVICES="[$sim,$sim]" reject
DEVICES='[]' reject

pad='{"id":"tablet","targetPlatform":"ios","isSupported":true,"emulator":false}'
second='{"id":"other","targetPlatform":"ios","isSupported":true,"emulator":false}'
export XCDEVICES='[
  {"identifier":"PHONE","platform":"com.apple.platform.iphoneos","modelCode":"iPhone17,1","simulator":false},
  {"identifier":"other","platform":"com.apple.platform.iphoneos","modelName":"iPhone 16","simulator":false},
  {"identifier":"tablet","platform":"com.apple.platform.iphoneos","modelCode":"iPad12,1","simulator":false},
  {"identifier":"simulator","platform":"com.apple.platform.iphonesimulator","modelCode":"iPhone17,1","simulator":true}
]'
DEVICES="[$phone,$pad,$web,$sim]" bash "$launcher" --iphone
[[ "$(cat "$TRACE")" == 'run --release --no-resident --no-pub --target lib/main.dart -d phone' ]]
DEVICES="[$phone,$second]" bash "$launcher" --iphone other
[[ "$(cat "$TRACE")" == 'run --release --no-resident --no-pub --target lib/main.dart -d other' ]]
DEVICES="[$sim,$web,$pad]" reject --iphone
DEVICES="[$phone,$second]" reject --iphone
DEVICES="[$phone,$pad]" reject --iphone tablet
DEVICES="[$phone]" reject --iphone all
DEVICES="[$phone]" reject --iphone --flavor
DEVICES='[]' reject --iphone
echo 'Live iOS launcher checks passed.'
