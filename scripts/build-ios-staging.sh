#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[[ $# -le 1 && ( "${1:-simulator}" == simulator || "${1:-}" == device ) ]] || {
  printf '%s\n' 'Usage: bash scripts/build-ios-staging.sh [simulator|device]' >&2
  exit 1
}
echo 'TEST payments only. For the current LIVE mobile app use bash scripts/run-live-ios.sh instead.'
bash "$root/scripts/bootstrap-macos.sh" tk2
cd "$root/apps/flutter_app"
if [[ "${1:-simulator}" == simulator ]]; then
  flutter build ios --simulator --debug --flavor tk2 --target lib/main_tk2.dart --no-pub
else
  flutter build ios --debug --no-codesign --flavor tk2 --target lib/main_tk2.dart --no-pub
fi
printf '%s\n' 'Compiled TrustKeyper for staging. Open ios/Runner.xcworkspace, select tk2 and your Apple team for a signed device run.'
