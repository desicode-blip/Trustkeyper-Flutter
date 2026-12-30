import datetime as dt
import os
from pathlib import Path
import plistlib
import runpy

import pytest

scripts = Path(__file__).parents[2] / "scripts"
checks = runpy.run_path(str(scripts / "check-ios-push.py"))
validate = checks["validate"]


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


def release(push):
    info, config, signed, profile = sample()
    bundle = "com.trustkeyper.mobile"
    info.update(CFBundleIdentifier=bundle, CFBundleVersion="73", CFBundleShortVersionString="2.0.0")
    config.update(BUNDLE_ID=bundle, PROJECT_ID="trustkeyper", GOOGLE_APP_ID="sample")
    signed.update({"application-identifier": "TEAM." + bundle, "aps-environment": push,
                   "com.apple.developer.devicecheck.appattest-environment": "production"})
    profile["Entitlements"] = dict(signed)
    return info, config, signed, profile


def test_export_resigns_development_archive_for_distribution():
    checks["validate_export"](release("development"), release("production"), "73")
    with pytest.raises(ValueError, match="production push"):
        checks["validate_export"](release("development"), release("development"), "73")


@pytest.mark.parametrize("index,key,value", [
    (0, "CFBundleVersion", "72"), (0, "CFBundleShortVersionString", "1.0.0"),
    (1, "GOOGLE_APP_ID", "different"), (1, "PROJECT_ID", "trustkeyper-app-staging"),
    (2, "get-task-allow", True), (2, "com.apple.developer.devicecheck.appattest-environment", "development"),
    (3, "ProvisionedDevices", ["sample"]), (3, "ProvisionsAllDevices", True),
])
def test_incorrect_export_is_rejected(index, key, value):
    ipa = release("production")
    ipa[index][key] = value
    with pytest.raises(ValueError):
        checks["validate_export"](release("development"), ipa, "73")


def test_export_must_be_fresh_and_unambiguous(tmp_path):
    marker = tmp_path / "started"
    marker.touch()
    old = tmp_path / "old.ipa"
    old.touch()
    os.utime(old, (50, 50))
    os.utime(marker, (100, 100))
    with pytest.raises(ValueError):
        checks["fresh_ipa"](tmp_path, marker)
    current = tmp_path / "current.ipa"
    current.touch()
    assert checks["fresh_ipa"](tmp_path, marker) == current
    (tmp_path / "another.ipa").touch()
    with pytest.raises(ValueError):
        checks["fresh_ipa"](tmp_path, marker)


def test_export_options_cannot_upload_or_renumber_the_build():
    options = plistlib.loads((scripts / "ExportOptions-AppStore.plist").read_bytes())
    assert options["method"] == "app-store-connect"
    assert options["destination"] == "export"
    assert options["manageAppVersionAndBuildNumber"] is False
