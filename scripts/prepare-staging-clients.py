"""Create the ignored Android/web Flutter settings from staging Firebase SDK configs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


DEST = Path(__file__).resolve().parents[1] / "apps/flutter_app/tk2_cloud.json"
PROJECT = "trustkeyper-app-staging"
SENDER = "882743913919"
BUCKET = PROJECT + ".firebasestorage.app"
HOST = PROJECT + ".firebaseapp.com"
WEB = "1:882743913919:web:894e5b5ea17338ead4c50a"
ANDROID = "1:882743913919:android:187b9e9baee7d355d4c50a"
PUBLIC_SETTINGS = {
    "TK2_FIREBASE_PROJECT_ID": PROJECT,
    "TK2_FIREBASE_SENDER_ID": SENDER,
    "TK2_FIREBASE_STORAGE_BUCKET": BUCKET,
    "TK2_FIREBASE_AUTH_DOMAIN": HOST,
    "TK2_FIREBASE_APP_ID_WEB": WEB,
    "TK2_FIREBASE_APP_ID_ANDROID": ANDROID,
    "TK2_FIREBASE_APP_ID_IOS": "1:882743913919:ios:0e6387885a884e92d4c50a",
    "TK2_IOS_BUNDLE_ID": "com.trustkeyper.tk2",
    "TK2_WEB_URL": "https://trustkeyper-tk2-staging.web.app/",
}
WEB_KEY = "TK2_FIREBASE_API_KEY"
ANDROID_KEY = WEB_KEY + "_ANDROID"


def validate(config):
    if (not isinstance(config, dict)
            or config.keys() != PUBLIC_SETTINGS.keys() | {WEB_KEY, ANDROID_KEY}
            or any(config[k] != v for k, v in PUBLIC_SETTINGS.items())
            or any(not isinstance(config[k], str) or not config[k].strip()
                   for k in (WEB_KEY, ANDROID_KEY))):
        raise ValueError("Unexpected staging settings")


def download(platform, app_id):
    cli = shutil.which("firebase")
    if not cli:
        raise FileNotFoundError("Firebase CLI missing")
    with tempfile.TemporaryDirectory(prefix="tk-staging-") as directory:
        result = subprocess.run(
            [cli, "apps:sdkconfig", platform, app_id, "--project", PROJECT,
             "--non-interactive", "--json", "--out", "client.json"],
            cwd=directory, capture_output=True, timeout=90, check=False)
        return read_result(result, Path(directory) / "client.json")


def read_result(result, path):
    # On Windows, some Node versions abort during libuv shutdown after the CLI
    # has written both outputs. Require complete, matching results in all cases.
    if result.returncode and not (
        sys.platform == "win32" and result.returncode == 0xC0000409
        and b"Assertion failed: !(handle->flags & UV_HANDLE_CLOSING)" in result.stderr
    ):
        raise ValueError("Firebase CLI failed")
    response = json.loads(result.stdout)
    content = path.read_text(encoding="utf-8")
    if (not isinstance(response, dict) or response.get("status") != "success"
            or not isinstance(response.get("result"), dict)
            or response["result"].get("fileContents") != content):
        raise ValueError("Incomplete Firebase CLI response")
    return json.loads(content)


def prepare(dest=DEST, fetch=download):
    if dest.is_symlink():
        raise ValueError("Symlink refused")
    if dest.exists():
        validate(json.loads(dest.read_text(encoding="utf-8-sig")))
        return "Verified existing"
    web = fetch("WEB", WEB)
    android = fetch("ANDROID", ANDROID)
    info = android["project_info"]
    if ((web["projectId"], web["appId"], web["authDomain"], web["storageBucket"],
         str(web["messagingSenderId"])) != (PROJECT, WEB, HOST, BUCKET, SENDER)
            or (info["project_id"], info["storage_bucket"], str(info["project_number"]))
            != (PROJECT, BUCKET, SENDER)):
        raise ValueError("Wrong Firebase app")
    client, = [c for c in android["client"]
               if c["client_info"]["mobilesdk_app_id"] == ANDROID
               and c["client_info"]["android_client_info"]["package_name"] == "com.trustkeyper.mobile"]
    key, = client["api_key"]
    config = {**PUBLIC_SETTINGS, WEB_KEY: web["apiKey"], ANDROID_KEY: key["current_key"]}
    validate(config)
    with dest.open("x", encoding="utf-8") as output:
        dest.chmod(0o600)
        json.dump(config, output, indent=2)
        output.write("\n")
    return "Created"


if __name__ == "__main__":
    try:
        print(prepare(), "Android and web staging settings in the ignored tk2_cloud.json.")
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        sys.exit("Setup failed. Check Firebase CLI login and staging read access. "
                 "If tk2_cloud.json has custom settings, move it aside and rerun.")
