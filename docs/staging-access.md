# Staging access for Aman

**Editing the app used by real brokers?** Follow [the live mobile guide](aman-live-mobile.md)
on this same Git branch. Use **Runner** and `lib/main.dart`. The demo and
Firebase staging instructions below intentionally omit the live broker flow.

The complete project is on the [`staging` branch](https://github.com/desicode-blip/Trustkeyper-Flutter/tree/staging), including Flutter, the Python Firebase backend, the Python website API, database policies/indexes, tests and documentation.

For fee deductions, Test access and how each remaining item is obtained/generated,
use [the root payment setup guide](../AMAN_PAYMENT_SETUP_GUIDE.md). The
[iOS plist/bundle mismatch is fixed](ios-staging-configuration-fix.md); setup
now selects and validates the existing staging app automatically.

## Build 72 and the editable project

The signed Android App Bundle is a production artifact from
[`a7ba9b1`](https://github.com/desicode-blip/Trustkeyper-Flutter/commit/a7ba9b1e00748105dee1f486896948255e089fc1).
Sign in to GitHub with repository write access, open
[Releases](https://github.com/desicode-blip/Trustkeyper-Flutter/releases) and
find the draft **TrustKeyper 2.0.0 (72)**. Leave it unpublished. Download
`TrustKeyper-2.0.0-72-production.aab` from its assets. A Git pull retrieves the
source, while the AAB is a separate Play upload. To verify on macOS, run
`shasum -a 256 ~/Downloads/TrustKeyper-2.0.0-72-production.aab`. Expect
`f9dc15b2c7e60ca9faaabdc5f35cd816dc0ea9c2b7ed1d94fa70225e42b4a53c`.

Alternatively, from a Mac with GitHub CLI signed in as a collaborator,
use this command to fetch and verify the exact staging artifact outside
the checkout. It refuses to replace an existing download.

```bash
(
  set -eu
  cd ~/Downloads
  file=TrustKeyper-2.0.0-72-production.aab
  set -C
  gh api -H 'Accept: application/octet-stream' repos/desicode-blip/Trustkeyper-Flutter/releases/assets/965126074 > "$file"
  echo "f9dc15b2c7e60ca9faaabdc5f35cd816dc0ea9c2b7ed1d94fa70225e42b4a53c  $file" | shasum -a 256 -c -
)
```

For a new feature, start a branch from the latest `origin/staging`. Open
the repository root in your editor so it finds the shared launch profiles.
See [the workspace guide](handoff-status.md) and [project map](project-structure.md).

| Edit | Source |
| --- | --- |
| Broker properties, tenants, visits and Plan | `apps/flutter_app/lib/src/tk2/` |
| Shared owner and tenant links, My Visits | `apps/flutter_app/lib/src/tkweb/` |
| Production sign-in and broker access | `apps/flutter_app/lib/src/features/auth/` and `apps/flutter_app/lib/src/features/broker/` |
| Backend and data access | `functions/backend/`, `database/` |
| Website and its separate Python API | `website/`, `website/api/` |

Keep the live broker gate, payment services, Route verification, recovery
and webhook handlers intact. Check the shared screens in the authenticated
workspace with `flutter test test/tk2/production_workspace_test.dart` from
`apps/flutter_app`. Use the Test provider for payment development.

### Quick start without provider credentials

From the repository root with the pinned Flutter SDK, run the following.

```bash
cd apps/flutter_app
flutter pub get --enforce-lockfile
flutter run -d chrome -t lib/main_tk2.dart
```

This runs the broker demo with local data. For iOS staging use the Mac
command below. For Android and the owner/tenant website, sign into the
Firebase CLI with staging access and run the following from the repo root.

```bash
python3 scripts/prepare-staging-clients.py
cd apps/flutter_app
flutter run -d chrome -t lib/main_tk2_web.dart --dart-define-from-file=tk2_cloud.json
```

The setup script reads staging Firebase client settings only. It leaves
existing files untouched and keeps client configuration out of Git. Select
the Android staging profile in VS Code with a dedicated test device. The
Android package name is shared with production, so use a separate device
or emulator. The production entry point `lib/main.dart` uses real accounts.
Do not share signing keys, Firebase login files, bank details or server secrets.

## Earlier APK and staging web testing

- [Download the signed Android APK](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-finance-2.0.0-49-ca90cbe/TrustKeyper-staging-2.0.0%2B49.apk) — TrustKeyper 2.0.0+49, 83.5 MiB.
- [Release assets, checksum and test notes](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-finance-2.0.0-49-ca90cbe). APK Flutter source is `8f61bef`; final backend source is `ca90cbe`, with identical Flutter inputs. See [the verified finance release receipt](test-finance-release.md).
- [Owner/tenant staging web app](https://trustkeyper-tk2-staging.web.app/).
- [Test payments and payouts](https://trustkeyper-tk2-staging.web.app/#payments). Copy your app identity here for reviewed Test access; no client can self-grant finance permissions.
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
bash scripts/build-ios-staging.sh
open apps/flutter_app/ios/Runner.xcworkspace
```

The build script uses the shared `tk2` scheme and broker entry point `lib/main_tk2.dart`. It fetches or repairs the ignored staging Firebase plist through an account that already has staging access and compiles a debug simulator app. Select the authorised Apple signing team for a signed device run. Backend provider secrets and Android signing material are unnecessary. Native compilation and device acceptance still run on the Mac.

## Historical staging backend notes for build 49

Firebase project: `trustkeyper-app-staging`, region `asia-south1`. All 95 functions are active on Python 3.14. The separate website API is Python/Flask on Cloud Run. Seven required indexes are ready. Visit-payment rules are deployed while unrelated live policy is retained; do not overwrite the full live staging rules with repository non-TK2 policy.

App phone OTP uses Firebase with its existing allow-by-default country configuration. Website email OTP works; website SMS is explicitly disabled until MSG91 is configured. Razorpay visit-fee capture, automatic webhook booking and full refund were verified against the actual test provider with synthetic staging records. Test receipt recovery and idempotent refund retry passed. Broker/owner bank payouts and live money require provider/beneficiary readiness and Aman's business/compliance sign-off.

Use different verified phone accounts for broker and tenant. Add a staging property, share its tenant link, choose a visit at least one hour ahead and use Razorpay **test** netbanking → Axis → Success. The private visit code appears only after server capture. Check payment/refund status after an interrupted checkout. Gateway contact fields are synthetic in test mode; the tenant's verified identity stays in Firebase. See [the payment release receipt](visit-payments-release.md), [project structure/debugging](project-structure.md) and [product coverage](product-requirements-coverage.md). Production has not been promoted.
