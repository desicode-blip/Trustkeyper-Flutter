import datetime as dt
from pathlib import Path
import runpy

import pytest

validate = runpy.run_path(str(Path(__file__).parents[2] / "scripts/check-ios-push.py"))["validate"]


def sample():
    bundle = "com.trustkeyper.tk2"
    info = {"CFBundleIdentifier": bundle, "UIBackgroundModes": ["remote-notification"]}
    config = {"BUNDLE_ID": bundle, "PROJECT_ID": "trustkeyper-app-staging"}
    signed = {"com.apple.developer.team-identifier": "TEAM", "application-identifier": "TEAM." + bundle,
              "aps-environment": "development"}
    profile = {"Entitlements": dict(signed), "TeamIdentifier": ["TEAM"], "ExpirationDate": dt.datetime(2100, 1, 1)}
    return info, config, signed, profile


def test_production_identity_is_explicit_and_cannot_mix_with_staging():
    info, config, signed, profile = sample()
    with pytest.raises(ValueError):
        validate(info, config, signed, profile, production=True)
    bundle = "com.trustkeyper.mobile"
    info["CFBundleIdentifier"] = config["BUNDLE_ID"] = bundle
    signed["application-identifier"] = "TEAM." + bundle
    profile["Entitlements"] = dict(signed)
    with pytest.raises(ValueError):
        validate(info, config, signed, profile, production=True)
    config["PROJECT_ID"] = "trustkeyper"
    assert validate(info, config, signed, profile, production=True) == "development"
    with pytest.raises(ValueError):
        validate(info, config, signed, profile)


def test_valid_staging_push_profiles():
    for environment in ("development", "production"):
        info, config, signed, profile = sample()
        profile["Entitlements"]["aps-environment"] = signed["aps-environment"] = environment
        assert validate(info, config, signed, profile) == environment


@pytest.mark.parametrize("index,key,value", [
    (0, "FirebaseAppDelegateProxyEnabled", False), (0, "UIBackgroundModes", []),
    (1, "PROJECT_ID", "other"), (2, "application-identifier", "wrong"),
    (2, "aps-environment", None), (2, "aps-environment", "production"),
    (3, "TeamIdentifier", ["OTHER"]), (3, "ExpirationDate", dt.datetime(2000, 1, 1)),
])
def test_reject_incomplete_signed_app(index, key, value):
    items = sample()
    items[index][key] = value
    with pytest.raises(ValueError):
        validate(*items)
