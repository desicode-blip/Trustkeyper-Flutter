#!/usr/bin/env bash
# Exercise the launcher with synthetic devices and no Xcode, accounts or network.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
fixture="$(mktemp -d)"
cleanup() {
  rm -f -- "$fixture/trace" "$fixture/flutter" "$fixture/bundle" "$fixture/scripts/run-live-ios.sh" \
    "$fixture/scripts/bootstrap-macos.sh" "$fixture/scripts/check-ios-configuration.cjs"
  rmdir "$fixture/apps/flutter_app" "$fixture/apps" "$fixture/scripts" "$fixture"
}
trap cleanup EXIT
mkdir -p "$fixture/scripts" "$fixture/apps/flutter_app"
cp "$root/scripts/run-live-ios.sh" "$fixture/scripts/"
printf '%s\n' '[[ $# == 0 ]]' > "$fixture/scripts/bootstrap-macos.sh"
printf '%s\n' 'process.exit(0)' > "$fixture/scripts/check-ios-configuration.cjs"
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
chmod +x "$fixture/flutter" "$fixture/bundle"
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
echo 'Live iOS launcher checks passed.'
