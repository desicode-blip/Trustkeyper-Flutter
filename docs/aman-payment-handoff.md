# Message for Aman — draft, not sent

## Short message for business approval

Aman, Razorpay confirmed that our production IP is allowlisted. Engineering
will handle the API retry. Please send written business and compliance
approval for rent, consultancy and visit payments. For an example ₹20,000
rent and ₹500 visit, please show what the tenant pays and how much the owner,
broker and TrustKeyper each receive, including who absorbs payment fees and
GST. Please confirm the commission base and rate, protection of the owner's
rent, payout timing, refund and no-show rules, deposit custody and who can
approve payouts or resolve disputes.

Please share the applicable merchant pricing and evidence of Route approval
for these uses if available. Identify a consenting broker and owner for secure
onboarding through the private company process. No new manual fee settlement,
password, OTP, key or bank information is needed in chat.

## Detailed checklist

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
   no new merchant or repeat KYC is requested. Engineering will verify whether
   the confirmed IP allowlisting resolves the previous Test onboarding 403.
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
5. The dedicated Live credential is already stored and verified. Please
   leave the original secret and webhook in place. You do not need to find
   a key, send an OTP or create a separate fee settlement.
6. Name payout/bank-change/refund/dispute approvers, reconciliation/support owner,
   approval limits and the reserve/float and recovery policy for fees, failed
   payouts, settled-fund refunds and chargebacks. Confirm tax/invoicing/withholding
   treatment with the accountant, and give written business/compliance sign-off.

Engineering can generate Test orders, signatures/webhook configuration,
synthetic contracts, exact splits and audit records. Razorpay must enable
restricted products and issue valid onboarding references; we cannot generate
commercial approval, legal consent, real KYC or negotiated rates. Real bank/KYC
data stays in Razorpay/private company channels. Ajay approved the dedicated
Live API credential. Production deployment, webhook setup and real-money
acceptance still require separate approval.
