"""Review real, already-onboarded TrustKeyper recipients. Read-only, outside Firebase."""

import asyncio
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "functions"))

from backend.domain.payments.finance.live_review import review, validate_review
from backend.domain.payments.finance.model import FinanceError, require
from backend.infrastructure.payments.live_route_reader import LiveRouteReader


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "Duplicate input field.")
        result[name] = value
    return result


async def run(args, env):
    expected = ["--project=trustkeyper", "--read-only"]
    use_pipe = args == [*expected, "--private-pipe"]
    require(args == expected or use_pipe, "Explicit Live review target required.")
    for key in ("GCLOUD_PROJECT", "GOOGLE_CLOUD_PROJECT"):
        require(env.get(key, "trustkeyper") == "trustkeyper", "Conflicting Firebase project.")
    require(not any(v for k, v in env.items() if k.endswith("_EMULATOR_HOST")
                    or k == "FUNCTIONS_EMULATOR"), "Production review cannot run in an emulator.")
    source = Path(env.get("TRUSTKEYPER_ROUTE_REVIEW_FILE", ""))
    require(source.is_absolute() and source.is_file() and not source.resolve().is_relative_to(ROOT)
            and source.stat().st_size <= 128 * 1024, "Use a private review file outside the checkout.")
    request = json.loads(source.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    validate_review(request)
    if use_pipe:
        pair = json.loads(sys.stdin.read(1024))
        require(isinstance(pair, list) and len(pair) == 2, "Expected two private credential fields.")
    else:
        pair = [env.get("TRUSTKEYPER_RAZORPAY_LIVE_KEY_ID"), env.get("TRUSTKEYPER_RAZORPAY_LIVE_KEY_SECRET")]
    reader = LiveRouteReader(*pair, env.get("TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256"))
    return await review(reader, request)


def main():
    try:
        report = asyncio.run(run(sys.argv[1:], os.environ))
    except FinanceError as exc:
        # Only domain-owned fixed messages, never provider bodies, paths or arguments.
        print(json.dumps({"completed": False, "reason": exc.message, "payoutAuthorized": False}))
        return 2
    except Exception:
        print(json.dumps({"completed": False, "reason": "Check private inputs and provider access.",
                          "payoutAuthorized": False}))
        return 2
    print(json.dumps(report))
    if any(r["state"] != "verified_provider_destination" for r in report["destinations"]):
        return 1
    if any(s != "provider_settled" for s in report.get("receipt", {}).get("transferStates", [])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
