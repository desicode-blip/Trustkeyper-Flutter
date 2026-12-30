# Aman’s guide to the current TrustKeyper mobile app

For signed iPhone builds, TestFlight and App Store review, use the
[MacBook release checklist](aman-mac-release.md).

The Git branch **staging** contains the production mobile source. The launch
target determines which app runs. **Runner** uses real accounts and live
visit payments. **tk2** uses Firebase staging and Test payments.

## Start on a Mac

For a physical iPhone, connect it, unlock it and trust the Mac. From the
current checkout run `bash scripts/run-live-ios.sh --iphone`. This selects
one physical iPhone and runs a signed release build with the live configuration.
It does not publish anything. For hot reload after installation, use the
debug commands below.

Keep unfinished work in the old checkout. From a parent directory, use a new
folder for a clean copy. Install the [Mac prerequisites](ios-macos-setup.md#1-install-the-mac-tools-once)
including Flutter 3.38.6. Open one iPhone simulator and wait for it to boot.

```bash
git clone --branch staging https://github.com/desicode-blip/Trustkeyper-Flutter.git TrustKeyper-Live
cd TrustKeyper-Live
git fetch origin staging main
git rev-list --left-right --count origin/main...origin/staging
git switch -c feature/aman-mobile origin/staging
open -a Simulator
bash scripts/run-live-ios.sh
```

If you already have edits, compare `git status -sb` and
`git log --oneline --left-right HEAD...origin/staging` before bringing them
across. Avoid resetting or replacing your working files.

The launcher prepares dependencies and prints the revision, **Runner**,
`lib/main.dart` and `trustkeyper`. Press **r** for hot reload after a layout
edit. Stop the previous debug session completely when switching environments.
For a signed iPhone, select the authorized team in **Runner** using
`open apps/flutter_app/ios/Runner.xcworkspace`. Follow the
[production signing steps](ios-macos-setup.md#production-build-for-aman).
Run `flutter devices`, then `bash scripts/run-live-ios.sh DEVICE_ID` with the
exact iPhone ID. A simulator build alone cannot verify device OTP or push.

In VS Code open the repository root, select a mobile device and choose
**TrustKeyper — LIVE mobile** from Run and Debug, even if VS Code remembers
another selection. On Android use a separate development device if a signed
release is installed. App signatures can differ. Avoid uninstalling a working
copy with local data. Chrome opens a different web experience.

## Check your screen before editing

1. Sign in as an authorized production broker. Admin approval and verified
   bank status are required to unlock the workspace. A locked Payments page
   is expected before both checks pass.
2. Look for Home, Properties, Tenants, Plan and Payments. Under Payments,
   look for the payout bank and **Visit payments**. A **Test payments &
   payouts** menu indicates a different launch path. Stop and check the
   selected scheme, entry point and Git revision.
3. Visit creation starts from an available property. The tenant opens a
   shared link on `trustkeyper.com/visits` and can return to My visits.
   The broker uses Plan for the visit code. Checking the UI requires no
   charge, bank edit, refund or transfer.

| Edit | Starting point under `apps/flutter_app/lib/` |
| --- | --- |
| Login and broker access | `main.dart`, `src/core/routing/app_router.dart`, `src/features/broker/presentation/broker_access_gate.dart` |
| Current broker tabs | `src/tk2/production_broker.dart`, `src/tk2/tk2_app.dart` |
| Property, owner and tenant flows | `src/tk2/tk2_listing.dart`, `src/tk2/tk2_owner_setup.dart`, `src/tk2/tk2_tenants.dart` |
| Calendar and visit details | `src/tk2/tk2_plan_screens.dart`, `src/tk2/tk2_visits.dart` |
| Shared links and returning tenants | `main_tk2_web.dart`, `src/tkweb/tkweb_owner.dart`, `src/tkweb/tkweb_tenant.dart`, `src/tkweb/tenant_visits.dart` |

The mobile app uses the deployed Python services. Preserve the approval gate,
live visit gateway, signed webhooks, refunds, Route transfers and static egress.
No payment secrets or Android upload key are needed for layout work. Rent and
consultancy collection have separate release requirements. For payment tests,
use [isolated staging](staging-access.md) and Test mode.

For local regression checks from `apps/flutter_app` run
`flutter test --no-pub test/tk2/production_workspace_test.dart test/broker_access_gate_test.dart test/live_visit_gateway_test.dart test/tk2/tenant_visit_history_test.dart`.
