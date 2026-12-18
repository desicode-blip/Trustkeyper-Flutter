# Staging access for Aman

The complete project is on the [`staging` branch](https://github.com/desicode-blip/Trustkeyper-Flutter/tree/staging), including Flutter, the Python Firebase backend, the Python website API, database policies/indexes, tests and documentation.

## APK and web testing

- [Download the signed Android APK](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-python-2.0.0-47-fbad2f7/TrustKeyper-staging-2.0.0%2B47.apk) — TrustKeyper 2.0.0+47, 83.1 MiB.
- [Release assets, checksum and test notes](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-python-2.0.0-47-fbad2f7). APK source is `fbad2f7`; later commits add documentation only.
- [Owner/tenant staging web app](https://trustkeyper-tk2-staging.web.app/).
- [Website API health](https://tk-web-api-882743913919.asia-south1.run.app/health).

Use a test device or Android profile: the APK uses the existing `com.trustkeyper.mobile` app identity. The APK is a release build signed with the existing upload certificate. Its staging target, signature and ZIP alignment were checked.

## Get the complete source

For a clean checkout:

```bash
git clone --branch staging https://github.com/desicode-blip/Trustkeyper-Flutter.git Trustkeyper
cd Trustkeyper
```

For an existing checkout, fetch first and preserve local changes before switching branches. Do not overwrite local Xcode work or switch to production `main` for this release.

## Mac/iOS compilation

Use the pinned Flutter 3.38.6 and committed Dart lockfile. Follow [staging mobile setup](TRUSTKEEPER2-MOBILE.md) and [Mac/iOS prerequisites](ios-macos-setup.md), then run:

```bash
bash scripts/bootstrap-macos.sh tk2
open apps/flutter_app/ios/Runner.xcworkspace
```

Use the shared `tk2` scheme and broker entrypoint `lib/main_tk2.dart`. Fetch the ignored staging Firebase plist through an account that already has staging access, and select the authorised Apple signing team. Backend provider secrets and Android signing material are not required to compile Flutter on the Mac. The existing iOS preflight failures and actual Xcode/device acceptance remain open; the Android release does not certify iOS.

## Deployed backend and limits

Firebase project: `trustkeyper-app-staging`, region `asia-south1`. All 89 existing functions are active on Python 3.14. The separate website API is Python/Flask on Cloud Run. Seven required indexes are ready. Live TK2 rules were retained after comparison; do not overwrite the full live staging rules with repository non-TK2 policy.

App phone OTP uses Firebase with its existing allow-by-default country configuration. Website email OTP works; website SMS is explicitly disabled until MSG91 is configured. Razorpay remains test-only. Merchant-side automatic test webhook acceptance and the planned visit-fee gateway/payout work are not certified by this deployment. Real-money launch requires Aman's business/compliance sign-off.

See [the verified release receipt](staging-python-release.md), [project structure/debugging](project-structure.md) and [product coverage](product-requirements-coverage.md). Production has not been promoted.
