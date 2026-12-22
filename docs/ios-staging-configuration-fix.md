# iOS staging configuration fix — 22 December 2026

The staging bootstrap and iOS preflight now use the existing Firebase iOS app
for `com.trustkeyper.tk2`. The old bootstrap fetched the other staging app,
registered for `com.trustkeyper.mobile`; Xcode then rejected that plist.

## Pull and compile

From a clean checkout of the `staging` branch on the Mac:

```bash
git pull --ff-only origin staging
bash scripts/build-ios-staging.sh
```

The second command prepares dependencies and compiles a debug simulator app.
It uses the pinned Flutter SDK, restores the committed Dart lockfile, fetches
and validates the correct staging plist when needed, installs Pods and selects
`--flavor tk2 --target lib/main_tk2.dart`. There are no manual source/configuration
edits or new Firebase/Apple app registrations in this workflow.

Mac prerequisites remain Flutter 3.38.6, Xcode 26.2+ with its iOS platform,
Python 3, Ruby 3.2+/Bundler and an existing Firebase CLI login with staging
access when a plist must be fetched. An already-valid local plist needs no
download. This does not put provider secrets or a service-account key on the Mac.

For an unsigned device compile, use `bash scripts/build-ios-staging.sh device`.
For an actual signed iPhone run, open `apps/flutter_app/ios/Runner.xcworkspace`,
select the shared `tk2` scheme, the authorized Apple team and the device.
Apple signing/provisioning and first-launch tool setup are local account/tool
prerequisites, not source-code fixes that Aman must implement.

## One set of staging settings

`apps/flutter_app/ios/Flutter/TK2.xcconfig` supplies:

| Setting | Selected value |
| --- | --- |
| Display name | TrustKeyper |
| Bundle ID | `com.trustkeyper.tk2` |
| Firebase project | `trustkeyper-app-staging` |
| Existing Firebase iOS app ID | `1:882743913919:ios:0e6387885a884e92d4c50a` |
| Storage bucket | `trustkeyper-app-staging.firebasestorage.app` |
| Sender | `882743913919` |
| Phone-auth callback | `app-1-882743913919-ios-0e6387885a884e92d4c50a` |
| Entitlements | `Runner/Runner.entitlements`, inherited by Debug/Profile/Release staging modes |

The existing provider app/bundle pairing was present in the staging app inventory
and the committed staging callback configuration. This fix reuses it; no app,
key, project, production configuration or cloud permission was created/changed.

`scripts/prepare-ios-staging.py` reads those settings rather than carrying an
independent hardcoded download ID. It validates project, bundle, Firebase app ID,
bucket, sender and API-key presence before installation. A wrong/truncated old
plist is repaired only after a valid replacement is available; the old file is
preserved in an ignored local backup. A failed or mismatched download leaves
the existing file untouched. CLI output/configuration values are never printed.

The Xcode copy phase independently validates the same identity before bundling
the selected Firebase configuration. The runtime already validates staging on
the shared Flutter iOS entry point. The original Runner target keeps its own
existing production identity; there is no switch to production to avoid a
staging validation failure.

## Verification and limits

- All 28 Node tooling tests passed, including 12 original/staging iOS checks.
- Nine Python setup tests passed: clean checkout, idempotent reuse, old bundle
  repair/backup, truncated plist repair, wrong download preservation, transport
  failure, wrong project/callback rejection, explicit CLI target and redaction.
- Both Mac shell entry points passed Bash syntax checks.
- Ten focused Flutter push-token/platform-parity tests passed; seven native
  XML files parsed and all three Xcode shell phases passed Bash syntax checks.
- No Flutter screens/workflows were forked; there are no Dart changes.

Reproduce the configuration/setup checks from the repository root:

```bash
npm run check:ios
npm run test:tooling
python3 -m unittest discover -s tests/tooling -p test_ios_staging_setup.py -v
```

These checks exercise repository configuration and file/download behavior with
synthetic local fixtures. Xcode, Apple signing and native execution cannot run
on this Windows machine. The final native compile and device/OTP/push checks
must run on the Mac; this receipt does not claim they have already passed.
The existing unrelated full Flutter suite failures remain in the
[finance release receipt](test-finance-release.md).

References: [Flutter iOS flavors](https://docs.flutter.dev/deployment/flavors-ios)
and [Firebase Apple setup](https://firebase.google.com/docs/ios/setup).
