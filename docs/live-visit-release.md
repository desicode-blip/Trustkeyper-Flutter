# TrustKeyper production visit payments

The visit flow uses real payments. Confirm the active Razorpay website before allowing checkout. The default app and staging builds do not select this screen. Rent, consultancy and owner payouts are separate. Read-only provider checks do not establish that onboarding, refund or settlement writes will succeed. Confirm the first actual registration and settlement with the participating broker before wider rollout.

## Deployment boundaries

- Target only Firebase project `trustkeyper` in Mumbai. Keep the existing Node functions, other merchant subscription and unrelated hosting paths untouched. Do not deploy the entire registry or use the staging configuration.
- Use `tk-live-visits@trustkeyper.iam.gserviceaccount.com` only after approval. The runtime needs Firestore data access and read access to the two dedicated Live API secrets. Do not create a downloadable key. Use a separate authenticated scheduler invocation with no public access.
- Set `TK_LIVE_VISIT_EGRESS=tk-razorpay-egress` during discovery and execution for the two new handlers. Deploy only `tkLiveVisits` and `tkLiveVisitRecovery`. Route all traffic through the existing Mumbai network and subnet of that name. Check the serving revisions, scheduler, secret bindings and NAT with `scripts/razorpay-egress.cjs`. Do not add another address. The runtime checks outbound IP before it uses the provider. Environment flags alone do not attach networking.
- Release the web builds only with explicit approval for both hosting targets. Keep staging separate. Use the pinned Flutter SDK, the committed lockfile and the release order below.
- Confirm default-deny Firestore coverage of all private collections, including `tkLive*` and `tk2Visit*`. The web screen uses authenticated callables. Never make a private review, payment or code document client-writable.
- Package only the backend Python modules, requirements, constraints and `functions/live_visit_main.py` as `main.py` for the two Gen 2 Python 3.13 functions. Use the Firebase-authenticated callable pattern of the existing production services. The recovery worker requires the scheduler service identity and OIDC audience of the exact service URI. Its job is `tk-live-visit-recovery` every five minutes. The optional `TK_PREFLIGHT_UNTIL_MS` is a short-lived read-only check on an empty queue.
- Verify the deployed network and subnet, current revision traffic, denied unauthenticated calls, successful scheduled execution, and the hosted Flutter artifact. A new app-store release is separate.

## Visit checkout on the registered website

Razorpay blocked checkout on the original Firebase hostname. Verify the merchant's approved domains under [Business website details](https://razorpay.com/docs/payments/dashboard/account-settings/business-website-details/). Server egress allowlisting does not authorize a checkout website.

From `apps/flutter_app`, build each origin separately.

```sh
flutter build web --release --no-pub --target lib/main_tk2_web.dart --base-href /visits/ --output build/visit-merchant --dart-define=TK2_LIVE_VISITS=true --dart-define=TK2_LIVE_VISIT_HOST=trustkeyper.com
flutter build web --release --no-pub --target lib/main_tk2_web.dart --base-href / --output build/visit-previous --dart-define=TK2_LIVE_VISITS=true --dart-define=TK2_LIVE_VISIT_HOST=trustkeyper-visits.web.app
```

1. Confirm the current Hosting releases and Firebase Auth domains. Record rollback versions privately. Preserve the complete live `trustkeyper-website` file manifest and configuration. Add the merchant build under `/visits/` only. Keep this subtree in future website releases. Verify the existing home, admin and API routing, the clean URL `/visits?listing=…`, its assets and phone sign-in.
2. Only after the new path works, publish the previous-host build to the separate `trustkeyper-visits` site. Existing app links forward the listing ID. Browser session data and payment references remain on their origin. Test old links with and without an unfinished checkout. The new app build shares the registered URL directly.
3. For an unfinished checkout on the old host, sign in with the same phone in the original browser and use **Check earlier payment**. If debited or the payment status is uncertain, stop and reconcile. Only after confirming there is no payment, use **Close unfinished checkout** then **Continue on trustkeyper.com**. Check existing bookings before paying. A new sign-in can be required.
4. A successful page load does not prove that live checkout or settlement succeeded. Verify the payment record and receipt before confirming a visit.

## Recipient setup and testing

1. Sign in by phone and select **Broker**. New users request a profile with their name. Existing users can add the broker role. TrustKeyper approves broker profiles through the existing process. Paused or unapproved brokers cannot take payments.
2. Individual brokers sign in with their Indian mobile number within 15 minutes of submission. Use the legal name matching PAN and bank, email, individual PAN, account number twice and IFSC. Review the Razorpay terms and consent. The server uses the verified phone and generates the linked account reference. No bank, PAN or OTP belongs in support messages.
3. Select **Check payout status** after verification. The provider must confirm the exact account, activated Route product and one verified active INR bank. The private application record keeps references, consent time, last two digits and a keyed digest for retry. If a response is lost, check status first. Only retry with identical details after a minute. Existing bank changes, blocked applications and ambiguous records require support review. Never reassign an account by name or account order.
4. After **Payouts verified**, enter the property name and fee, create a link and send it to the tenant. Use **My active visit links** to reopen or close a listing. Closing a listing preserves existing receipts. The tenant can select **My bookings** even after closure. List views currently query at most 100 listings and 50 visits per role.
5. The tenant chooses a slot at least an hour ahead within 7 am to 11 pm India time. Verify the displayed amount before checkout. After the visit only, the tenant supplies the four-digit visit code. The broker opens the booking, enters the code and checks the receipt. A transfer can be processed before it settles. Check the provider settlement record and actual bank credit separately.

Manual exception handling remains available for independently reviewed existing recipients in `tkLiveBrokerReviews/{uid}`. See `LiveVisits.verify_broker`. Never create a second mapping to get around a pending or failed verification. Review [composite registration](https://razorpay.com/docs/api/payments/route/create-linked-account-composite), [linked account](https://razorpay.com/docs/api/payments/route/fetch-with-id) and [product](https://razorpay.com/docs/api/payments/route/fetch-product-config) responses privately.

The broker sets a fee on the property. Use two different phone logins. For a ₹10 payment the ordinary completion split after code verification is ₹9.50 and ₹0.50. A tenant cancellation or no-show refunds ₹1 before a ₹5 broker transfer and ₹4 platform share. Broker cancellation refunds ₹10 and waives the next completed paid visit’s broker share. Provider costs reduce platform income. Do not use a ₹1 paid visit because both the [normal refund](https://razorpay.com/docs/api/refunds/create-normal/) and [Route transfer](https://razorpay.com/docs/api/payments/route/create-transfers-payments) have minimum amounts.

## Recovery and rollback

The worker polls provider records every five minutes with backoff. This release does not depend on changing a webhook. Check `tkLiveVisitQueue`, `tkLiveVisitTransfers`, the payment record and the broker receipt together. If a provider response is lost, check status before retrying. A transfer already claimed is never posted again automatically. If no transfer appears, review the original payment and provider evidence privately. Processed transfers and provider-reported settlement are separate from confirmed bank credit. A disputed broker absence needs independent admin review.

For rollback, close new listings and disable new checkouts before reverting hosting. Keep private recovery and receipt access operational until captured visits, pending refunds and transfers have been reconciled. Preserve financial records and the IP reservation. Do not delete previous functions or rotate existing merchant credentials.
