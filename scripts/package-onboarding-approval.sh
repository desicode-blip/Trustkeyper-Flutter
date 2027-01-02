#!/usr/bin/env bash
# Makes a folder that deploys only approveAfterOnboarding. Deploys nothing itself.
# Usage: bash scripts/package-onboarding-approval.sh [empty output folder]
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$root/build/onboarding-approval}"
[ ! -e "$out" ] || { echo "$out already exists. Give an empty place." >&2; exit 1; }
mkdir -p "$out/functions"
cp -R "$root/functions/backend" "$out/functions/backend"
find "$out" -name __pycache__ -type d -prune -exec rm -r {} +
cp "$root/functions/requirements.txt" "$root/functions/constraints.txt" "$out/functions/"
cp "$root/functions/onboarding_approval_main.py" "$out/functions/main.py"
cat > "$out/firebase.json" <<'J'
{"functions": [{"source": "functions", "codebase": "onboarding-approval", "runtime": "python313", "ignore": ["venv", "__pycache__", "*.pyc"]}]}
J
echo "$out"
