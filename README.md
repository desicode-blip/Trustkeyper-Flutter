# TrustKeyper — Flutter + Firebase / Python

## Current handoff for Aman

**Install on a connected iPhone** from a current checkout with
`bash scripts/run-live-ios.sh --iphone`. This builds and launches the live
mobile app on the phone. See [CLAUDE.md](CLAUDE.md) for the one-prompt workflow.

**Building for TestFlight or the App Store?** Follow the
[MacBook setup and release checklist](docs/aman-mac-release.md).

**For the app used by real brokers, follow [Aman's live mobile guide](docs/aman-live-mobile.md).**
The Git branch is `staging`. The production mobile app uses `lib/main.dart`,
the **Runner** scheme and Firebase `trustkeyper`. The **tk2** scheme and
the Chrome demo intentionally show different workflows.

On a prepared Mac, open one iPhone simulator and run `bash scripts/run-live-ios.sh`
from the repository root. This uses real accounts and live visit checkout.
Use **TEST** for simulated payments and avoid real customer records while editing.

[Build 72 and the editable project](docs/staging-access.md) covers the
Flutter, Python, website and database sources. The signed
production bundle is attached to the [repository's draft releases](https://github.com/desicode-blip/Trustkeyper-Flutter/releases)
for collaborators with write access. Look for **TrustKeyper 2.0.0 (72)**.

## Earlier staging testing

The complete Python backend, Test payments and owner/broker payout integration are on `staging`.
[Download the signed TrustKeyper Android APK 2.0.0+49](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-finance-2.0.0-49-ca90cbe/TrustKeyper-staging-2.0.0%2B49.apk) or open
[the staging release](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-finance-2.0.0-49-ca90cbe) for its checksum and testing notes.
The [staging web app](https://trustkeyper-tk2-staging.web.app/) is deployed.
See [Aman's staging handoff](docs/staging-access.md) for source checkout, backend status and Mac setup.
Start with [Aman's payment setup guide](AMAN_PAYMENT_SETUP_GUIDE.md) for fee
deductions, generated/provider items, Test access, the Live checklist and the
iOS compile steps. Normal provider fees are deducted through the
merchant balance; no separate manual fee settlement by Aman is required.

## Separate Mac / iPhone setup for TEST payments only

The [staging plist/bundle mismatch is fixed](docs/ios-staging-configuration-fix.md).
The setup selects the existing staging iOS app and repairs an old local plist
automatically. Native Xcode/device acceptance still runs on the Mac.

Clone the `staging` branch of `https://github.com/desicode-blip/Trustkeyper-Flutter.git`, install the
pinned Flutter 3.38.6, Xcode 26.2+ and Ruby 3.2+/Bundler, then run:

```bash
bash scripts/build-ios-staging.sh
open apps/flutter_app/ios/Runner.xcworkspace
```

The script compiles the simulator app. Select the shared `tk2` scheme and your Apple signing team for a signed device run. Follow
[the complete Mac/iOS guide](docs/ios-macos-setup.md), including the staging
Firebase plist and one-time APNs configuration. Both platforms use the same Dart
screens, fonts, workflows and Firebase backend as Android. Native build/device
acceptance is still required; Windows cannot certify an iPhone build.

The supported app is `apps/flutter_app`. Firebase Authentication, Firestore,
Storage, Cloud Functions and Hosting provide its backend and web hosting.
Android, iOS, the owner/tenant document-link website and the admin portal share
the Flutter source. The primary checkout is `D:\Trustkeyper\Project`.

The previous application and its setup have been removed locally. See
`docs/legacy-stack-retirement.md` for the recovery backup and exact scope.
Git history, remote services, DNS, customer data and phone installations were
not deleted by this cleanup.

## Setup

Use Flutter 3.38.6 / Dart 3.10, Python 3.14, Node.js 22 for tooling, Java 17 and the Android SDK. Java 21
is required for the Firebase emulator suite. Add Flutter, Node, Java and the
Firebase CLI to PATH. From the project root:

```powershell
npm run setup:backend
npm run setup:flutter
npm run dev:ui-test
```

`npm run dev:mobile` and `npm run dev:web` use the production entry point. Production
configuration targets Firebase project `trustkeyper`; do not experiment on
customer records. `npm run dev:ui-test` instead launches synthetic offline
fixtures under the separate Android package `com.trustkeyper.mobile.uitest`.
Never replace the original phone installation without an explicit request.

## Verification

```powershell
npm test
npm run analyze
npm run test:flutter
npm run test:rules
npm run build:web
```

Firebase runs the Python entrypoint `functions/main.py`; `functions/requirements.txt`
pins its dependencies. The website API also runs Python. The 89 existing function
names and Flutter payload contracts are preserved. See
[the backend migration guide](docs/python-backend-migration.md) for setup,
verification, source scope and staging release steps.

`tests/backend_reference` retains excluded JavaScript regression fixtures only.
Use `npm run setup:rules` before `npm run test:reference` or `npm run test:rules`.
The root npm manifest only provides commands and has no application dependencies. No pnpm,
Docker/Postgres, Expo or Vercel setup is needed. Emulator tests explicitly use
`demo-trustkeyper-rules`, not the production project.

## Android releases

Private upload signing material is outside the repository at
`$HOME\.trustkeyper\signing\android-upload.json` and its adjacent keystore.
Alternatively set `TRUSTKEYPER_SIGNING_CREDENTIALS_FILE` or pass
`-SigningCredentialsFile`. Do not print or commit its contents.

```powershell
.\scripts\build-flutter-aab.ps1 -VerifySigningOnly
.\scripts\build-testing-release.ps1 -Build 47
```

The build number must match `pubspec.yaml`. The testing-release script runs
tests/analysis, builds web, signs the normal AAB, builds a separate offline
UI Test APK and verifies unchanged application sources. It does not deploy,
upload to Play or install either app. See the current platform guide,
`TESTING.md`, `docs/ios-macos-setup.md` and `docs/handoff-status.md` before release. Historical build-46
binaries are retained locally in `output/releases/build46`; they predate the
version-47 iOS preparation and are not fresh version-47 binaries.

See [project structure and debugging](docs/project-structure.md) for dependency boundaries, feature ownership and tracing commands.

## Project map

- `apps/flutter_app/`: app, shared assets and Flutter tests.
- `functions/`: Python API handlers, domain services and infrastructure adapters.
- `database/`: Firestore/Storage policies and Firestore indexes.
- `tests/`: Python backend, website, emulator and JavaScript reference suites.
- `firebase.json`, `.firebaserc`: environment and deployment configuration.
- `scripts/`: Flutter/Firebase build, verification, device and design utilities.
- `docs/`: product coverage, testing guides and historical build evidence.
- `output/`: ignored local designs, requirements, release evidence and tooling;
  preserve these references when cleaning generated build caches.

Razorpay Route work remains deferred. Other unaccepted states are tracked in
`docs/product-requirements-coverage.md`; removing obsolete code does not
establish full product acceptance.
