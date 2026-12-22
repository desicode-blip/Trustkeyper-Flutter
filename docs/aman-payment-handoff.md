# Message for Aman — draft, not sent

Start with [the complete setup and generation guide](../AMAN_PAYMENT_SETUP_GUIDE.md).
It includes the app/source links, exact Test steps, fee deductions, how to obtain
each remaining item and a provider support draft.

Aman, the new TrustKeyper rent/consultancy/brokerage and owner/broker payout
workflow is implemented for staging **Razorpay Test mode**. It includes exact
commission/co-owner allocations, held transfers, release gates, reversals,
component refunds, reconciliation and a shared Android/web Test screen. The
test/deployment evidence and remaining provider restrictions are in
`docs/test-finance-release.md`. This is not a Live launch.

For staging testing, please send your **staging app UID** using “Copy my app
identity for Test access” in Test payments. Tell us which Test owner/broker
roles should be assigned to your accounts. Do not send passwords or OTPs.

For Live readiness I need these specific decisions/evidence from you:

1. Confirm the existing Paravent / Trustkeyper Route approval covers rent,
   deposits, broker/visit fees, intended holding periods and any overseas tenant
   payment methods. The merchant and website are already activated/approved;
   no new merchant or repeat KYC is requested. Ask Razorpay to enable composite
   linked-account onboarding in Test mode: our documented synthetic request
   returned HTTP 403 “Access is forbidden.” Engineering has the private request
   reference; no API secret needs to be included in a support request.
2. Share the currently applicable merchant fee schedule/standard plan (or an
   existing commercial offer if there actually is one): PG fees by
   payment method; Route fees and their basis/minimums; taxes; settlement/instant
   charges; bank/name verification; refund/reversal/return fees; disputes;
   setup/annual/platform charges and waivers where applicable. Confirm who
   absorbs each cost. PG is based on the full capture and Route on each transfer,
   not only our commission. No special negotiation is assumed, and no separate
   manual payment by you to Razorpay for normal processing fees is requested.
   Applicable charges are deducted through the provider balance/net settlement.
3. Approve the money-flow specification: owner fee percentage **and base**;
   co-owner shares; rent/maintenance proration; approved repairs; brokerage and
   consultancy amount/payer/collection source; payout dates/cutoffs/holidays;
   signing/move-in authority; cancellation/no-show/refund rules; deposit custody,
   move-out deductions and dispute approvals. A sample Test 5% is not our contract.
4. Nominate one consenting real owner and broker with their correct app UIDs,
   property/contract roles and completed secure Razorpay bank/name onboarding.
   Engineering will capture provider account/product references privately.
   Existing legacy Test fixtures are not real verified beneficiaries.
5. Have the merchant owner identify the approved **private source** of the
   original active Live secret. Keep its value in the approved secret store;
   do not send it in chat or regenerate the shared key. Another application
   uses this merchant and its existing webhooks must remain intact.
6. Name payout/bank-change/refund/dispute approvers, reconciliation/support owner,
   approval limits and the reserve/float and recovery policy for fees, failed
   payouts, settled-fund refunds and chargebacks. Confirm tax/invoicing/withholding
   treatment with the accountant, and give written business/compliance sign-off.

Engineering can generate Test orders, signatures/webhook configuration,
synthetic contracts, exact splits and audit records. Razorpay must enable
restricted products and issue valid onboarding references; we cannot generate
commercial approval, legal consent, real KYC or negotiated rates. Real bank/KYC
data stays in Razorpay/private company channels. Ajay's separate approval is
required for the concrete production credential/deployment and real-money test.
