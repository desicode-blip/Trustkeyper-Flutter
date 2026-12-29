import importlib.util
import json
from pathlib import Path
import subprocess

import pytest


root = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("clients", root / "scripts/prepare-staging-clients.py")
clients = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clients)


def sample(platform, app_id):
    if platform == "WEB":
        return {"projectId": clients.PROJECT, "storageBucket": clients.BUCKET,
                "authDomain": clients.HOST, "messagingSenderId": clients.SENDER,
                "appId": app_id, "apiKey": "web-fixture"}
    return {
        "project_info": {"project_id": clients.PROJECT, "storage_bucket": clients.BUCKET,
                         "project_number": clients.SENDER},
        "client": [{"client_info": {"mobilesdk_app_id": app_id,
                                    "android_client_info": {"package_name": "com.trustkeyper.mobile"}},
                    "api_key": [{"current_key": "android-fixture"}]}],
    }


def test_client_config_reusable_and_matches_template(tmp_path):
    dest = tmp_path / "tk2_cloud.json"
    clients.prepare(dest, sample)
    settings = json.loads(dest.read_text())
    assert settings.keys() == json.loads(clients.DEST.with_name("tk2_cloud.example.json").read_text()).keys()
    assert settings[clients.WEB_KEY] == "web-fixture"
    assert settings[clients.ANDROID_KEY] == "android-fixture"
    assert clients.prepare(dest, lambda *_: pytest.fail("unexpected network call")) == "Verified existing"


@pytest.mark.parametrize("change", ["project", "app", "missing_key", "package", "ambiguous"])
def test_reject_mixed_or_incomplete_clients(tmp_path, change):
    def fetch(platform, app_id):
        data = sample(platform, app_id)
        if platform == "WEB":
            if change == "project":
                data["projectId"] = "trustkeyper"
            if change == "app":
                data["appId"] = "other"
            if change == "missing_key":
                data["apiKey"] = ""
        elif change == "package":
            data["client"][0]["client_info"]["android_client_info"]["package_name"] = "wrong"
        elif change == "ambiguous":
            data["client"] *= 2
        return data

    dest = tmp_path / "tk2_cloud.json"
    with pytest.raises(ValueError):
        clients.prepare(dest, fetch)
    assert not dest.exists()


def test_custom_settings_preserved(tmp_path):
    dest = tmp_path / "tk2_cloud.json"
    dest.write_text('{"TK2_EMULATOR_HOST":"localhost"}')
    with pytest.raises(ValueError):
        clients.prepare(dest, sample)
    assert json.loads(dest.read_text()) == {"TK2_EMULATOR_HOST": "localhost"}


def test_windows_shutdown_requires_two_matching_success_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(clients.sys, "platform", "win32")
    path = tmp_path / "config.json"
    path.write_text("{}")
    result = subprocess.CompletedProcess([], 0xC0000409,
        stdout=json.dumps({"status": "success", "result": {"fileContents": "{}"}}).encode(),
        stderr=b"Assertion failed: !(handle->flags & UV_HANDLE_CLOSING)")
    assert clients.read_result(result, path) == {}
    result.returncode = 1
    with pytest.raises(ValueError):
        clients.read_result(result, path)
    result.returncode = 0
    path.write_text('{"invalid":true}')
    with pytest.raises(ValueError):
        clients.read_result(result, path)
