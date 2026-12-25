# TrustKeyper visit payment release candidate

This change is isolated from rent, consultancy and owner payouts. The production release has not been verified by a real transaction. The default app and staging build do not select the Live screens.

## Deployment boundaries

- Target only Firebase project `trustkeyper` in Mumbai. Keep the existing Node functions, other merchant subscription and both existing sites untouched. Do not deploy the entire registry or use the staging configuration.
- Use `tk-live-visits@trustkeyper.iam.gserviceaccount.com` only after approval. The runtime needs Firestore data access and read access to the two dedicated Live API secrets. Do not create a downloadable key. Use a separate authenticated scheduler invocation with no public access.
- Set `TK_LIVE_VISIT_EGRESS=tk-razorpay-egress` during discovery and execution for the two new handlers. Deploy only `tkLiveVisits` and `tkLiveVisitRecovery`. Route all traffic through the existing Mumbai network and subnet of that name. Check the serving revisions, scheduler, secret bindings and NAT with `scripts/razorpay-egress.cjs`. Do not add another address. The runtime checks outbound IP before it uses the provider. Environment flags alone do not attach networking.
- Publish the isolated Flutter web build from `apps/flutter_app/build/live-visits` only to the new site `trustkeyper-visits.web.app` after confirming it belongs to this project, authorizing phone login and verifying the backend. The web entry point is `lib/main_tk2_web.dart` with `TK2_LIVE_VISITS=true` and `TK2_LIVE_VISIT_HOST=trustkeyper-visits.web.app`. The optional native broker entry uses the existing production `lib/main.dart` with the first flag. Do not enable these flags on staging.
- Confirm default-deny Firestore coverage of all private collections, including `tkLive*` and `tk2Visit*`. The web screen uses authenticated callables. Never make a private review, payment or code document client-writable.
- Keep new business disabled until the broker completes Live linked-account onboarding. The provider and an independent reviewer must verify the broker's identity and bank. No broker roles, reviews, bank records or account mappings are seeded by this change.

## Recipient setup and testing

For an already verified broker, record the independent review privately in `tkLiveBrokerReviews/{uid}`. It requires the current verified phone, broker UID, role, Live mode, independent reviewer UID, affirmative approval and ownership verification, and the provider's linked-account, product and settlement-account references. See `LiveVisits.verify_broker` for field names. A trusted operator must verify and provision this record. This is not automated KYC or account creation. Never infer ownership from account order, display name or activation alone. The broker selects **Verify payout account** before sharing a listing. The server checks the product and bank again before checkout and payout.

The broker sets a fee on the property. Use two different phone logins. For a ₹10 payment the ordinary completion split after code verification is ₹9.50 and ₹0.50. A tenant cancellation or no-show refunds ₹1 before a ₹5 broker transfer and ₹4 platform share. Broker cancellation refunds ₹10 and waives the next completed paid visit’s broker share. Provider costs reduce platform income. Do not use a ₹1 paid visit because both the [normal refund](https://razorpay.com/docs/api/refunds/create-normal/) and [Route transfer](https://razorpay.com/docs/api/payments/route/create-transfers-payments) have minimum amounts.

## Recovery and rollback

The worker polls provider records every five minutes with backoff. This release does not depend on changing a webhook. Check `tkLiveVisitQueue`, `tkLiveVisitTransfers`, the payment record and the broker receipt together. If a provider response is lost, check status before retrying. A transfer already claimed is never posted again automatically. If no transfer appears, review the original payment and provider evidence privately. Processed transfers and provider-reported settlement are separate from confirmed bank credit. A disputed broker absence needs independent admin review.

For rollback, close new listings and disable new checkouts before reverting hosting. Keep private recovery and receipt access operational until captured visits, pending refunds and transfers have been reconciled. Preserve financial records and the IP reservation. Do not delete previous functions or rotate existing merchant credentials.
