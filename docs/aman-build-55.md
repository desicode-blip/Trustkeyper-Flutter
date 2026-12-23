# TrustKeyper build 55 handoff for Aman

## Message to copy

Hi Aman, for TrustKeyper we already have your broker Test account. We’re using zero TrustKeyper commission on completed visits and deducting the actual gateway fee once. I don’t need a separate Razorpay fee payment or your login details.

Could you help with these remaining items?

1. Please ask Razorpay to enable Route composite linked-account onboarding for our merchant in Test and confirm Live eligibility for visit fees, rent, deposits, brokerage and owner payouts. Our last onboarding request returned HTTP 403. We can check transfers, but we can’t onboard a verified destination that way yet.
2. Please share the merchant rate card or a redacted screenshot covering gateway, Route, GST, settlement, verification, refund and reversal charges. We need the actual applicable rates and who covers any shortfall if the gateway or Route fee is higher than what we retain.
3. Please confirm the Live policy in writing. Test currently refunds 98% before five minutes, zero after that, and pays the broker half for a no-show. Who receives the remaining amounts? Who covers a broker cancellation with a full refund? Please confirm the rent and deposit splits, payout timing, holds and any consultancy fee separately.
4. For the first payout pilot, please nominate a consenting broker and, when ready, an owner. Complete bank, name and KYC verification directly in Razorpay. Tell us who approves payouts, bank changes, refunds and disputes and confirm business and compliance approval before launch. Please identify the approved private credential store without sending credentials.
5. For iPhone testing, please pull staging, select the tk2 scheme, check Apple Push Notifications and Firebase APNs setup, then test OTP and one background Plan reminder on a signed phone. Please tell me whether tapping the alert opens Plan.

No passwords, OTPs, private keys, account numbers or KYC documents in chat.

## Why these items are still open

| Item | What engineering verified | Remaining evidence |
| --- | --- | --- |
| Razorpay access | The read-only Test transfer and webhook checks passed. | A successful linked-account onboarding response for this merchant. |
| Bank status | The Test app can query broker and owner destinations. A legacy fixture cannot be presented as a verified real account. | Real recipient consent and approved provider verification. |
| Amounts | Test allocations use integer paise and a completed visit deducts the recorded gateway charge once. | Merchant-specific rates and the allocation of every remaining fee and balance. |
| Launch | The current application restricts payments to staging Test mode. | Approved Live design, a separately reviewed production deployment and a supervised settlement test. |
| Apple | The app can show notification registration failures and the signed-build checker validates Apple provisioning locally. | A signed iPhone run and actual delivery through APNs. |

## iPhone check

Run `git pull --ff-only origin staging` from the staging branch on the Mac.
Follow [the setup guide](ios-macos-setup.md). The unsigned simulator check
uses `bash scripts/build-ios-staging.sh`. For a signed build use the existing
Runner workspace and Apple team. Then run
`python3 scripts/check-ios-push.py "/path/to/Runner.app"`.

[The payment setup guide](../AMAN_PAYMENT_SETUP_GUIDE.md) explains provider setup.
Keep the production rollout separate from Android and iOS staging tests.
