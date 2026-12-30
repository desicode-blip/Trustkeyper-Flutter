# Run the same TrustKeyper app on your Mac and iPhone

**For Aman's current broker app**, use [the live mobile guide](aman-live-mobile.md).
For installation on one connected iPhone run `bash scripts/run-live-ios.sh --iphone`.
Run `bash scripts/run-live-ios.sh` with one simulator open for hot reload.
Choose **Runner** in Xcode for the production app. It uses real accounts.

For isolated test payments, use the shared `tk2` scheme and
`trustkeyper-app-staging` configuration in [Aman's staging setup](staging-access.md).
The [configuration mismatch is fixed](ios-staging-configuration-fix.md).
`bash scripts/build-ios-staging.sh` prepares and compiles the simulator app
using the existing staging app. Its Mac prerequisites are listed below.

## What is shared

Android and iOS build the same `apps/flutter_app/lib` screens, theme, fonts,
validation, repositories and workflows. Staging connects both to Firebase
project `trustkeyper-app-staging`; Android uses `com.trustkeyper.mobile` and
the existing iOS staging identity is `com.trustkeyper.tk2`. Both reach the same
staging UID/records. The original Runner target separately retains its existing
production configuration. For test builds, no new
Firebase/Apple app registration is required.
Native permission prompts, camera/file pickers and keyboards follow their OS.

This repository prepares version **2.0.0+72**. The signed Android build
does not establish acceptance for native iOS changes. Actual iOS compilation,
signing and physical-device acceptance require a Mac/iPhone; Windows cannot
certify them. Current product limitations remain in
`product-requirements-coverage.md`. Staging payment/Route Test proof is recorded
in [the finance release](test-finance-release.md). Live visits run only in
the production configuration. See [production visits](live-visit-release.md).

## Production build for Aman

Follow [the MacBook release checklist](aman-mac-release.md) for signing,
build numbering, TestFlight and manual App Store release.

After the Mac prerequisites below, run these from a clean checkout.

```bash
bash scripts/build-ios-production.sh device
open apps/flutter_app/ios/Runner.xcworkspace
```

The device command compiles an unsigned release and checks the embedded
Firebase identity. Select **Runner** and the existing Apple team to sign
for an iPhone. Enable Push Notifications, Background Modes for remote
notifications and App Attest for the production identifier. Confirm the
production APNs key is configured in Firebase. With signing ready, run
`bash scripts/build-ios-production.sh ipa BUILD_NUMBER` with a fresh numeric
iOS build number to check the archive and exported IPA. No script uploads to Apple. Verify OTP, bank status,
notification delivery on a locked device and visit history before release.

Runner uses `com.trustkeyper.mobile`, `trustkeyper` and `lib/main.dart`.
Use `bash scripts/build-ios-staging.sh` for feature development. Production
reaches real accounts and payments. Keep provider calls, webhook checks,
refunds and transfers in the existing Python services. See the
[shared workspace and payment boundaries](handoff-status.md).

## 1. Install the Mac tools once

- Install Xcode **26.2 or newer** and its iOS platform/simulator components.
- Open Xcode once, finish installation and accept its licence. If command-line
  tools point to the wrong installation, run
  `sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer`.
- Install Flutter **3.38.6** with Dart **3.10.7**, matching Windows. The version
  is pinned in `.flutter-version` and `.fvmrc`. Do not use a newer SDK only on
  the Mac or run `flutter pub upgrade`. If using FVM, run `fvm install` and add
  this project's `.fvm/flutter_sdk/bin` to PATH before setup.
- Install Ruby **3.2+** and Bundler. For Homebrew Ruby, add
  `export PATH="$(brew --prefix ruby)/bin:$PATH"` to your shell setup and run
  `gem install bundler` if `bundle` is absent. System Ruby 2.6 is not used.
- Python 3 must be on PATH. Node.js 22 is only needed for backend/tooling tests.

The resolved Firebase Apple SDK 12.19.0 uses the current Apple toolchain;
see the [Firebase release requirements](https://firebase.google.com/support/release-notes/ios)
and [Flutter iOS setup](https://docs.flutter.dev/platform-integration/ios/setup).

## 2. Clone and prepare for isolated staging tests

```bash
git clone --branch staging https://github.com/desicode-blip/Trustkeyper-Flutter.git
cd Trustkeyper-Flutter
bash scripts/build-ios-staging.sh
open apps/flutter_app/ios/Runner.xcworkspace
```

The script checks Xcode/Ruby/Flutter, prepares the validated staging plist,
downloads iOS engine artifacts, restores committed Dart dependencies, installs
CocoaPods **1.16.2** through Bundler and compiles a debug simulator app. It uses
the Firebase CLI's existing authorized staging login only if the ignored plist
must be fetched/repaired. An already-valid local plist needs no download.
Always open `Runner.xcworkspace`, not `Runner.xcodeproj`. A deployment,
Razorpay secret, Android keystore or service-account file is not needed for
this client build. Provider secrets remain on the backend.

CocoaPods is configured for all existing native plugins; incomplete generated
Swift-package references have been removed. Commit the real `Podfile.lock` and
`Gemfile.lock` after the first successful Mac dependency install. Do not invent
native lockfile versions or delete lockfiles routinely to resolve a build.

## 3. Select Apple's signing team for staging

In Xcode Settings → Accounts, sign in to the authorised Apple Developer account.
Select Runner target → Signing & Capabilities → choose the company's Team and
keep automatic signing. Select the shared **tk2** scheme. Its Debug/Profile/
Release configurations inherit `com.trustkeyper.tk2` and the shared entitlements
from `Flutter/TK2.xcconfig`; no manual bundle/configuration edits are needed.

Push Notifications, Background Modes (fetch/remote notifications) and App Attest
are declared in source. Your Apple app identifier/provisioning profile must
allow those capabilities. A paid Apple Developer team is needed for the full
capability set and distribution. No team ID, certificate or private Apple key
has been guessed or committed. Simulator builds do not require device signing.

## 4. Finish staging APNs once for real phone OTP and push

In the Apple Developer account, create/reuse an APNs authentication key for the
company's team. In Firebase → `trustkeyper-app-staging` → Project settings →
Cloud Messaging → existing `com.trustkeyper.tk2` iOS app, configure the approved
private `.p8` and its key ID/team ID if not already configured. Do this in the
console, never in Git or chat. Do not replace the Google Workspace/Resend DNS
records. APNs setup affects Apple notifications, not email delivery.

The Firebase phone-auth callback URL scheme is already registered. Silent
verification uses APNs; the SDK can use reCAPTCHA when needed. Keep Firebase's
delegate swizzling enabled. See [Apple phone-auth requirements](https://firebase.google.com/docs/auth/ios/phone-auth)
and [Flutter messaging setup](https://firebase.google.com/docs/cloud-messaging/flutter/get-started).
The broker's token registration now waits for APNs before requesting its FCM
token, without registering a token after logout/account switching.

The native callback handler now claims only Firebase's verification callback
before it can become a GoRouter page, including repeated/warm/cold scene events.
If an older build shows `Page Not Found` after reCAPTCHA, rebuild the focused
fix from the Mac; hot reload cannot replace its Swift code. Follow
`ios-phone-otp-callback-fix.md` for the branch, native tests and iPhone checks.
Do not add a page route for the callback, disable verification, or disable all
normal application deep links as a workaround.

Release builds use App Attest in production mode; debug builds keep the existing
debug provider. If Firebase reports an App Check denial, register that Mac/iPhone
debug token privately in the existing project's App Check settings; never commit
it or disable enforcement to conceal a problem. See
[Firebase App Attest setup](https://firebase.google.com/docs/app-check/ios/app-attest-provider).

## 5. Run on the phone

After a signed device build in Xcode, use Show in Finder on the Runner
product. From the repository root run
`python3 scripts/check-ios-push.py "/path/to/Runner.app"`. Use a device
build with an embedded profile. The checker reads the signed entitlements,
expiry, Apple team, push environment and Firebase target locally. No
profile contents are printed. An unsigned simulator cannot prove delivery.

On the iPhone, allow notifications and open Profile → Notifications.
Check again after network or permission changes. A successful registration
means the backend accepted the schedule. Add a Plan task five minutes ahead,
press Home, verify one generic alert, and tap it to confirm Plan opens.

Connect/unlock the iPhone, trust the Mac and enable Developer Mode. Then:

```bash
cd apps/flutter_app
flutter devices
flutter run --flavor tk2 -t lib/main_tk2.dart -d YOUR_IPHONE_DEVICE_ID
```

For a simulator, start Simulator/Device Hub from Xcode and select its device ID.
The staging app uses the staging Firebase backend; use designated test accounts
and harmless fixture documents, not customer data. Do not install the synthetic
`ui_test_main.dart` entry over a real iPhone app: the separate offline package
identity currently applies to Android, not iOS. Fixtures can be used on a
dedicated simulator. Normal phone OTP uses Firebase, not an app-side bypass.

## 6. Check parity and produce an archive

```bash
flutter analyze
flutter test test/push_token_readiness_test.dart test/mobile_platform_parity_test.dart
flutter build ios --simulator --debug --flavor tk2 -t lib/main_tk2.dart
```

The focused checks exercise token ordering/cancellation and the same owner/tenant
document controls under Android and iOS Flutter platform settings. They are not
a substitute for a signed physical iPhone run. The current full-suite record
has 22 existing failures reproduced on unchanged staging, documented in
`test-finance-release.md`; no baseline is regenerated to hide them.

For TestFlight, use Xcode Product → Archive and Organizer's normal distribution
flow for an approved distribution, or `flutter build ipa --release --flavor tk2 -t lib/main_tk2.dart` after signing is configured. Let Xcode's
distribution export select production APNs entitlements from the provisioning
profile; do not hardcode private signing material. Review Apple privacy/store
requirements before distribution, including actual identity/document collection.

On Android and iPhone verify the same account/profile; property draft save and
resume; broker owner/tenant invite; browser OTP and uploads; broker notification
and request states; LinkedIn; agreement review and admin-uploaded signed PDF;
private PDF view/save; repairs, move-in/out and logout/relogin. Check camera,
photo/file permissions both allowed and denied; WhatsApp/SMS/email launch and
cancel; notification permission denied, delayed APNs and cold-start notification
tap. Razorpay Test transfer/refund proof exists; real-money/bank-settlement
acceptance and Live release remain separate approved work.

## Verified before publication

On 15 October 2026, the clean publication checkout passed 257 backend tests
under Node.js 22.23.3, 11 tooling/configuration tests, the web-bootstrap recovery
scenario and all 10 focused Flutter push/shared-platform checks. Flutter analysis
reported no issues. Native property lists, the Xcode project structure and the
Mac shell script were syntax-checked; this is not an Xcode compilation result.
The full Flutter suite's 14 pre-existing document-state clock failures remain
recorded separately; publishing the source does not mark them as passing.
