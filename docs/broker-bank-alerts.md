# Broker bank verification alerts

## What a broker sees

- After TrustKeyper approval, add a payout bank in Payments. Pending verification keeps the broker workspace locked.
- When the provider confirms the destination, the broker can open the workspace. Home → Notifications → Payments shows **Payout bank verified**. Opening the alert marks it read and opens Payments.
- A verified bank has no refresh action. Opening the workspace reads the saved server decision and checks permissions. The app never treats a local flag as authorization.
- During an eligible bank replacement, the previous destination is disabled. A newly verified replacement produces a new alert. Some older Route banks still require support to change the destination. Keep the existing safeguards for open payments, refunds and unsettled transfers.

## Delivery and safety

- The authenticated bank-status request uses preferSaved. While the pending desk is visible, it can request a saved-only snapshot every minute for up to 30 minutes. This never calls Razorpay. The recovery worker owns bounded provider checks for pending registrations and changes. Payment execution still checks the actual destination.
- Only first activation or a newly verified replacement writes a new bankNotice and bankNoticeMs on the private beneficiary. Existing verified accounts are not backfilled. The app derives the latest notification from the authenticated timestamp and stores its read receipt per broker.
- The activation transaction writes three server-only tkLiveBankNotices documents for the same event. Each channel is claimed independently and checked against the active destination, profile, owner and payment hold. Only matching, verified Firebase Auth contacts qualify. The SMS path supports Indian mobile numbers, consistent with live bank onboarding.
- Provider acceptance is not proof of delivery. Inspect the state field for accepted, rejected, uncertain, no_verified_contact, superseded, expired, directory_unavailable, awaiting_device, no_device, unconfigured or disabled. Disabled channels are skipped before contact lookup and never replayed. Never log destination data or raw provider responses. A changed or suspended beneficiary invalidates queued alerts.
- Email uses the same [Resend idempotency key](https://resend.com/docs/dashboard/emails/idempotency-keys) on retry. SMS timeouts or ambiguous sends stay uncertain for manual reconciliation. Do not blindly resend. Explicit throttling and pre-send configuration failures can retry. Work expires after six attempts or 12 hours.
- The in-app bell works independently of phone notification permission. Build 71 registers the device during bank entry, before the workspace is available. If the phone prompts, allow notifications. A broker can still submit with notifications off.
- The server sends a visible Firebase Cloud Messaging alert with no bank details, name, identifiers or verification codes. It uses only opted-in devices for the current broker. Signing out, muting Payments, token expiry and switching accounts are checked before delivery. Retry work retains only the devices that failed. A missing device gets two further registration checks.
- The one-minute notification job is separate from the bank check. A push can only prompt a read of authenticated bank status. It never grants access. Tapping a notification can open Notifications and the bank entry opens Payments.
- To test on Android, submit from build 71, wait for submission to finish, then leave the app normally. Using Force stop in Settings prevents delivery until the app is reopened. See [Firebase messaging prerequisites](https://firebase.google.com/docs/cloud-messaging/flutter/receive-messages).

## Release checklist

1. Validate with synthetic providers and the Firestore emulator. Do not test by changing a real bank. Review production release and charge approval before deploying or granting permissions.
2. Preserve production static egress for tkLiveVisits and tkLiveVisitRecovery. Deploy both with the verified-bank transaction changes. Deploy tk2RegisterReminders for authenticated registration and tk2SendReminders for private dispatch first, preserving the reminder schedule and static egress. No provider credentials belong on tk2RegisterReminders or mobile clients.
3. Use the separate keyless tk2-private-alerts identity for the scheduled worker. Confirm the reminder worker can read Firebase Auth users (firebaseauth.users.get), access its private Firestore records, and read only its required messaging secrets. Avoid project-wide secret access. Set TK_BANK_ALERTS to email,push for email and phone alerts at function discovery and runtime. Add sms only after template approval and configuration. The default disables outbound bank messaging. Staging and emulator targets cannot enable live delivery.
4. Bind RESEND_API_KEY for email. Use the existing verified TrustKeyper sender. For [MSG91 Send SMS](https://docs.msg91.com/sms/send-sms), provision MSG91_AUTH_KEY and MSG91_BANK_VERIFIED_TEMPLATE_ID in Secret Manager. The latter must reference a dedicated, approved static template with no variables. Do not reuse an OTP flow.
5. Suggested SMS for approval — “Your payout bank account has been verified and added to TrustKeyper. Open Payments to view it. If you did not request this, contact TrustKeyper support.”
6. Release the updated Flutter client. With a newly approved, consenting broker, confirm tapping the phone alert opens the app and selecting the notification opens Payments, reopen the app and check that no additional sends occur. Confirm delivery separately with each provider. Disable the affected channel if provider configuration is incorrect.
