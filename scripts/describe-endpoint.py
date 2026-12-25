"""Offline API map: inspect registration metadata without initializing Firebase."""

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "functions"))

# Keep offline inspection useful without granting any cloud credentials.
if not any(os.getenv(key) for key in ("GCLOUD_PROJECT", "GOOGLE_CLOUD_PROJECT", "FIREBASE_CONFIG")):
    os.environ["GCLOUD_PROJECT"] = "demo-offline"

from backend.api.registry import endpoints


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "name", nargs="?", help="Exact deployed function name; omit to list all"
    )
    args = parser.parse_args()
    registry = endpoints()
    if args.name and args.name not in registry:
        parser.error("Unknown endpoint; omit the name to list registered endpoints")
    selected = {args.name: registry[args.name]} if args.name else registry
    rows = []
    for name, endpoint in sorted(selected.items()):
        module = endpoint.debug["api_module"]
        rows.append(
            {
                "name": name,
                "trigger": endpoint.kind,
                "source": "functions/" + module.replace(".", "/") + ".py",
                **{
                    key: value
                    for key, value in endpoint.debug.items()
                    if key != "api_module"
                },
                "region": endpoint.settings.get("region"),
            }
        )
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
