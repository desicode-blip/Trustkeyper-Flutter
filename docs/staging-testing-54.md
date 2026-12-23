# TrustKeyper staging test guide for Android build 54

This is the same TrustKeyper app, package `com.trustkeyper.mobile`. Use the
development-signed APK for an in-place update of the verified USB build 53.
Keep that installation and its data. The Play track and Internal App Sharing
use different certificates. [Android sign-in notes](android-phone-auth-staging.md)
cover the unresolved Play delivery and production certificate issues.

## First test on the phone

1. Open TrustKeyper. Allow notifications if you want to check background alerts.
   Confirm you can reach Home, Properties, Tenants, Plan and Payments. Close
   and reopen the app. Expect the same signed-in account.
2. Open Plan → Add task. Enter “TEST reminder”, choose today and a time at least
   five minutes ahead using **Any time**, and save. Leave the app using Home.
   A generic reminder should arrive after the selected minute. Tap it and check
   Plan. Reopen the task, mark it complete, and check for duplicate alerts.
3. Add a property manually in Properties. Use “TEST Home 01”, two sample images,
   ₹10,000 rent, ₹20,000 deposit and ₹0 visit fee. Use only controlled test
   numbers. Save once. Change the rent to ₹10,500, reopen the app and check it.
   With connectivity off, confirm a previously saved listing still opens.
   Restore the connection before sharing or uploading photos.
4. Open a fresh property link on a second browser or phone. Verify the new
   price and photos. Check that private unit number, owner number, key
   instructions and notes stay private. Never forward real customer details.
5. Sign in with a different controlled tenant account. Book within the listed
   visiting hours, two to four hours ahead. Expect a free booking without
   checkout, one broker alert and one Plan entry. The visit code is shown
   only to the tenant. At the visit, enter one incorrect code, then the
   correct code. Expect one completed visit and no payout for a free visit.
6. Use another fresh link for a cancellation. Confirm that both sides see the
   updated state. A cancelled or completed visit must not trigger a future
   one-hour reminder. The code works from 24 hours before the visit to 24 hours after it.

## Staging money checks

Use only the Razorpay Test screen and synthetic details. Stop if any checkout
lacks the Test indicator. Never enter a real bank credential, UPI PIN or card.
A profile's **Test payments & payouts** page shows only authorized Test
records. An approved operator prepares scenarios. A participant cannot grant
themselves operator access.

| Scenario | Expected result |
| --- | --- |
| Completed paid visit | Broker gets the captured amount minus the verified gateway fee in paise. The payment screen labels this as a Test allocation. |
| Missing provider fee | Allocation waits for reconciliation. No full-price payout by default. |
| Customer cancels before five minutes | 98% refund using the server's paise rounding. A ₹137 fee returns ₹134.26. |
| Customer cancels at five minutes or later | No refund and no broker share. |
| Broker cancels | Full refund request. Wait for provider confirmation. |
| Customer no-show | After the 15-minute grace period, allocate half in Test. ₹137 gives ₹68.50. |
| Separate rental scenario | Check owner split, explicit fee, release gates and reversal. Manual paid/sent entries do not prove bank settlement. |

The [finance guide](test-finance.md) covers the approval and expense gates.
Live collection and settlement still require business approval, verified
beneficiary onboarding and a separate production release decision.

## How notifications work

The app requests notification permission on entering the broker home. A
phone-authenticated callable registers a private device and up to 128 upcoming
minute slots across the next 30 days. The app refreshes the schedule on local
changes and resume. Profile → Notifications controls the morning hour and
categories. Simultaneous plan items share a reminder. Visit booking,
cancellation and one-hour reminders come from the server. A booking within
61 minutes of the visit gets only its initial alert.

The authenticated staging scheduler runs once per minute. It claims due work
in Firestore transactions, skips obsolete visits, retires invalid tokens and
retries transient failures. The OS controls delivery timing. Generic lock-screen
messages omit addresses, contact details and codes. A notification opens Plan.
An expired device registration needs the app to be opened again. If reminders
fail, check notification permission, the profile toggles, network and the
device clock. Report the build, time, action and visible error with sensitive
details covered. Never send an OTP, visit code or device token.

### Staging delivery permissions

The scheduled function uses the dedicated `tk2-reminder-worker` identity.
Its project role `tk2ReminderDelivery` grants `cloudmessaging.messages.create`,
`datastore.databases.get` for transactions, and `datastore.entities.create`,
`get`, `list` and `update` for Firestore. Those data permissions apply across
staging. The worker code limits its queries to the reminder, visit and broker
records it needs. The identity has `roles/run.invoker` on the private
`tk2sendreminders` service. Scheduler uses an OIDC token for that service.
No downloaded service account key is needed.

If registration succeeds but alerts remain queued, check the worker identity,
the Scheduler caller, the latest run status and messaging permission. A
successful Scheduler invocation alone does not prove delivery. Transient
errors defer the item by three minutes. Plan reminders more than 15 minutes
late are skipped. Set a fresh time for another test.

## Mac and iPhone

Use [the existing Mac instructions](ios-macos-setup.md). After pulling staging,
run `bash scripts/build-ios-staging.sh` for the simulator. Open
`apps/flutter_app/ios/Runner.xcworkspace`, choose scheme `tk2` and the authorized
Apple team. Verify real phone OTP, app restart, push permission and delivery,
deep links, photo upload and the same visit journey on a signed iPhone build.
Keep Apple signing material and APNs keys outside the repository.

## Verification record

On 23 December 2026 the staging APK was built from `90adeb4` with the same
Flutter source as `18349cd`. The backend used `34450d8` plus the mobile reminder
registration fix in `3598d6a` and the worker change in `8b5b20e`.
The changes passed 621 Flutter tests, 538 backend tests, 35 website tests,
28 tooling tests and nine iOS setup tests.
The 573 Python predeploy tests include the 35 website tests.
The 14 focused security rules tests and four native Firestore emulator tests
also passed. The emulator uses synthetic payment and messaging providers.
Run the journey checks with the local emulators, for example

```sh
firebase emulators:exec --project demo-trustkeyper-rules --only auth,firestore,storage "python -m pytest -q tests/backend/emulator/test_broker_journey.py tests/backend/emulator/test_finance_native.py"
```

The Python environment must include the locked backend and test packages.
The reminder data lives in server-only `tk2ReminderDevices` and `tk2VisitAlerts`.
The CLI reported invoker-policy failures on two existing webhooks and the
new authenticated registration callable. After configuring the callable
transport and checking the existing webhook transports, all 20 targeted
functions reported ACTIVE on staging. Unsigned webhook calls returned 400,
signed-out registration and payment calls returned 401, and public access
to the scheduler returned 403. The one-minute scheduler was enabled and had
run successfully. Razorpay Test read-only checks found an accessible transfer
API and one matching webhook each for visits and rent. These checks do not
establish physical notification delivery, live account activation or payout
settlement. Use the hands-on steps above for acceptance.

The OnePlus accepted the ARM64 APK as an in-place update over USB build 53.
The installed file matched the verified build 54 APK. The tester confirmed
the signed-in Home screen and granted notifications. Firebase Android sends
64-bit reminder times in typed objects. The Python endpoint originally
rejected these with HTTP 400. The registration fix decodes those values
before validating the time window, minute boundaries and slot count. Reopen
Plan and reschedule a task if its time passed before registration succeeded.

After the registration and worker fixes, staging accepted a new reminder
for 17:05 IST. The authenticated job ran, the slot left the due queue and
Android recorded a TrustKeyper Plan notification on the OnePlus. A public
request to the worker returned 403. Tapping the notification, iPhone delivery,
visit alerts and the two-account payment journey still need hands-on checks.
