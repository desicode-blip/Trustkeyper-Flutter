# TrustKeyper on Aman's MacBook

Use this guide to edit the mobile app, check a signed iPhone build and release
that same build through TestFlight and App Store Connect. The source branch is
`staging`. The production app runs **Runner** → `lib/main.dart` →
`com.trustkeyper.mobile` → Firebase **trustkeyper**. The **tk2** scheme uses
Test payments. Do not mix the two.

## 1. Get access first

- Use your own Apple account on the TrustKeyper developer team. Ask the team's
  administrator for access to the existing app, signing resources and the
  **App Manager** role if you will submit and release it yourself. A Developer
  can [upload builds](https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds/).
  [Submitting for review](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-app/)
  requires App Manager, Admin or Account Holder.
- In [App Store Connect](https://appstoreconnect.apple.com/), verify the app,
  bundle ID, current version and latest uploaded iOS build. Resolve a missing
  record or access with the team owner before building for distribution.
  Never create a duplicate app or change the bundle ID to get past signing.
- Have the Firebase administrator confirm production APNs configuration for
  this iOS app. App sign-in uses a real broker account. Phone OTP is currently
  limited to Indian numbers. Admin approval and Razorpay bank verification
  are separate checks. No server credentials, bank details, Apple passwords
  or Android signing keys belong in Git, chat or the iOS build.

## 2. Set up once

Install Xcode 26.2 or newer, its iOS SDK and an iPhone simulator. Open Xcode
once to complete setup. Check [Apple's current requirements](https://developer.apple.com/news/upcoming-requirements/)
before uploading. Use Flutter 3.38.6, Ruby 3.2+, Bundler and Python 3.
Node 22 enables the additional project checks. CocoaPods 1.16.2 is installed
locally by the bootstrap script. See [Mac prerequisites](ios-macos-setup.md#1-install-the-mac-tools-once).

For a fresh copy, start in a parent folder. Keep any earlier edits in their
own checkout. If you already have this checkout, fetch and compare first,
then use your existing feature branch or a new branch from current staging.

```bash
git clone --branch staging https://github.com/desicode-blip/Trustkeyper-Flutter.git TrustKeyper-Live
cd TrustKeyper-Live
git fetch --no-tags origin staging main
git rev-list --left-right --count origin/main...origin/staging
git switch -c feature/aman-ios origin/staging
flutter --version
xcodebuild -version
ruby --version
bundle --version
python3 --version
bash scripts/bootstrap-macos.sh
open apps/flutter_app/ios/Runner.xcworkspace
```

In Xcode, add your Apple account under Settings → Accounts. Select **Runner**
as scheme and target. In Signing & Capabilities choose the TrustKeyper team
and automatic signing. Check Debug, Profile and Release. Confirm Push
Notifications, App Attest and Background Modes for remote notifications.
Review Xcode's file changes before committing. Keep signing credentials local.
Retain the committed Dart lockfile and review generated Gemfile.lock and
Podfile.lock after the first successful Mac install.

## 3. Check the app

Run from the repository root. Start one iPhone simulator and wait for it to
boot. The launcher uses the live project and supports hot reload with **r**.

```bash
open -a Simulator
bash scripts/run-live-ios.sh
```

For a physical iPhone, connect and trust the device, enable Developer Mode
and use `flutter devices`. Run `bash scripts/run-live-ios.sh DEVICE_ID`
with the exact iPhone ID. In VS Code select **LIVE mobile** and an iOS device.
See [screen and file map](aman-live-mobile.md#check-your-screen-before-editing).
Use `bash scripts/build-ios-production.sh device` for an unsigned release
compile check. It cannot be installed or submitted as an IPA.

- Verify phone and email OTP, relaunch and the approved broker's bank status.
  Confirm Properties, Tenants, Plan and Payments. Visit creation starts at an
  available property. Payments shows the bank and visit history.
- Test owner invitation and photos, tenant onboarding, returning to My visits,
  visit codes, cancellations and payment status using designated test data in
  [isolated staging](staging-access.md). Keep payment tests in Razorpay Test.
- On a physical iPhone verify a locked-screen reminder and a notification tap.
  Check camera, photos, sharing, return from the browser and the gate pass.
  The live configuration can affect real users. Do not submit sample bank
  details, trigger a charge or change access controls to finish a check.

## 4. Build the reviewed version

Review the Git diff and confirm the intended release commit. Keep Git promotion
to main separate from Apple submission. Record the commit and any local signing
changes. Check the version in `apps/flutter_app/pubspec.yaml` against the iOS
version being submitted. Choose an unused build number above the latest upload
for that version. Android build 72 does not reserve an iOS build number.

```bash
git status --short --branch
git rev-parse HEAD
grep '^version:' apps/flutter_app/pubspec.yaml
printf 'Next iOS build number from App Store Connect: '
read -r IOS_BUILD
bash scripts/build-ios-production.sh ipa "$IOS_BUILD"
```

The script runs focused Flutter tests, builds the signed archive and exports
locally using the supplied build number. It checks the newly exported IPA,
Apple signing team consistency, production push and App Attest entitlements,
Firebase identity and version. Use the exact IPA path and SHA-256 printed on
success. Output is under `apps/flutter_app/build/ios/ipa/`. If a check fails,
fix that issue and rerun. Never pick an older file from that folder.
See [Flutter iOS deployment](https://docs.flutter.dev/deployment/ios).

## 5. Upload, test and release manually

1. Open Apple Transporter on the Mac using the authorized team account.
   Deliver the verified IPA once. Wait for processing and resolve any
   validation or compliance issues. Confirm the version and build in App Store
   Connect. No script in this guide uploads or publishes the app.
2. Assign that build to an [internal TestFlight group](https://developer.apple.com/help/app-store-connect/test-a-beta-version/add-internal-testers/).
   Install it on a real iPhone and repeat the release checks. Confirm production
   sign-in, bank status, links and push. Keep real payments untouched. If code
   changes, upload a new build number and repeat testing.
3. Select the **same tested build** on the iOS version page. Complete screenshots,
   privacy disclosures, review contact, export questions, release notes and
   review access. Arrange a dedicated reviewer account and a working sign-in
   path with the team. Never supply a customer's login or request a real bank
   verification from a reviewer.
4. Choose [Manually release this version](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/select-an-app-store-version-release-option/).
   After review by the team, use **Add for Review**, then **Submit for Review**.
   Once approved and in Pending Developer Release, verify the build again and
   select **Release This Version** when ready. Record the version, build,
   Git commit and Apple status for Ajay.

An iOS upload does not deploy Firebase, change Razorpay or update the web
checkout. Keep these releases separate. Rent and consultancy collection remain
outside this release.
