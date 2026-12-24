# Broker commissions in staging

Open [TrustKeyper staging admin](https://trustkeyper-tk2-staging.web.app/#admin) and select **Commissions**. Only signed-in, active admins can save. No live payment or bank payout is enabled by this feature.

**Edit rate** sets a broker’s four rates together. **Use default rates** restores inheritance. **Set for all brokers** replaces every individual setting and the default for future brokers, even if search results only show one broker. Review all four previews and tick confirmation before saving. A concurrent change requires a fresh review. Standard rules mean zero for all four new rates.

| Field | Basis | Example at 10% |
| --- | --- | --- |
| Visit earnings | Completed visit after the captured Razorpay fee including tax. For no-shows, use the broker’s half of the visit price. | From ₹100 after fees, TrustKeyper gets ₹10 and the broker gets ₹90. |
| Brokerage | Separately invoiced brokerage | From ₹100, TrustKeyper gets ₹10 and the broker gets ₹90. |
| Rent fee only | TrustKeyper’s existing contractual fee on each rent component | On ₹10,000 rent with a 5% fee, the owner keeps ₹9,500 before repairs. From the ₹500 fee the broker gets ₹50 and TrustKeyper retains ₹450. |
| Consultancy fee | Separately invoiced consultancy income | From ₹100, the broker gets ₹10 and TrustKeyper retains ₹90. |

Figures are ledger allocations. Separate platform expenses and release conditions still apply. The settings never increase what a customer pays. Deposits, maintenance, repairs and cancellation refund rules are unchanged. Visit cancellation amounts are not brokerage.

## Test checklist

1. Start with a single test broker. Record the existing rates and check the ₹100 previews. Do not use the all-broker action for an isolated test.
2. Make a fresh Test booking or invoice. Change a rate after creation, then verify that the existing payment keeps its original rate. Check the new rate on a second payment.
3. Compare **Money** with the ledger. Verify that owner totals and the deposit are unchanged. Confirm that partial refunds reduce both the applicable transfer and retained amount.
4. Reset the single broker to the default. Use the all-broker action only for an intentional reset of all exceptions.

## Implementation

- `functions/backend/domain/admin/portal.py` checks admin access, the revision and bulk confirmation. A transaction writes the server-only policy, optional broker override and audit entry. One bulk revision invalidates prior overrides without enumerating brokers.
- `functions/backend/domain/payments/commissions.py` snapshots only the relevant rate in basis points. `visit_payments.py` reserves the visit terms before checkout. `finance/invoices.py` reserves invoice terms. Existing records without these settings retain legacy behaviour.
- `functions/backend/domain/payments/finance/model.py` rounds each line to the nearest paise, half up. Shares have separate transfer IDs and use the broker destination. The rent share observes both the rent due date and the two-day brokerage hold. The consultancy share observes the two-day hold. Existing transfer, signature, move-in, first-payment, pause and recipient checks still apply.
- `apps/flutter_app/lib/src/features/admin/presentation/broker_portal_commissions.dart` renders the page. Rates are saved through `tk2AdminSaveCommission`. The app never supplies a calculated payout to the payment provider.
- Synthetic payout checks depend on current Test evidence for the configured sandbox accounts. Renew that evidence only after verifying both accounts against the Test merchant. Do not treat a sandbox fixture as a verified live beneficiary.
