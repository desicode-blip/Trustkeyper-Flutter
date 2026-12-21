# TrustKeyper live payments and owner/broker payouts

Audit: 21 December 2026. Source baseline: staging
`f5e4b4c62880904fd96d1377f466cb96cd9e4d38`.
**Live launch is blocked.** Checkout success in Test mode does not complete
beneficiary onboarding, payment allocation, bank settlement or compliance.
This file is a launch handoff, not approval to create credentials, activate a
product, submit KYC, transfer money or deploy production.

## Verified state

| Component | Evidence and current state |
| --- | --- |
| Visit-fee checkout | Deployed staging TEST capture, webhook-created visit and full refund were verified in [release 48](visit-payments-release.md). |
| Test transfer API | Read-only `GET /v1/transfers?count=1&skip=0` returned HTTP 200 on 21 December. This establishes read access in that sandbox, not Live transfer capability or ownership of any existing beneficiary. |
| Visit webhook | One enabled staging configuration with `payment.captured`, `order.paid`, `refund.created`, `refund.processed`, `refund.failed`; read-only configuration lookup HTTP 200. No configuration changed in this audit. This is not a Route settlement webhook or rent acceptance test. |
| Beneficiaries | No approved owner/broker `acc_` + matching `acc_prd_` pair was supplied or verified in this audit. Saved app bank/UPI preferences do not establish a Route beneficiary. |
| Live merchant | Browser is at account selection; the TrustKeyper legal entity/merchant has not been confirmed. No Live key was retrieved, created, rotated or installed. |
| Contract pricing | No merchant-specific agreed PG/Route fee schedule was established from the repository or the reviewed connected work-mail search. Do not apply advertised/example rates as the account's contract. |
| End-to-end payouts | Missing application orchestration; see the implementation work below. No automatic broker or owner payout entry point exists. |
| Production | No production application, rules, secrets, provider settings or money changed during this audit. Staging remains Test-only. |

The former checker read secrets from `trustkeyper`. It now rejects that target
before authentication and is limited to `trustkeyper-app-staging`. It accepts a
capability-only audit when beneficiary IDs are unavailable and returns only
allowlisted status fields. Nine mocked tests exercise environment/mode gates,
GET-only requests, missing/duplicate webhooks, destination mismatch and redaction.

```sh
node --test scripts/test/razorpay-route-readiness.test.cjs
node scripts/verify-razorpay-route-test.cjs --project=trustkeyper-app-staging --capabilities-only
# Run separately for each approved bank-destination TEST owner/broker:
node scripts/verify-razorpay-route-test.cjs --project=trustkeyper-app-staging --linked-account=acc_ACTUAL_ID --product=acc_prd_ACTUAL_ID
```

The audit does not enumerate linked accounts using the undocumented collection
endpoint `GET /v2/accounts`: that request returned 404, which does **not** mean
that there are no accounts or that Route is disabled. Use actual dashboard IDs.
`--capabilities-only` passing never certifies an owner/broker destination.
The Python backend environment is required for the account/product check; if
CLI resolution needs an explicit installation path, use
`TRUSTKEYPER_FIREBASE_TOOLS_DIR`. No private values belong in command arguments.

## Exactly what Aman must supply or approve

These are business/provider decisions. Engineering will implement and verify
the configuration once these are resolved. Share commercial decisions and
non-secret provider references privately; submit KYC and bank information
through Razorpay's secure onboarding, not source control or chat.

| Deliverable | Exact information/evidence needed | Why it blocks launch |
| --- | --- | --- |
| Correct merchant | Confirm legal entity/trading name, merchant ID, authorized account owner and the account to select in the open dashboard. Confirm it is authorized to collect TrustKeyper rent, deposits, consultancy/visit fees and brokerage, including any overseas-tenant payment use case. | The existing sandbox is not proof that the right Live merchant or use case is approved. |
| Live activation | Merchant owner completes the provider-requested business/KYC and settlement-account steps; provide dashboard activation outcome and unresolved requirements. Confirm the actual production app/domain is approved. | A Test key does not establish Live acceptance or settlement access. |
| Route eligibility | Provider approval/reference for this merchant and the owner/broker payer-payee use case; the requested financial evidence and truthful payer-payee declaration. Ask Razorpay whether both owner rent and broker/visit-fee payouts are covered. | Provider product enablement is separate from PG activation. The public Route eligibility page currently specifies domestic turnover **over ₹40 lakh** or export turnover **over ₹5 lakh**, plus payer-payee transparency evidence; merchant-specific applicability/acceptance must be confirmed by Razorpay. Do not manufacture documents or assume qualification. |
| First owner and broker | At least one consenting owner and one broker, their exact TrustKeyper app identities and contract/property roles, completed provider onboarding and bank/name verification; actual Linked Account and Route product IDs. Establish authority/verification procedure for subsequent accounts and bank changes. | No transfer can be bound to client-editable bank/UPI preferences or to an unrelated account discovered in a shared sandbox. Bank details remain with the provider/private records. |
| Destination and coverage | Bank settlement for initial sandbox tests; approve bank-only initial launch or separately request provider VPA capability. Confirm Indian INR destinations versus any intended foreign beneficiaries. | Bank holds and immediate VPA settlement differ. Global SMS/OTP does not activate international payment methods or foreign-bank payouts. |
| Owner contract | Exact fee percentage **and calculation base**, GST-inclusive/exclusive treatment, effective contract revision, explicit co-owner percentages/amounts and approved repair deductions. Confirm target payout date, cutoff, bank holidays and failed-settlement procedure. | Historical requirements say a 5–20% contractual fee and the 7th payout; 5% is not a global default, and equal co-owner splits cannot be inferred. |
| Brokerage and visit fees | Who pays brokerage (owner/tenant/split), how it is collected, total and each payer's share, when earned/released, cancellation/no-show treatment, and how provider fees reduce or do not reduce the broker entitlement. Confirm signed-original and move-in gates. | The current first tenant invoice is rent + deposit + maintenance, with no brokerage. A funding source is required; the security deposit cannot silently fund brokerage. Visit-fee Test entitlements are not bank transfers. |
| Deposit custody | Written provider acceptance and business/legal approval of collection, custody destination, permitted holding duration, move-out deductions, dispute approvals and refund funding. | A Route hold API is not evidence of legal escrow or approval to retain a tenancy deposit. Do not promise indefinite lawful custody based on an API parameter. |
| Commercial schedule | Merchant-specific signed offer or dashboard rate card: PG by payment method, Route transfer fees/basis/minimums, taxes, settlement/instant/VPA charges, verification fees, refunds/reversals/returns, disputes/chargebacks, setup/annual/platform fees **where applicable**, and any waiver/negotiated duration. | Exact costs and margin cannot be established from public examples. Identify who absorbs each cost and who invoices whom. An accountant should confirm applicable GST/withholding treatment. |
| Operations/sign-off | Named approvers for payouts, bank changes, refunds and disputes; thresholds, reserve/float source, recovery for insufficient balance or settled funds, daily reconciliation owner and support escalation. Explicit written approval of the final money-flow specification. | Failures/refunds can occur after a beneficiary was paid. An unverified callback or manual paid flag cannot authorize release. |

Aman does not need to send API secrets to the developer in a message. Once the
correct merchant, deployment target and concrete credential operation are
approved, its authorized owner can provision the intended Live credentials by
the approved secure process; engineering will wire Secret Manager and a
dedicated Live webhook. Live credentials must never enter Flutter assets,
Git, screenshots, release notes or test-mode secrets.

Ajay's separate approval remains necessary for the **concrete production
release/credential operations and controlled real-money acceptance**. Aman's
business sign-off does not itself select a Firebase target or approve a charge.

## Charges and funding: what the implementation must account for

Razorpay's published Route model charges PG processing on the **full customer
payment**, and transfer fees on the amount sent to **each** Linked Account.
Both use the merchant's agreed schedule and applicable tax. The broker/owner
transfer does not change the original PG fee base to TrustKeyper's commission.
See the official [Route fee explanation](https://razorpay.com/docs/payments/route/transfer-fees-example)
and [Route FAQ](https://razorpay.com/docs/payments/route/faqs).

For proportional fees only (fixed/minimum/other charges must be added from the
actual agreement):

```text
PG cost                  = captured customer amount × agreed PG rate + tax on that fee
Owner transfer cost      = owner transfer amount × agreed Route rate + tax on that fee
Broker transfer cost     = broker transfer amount × agreed Route rate + tax on that fee
Platform margin          = platform earned commission − costs allocated to the platform
Uncommitted cash          = captured amount − beneficiary transfers − refunds
                           − deposit/maintenance/other customer liabilities − provider costs
```

These are accounting relationships, not approved pricing or a transfer plan.
Read actual provider fee/tax entities and settlement reports for reconciliation;
rounding and other adjustments must not be guessed. Provider charges generally
reduce the merchant balance under its contract; if the promised allocations
exceed available funds after charges, explicit reserves/funding are needed.
Changing who bears a charge requires an approved contract/invoice, not a UI
subtraction or taking it from a refundable deposit.

## Engineering work still required

This is substantive application work; replacing `rzp_test_` with `rzp_live_`
would leave it incomplete and unsafe.

1. **Beneficiaries:** server-owned identity/contract-to-provider bindings, current
   provider verification, approved revisions and audited bank-change workflow.
   App preferences in `apps/flutter_app/lib/src/tk2/tk2_payout.dart` are unverified.
2. **Allocation/ledger:** immutable integer-paise plans tied to the actual
   captured invoice and contract version; separate rent, deposit, maintenance,
   brokerage, commission, repairs, provider costs and tax. Explicit owner
   splits, funded brokerage and reservations preventing over-allocation across
   concurrent operations are mandatory.
3. **Transfer worker:** durable reservation before payment-linked transfer POST;
   reconcile partial/unknown outcomes by payment, recipient and operation
   reference. Never blindly repeat an uncertain POST. The direct-transfer
   idempotency contract must not be assumed for payment-linked transfers.
4. **Release gates:** authoritative external signed original, all required
   tenant LIVE captures, actual move-in and approved scheduled dates. Maintain
   recipient-settlement states separately from transfer processing and app
   entitlement. Holidays and provider cycles can affect bank-credit dates.
5. **Reconciliation:** authenticated Route webhooks plus scheduled provider
   fetches, durable deduplication, out-of-order updates, recipient settlement
   failures, returns, partial/full reversals, refunds, external dashboard
   refunds and disputes. Add an admin review queue; no duplicate automatic
   payment after an unknown outcome.
6. **Live environment:** separately reviewed production project/configuration,
   environment-scoped secrets, correct merchant/domain/webhook and mode gates
   in both Python and Flutter. Stage fixtures and Test captures must never
   qualify for production payouts, bank receipts or tenancy/key release.
7. **Acceptance:** actual consenting sandbox bank owner/broker onboarding,
   captured payment → exact allocations → held transfer → gated release →
   recipient settlement → reversal/refund, including concurrent/retry/network
   failures. Then a separately approved, limited real-money verification and
   refund, provider approval, release review, monitoring and operating handoff.

Current implementation evidence:

- `functions/backend/infrastructure/payments/razorpay_route_test_provider.py`:
  Test-only provider methods, no deployed payout callable/worker.
- `functions/backend/domain/payments/visit_payments.py`: capture/refund and
  Test-only broker entitlement; `completion_fields` writes `test_only`.
- `functions/backend/api/visit_payments.py`: staging/demo project guard.
- `apps/flutter_app/lib/src/tk2/data/visit_payment_repository.dart`: explicitly
  rejects non-Test checkout configuration.
- `functions/backend/domain/payments/rent_payments.py`: existing Test invoice
  path; it does not complete the new verified beneficiary/allocation workflow.
- `database/firestore.rules`: existing protected payment records. Any new
  financial collections need server-only write/read policies and emulator tests
  before they are introduced.
- `docs/razorpay-route-integration.md`,
  `docs/product-requirements-coverage.md`: prior approved requirements and open
  acceptance, not evidence that bank payout processing already exists.

Keep domain money rules under `functions/backend/domain/payments`, provider
HTTP/SDK code under `functions/backend/infrastructure/payments`, thin Firebase
entry points under `functions/backend/api`, access policies under `database`,
and Flutter payment UI/data gateways under `apps/flutter_app`. No account
activation flag should bypass missing business rules or ledger implementation.

## Message for Aman (draft only)

> Aman, TrustKeyper's staging visit-payment capture/refund is verified in
> Razorpay Test mode. Live collection and broker/owner bank payouts are not
> launched. Please provide: (1) the correct merchant/legal entity and Live KYC
> status; (2) Razorpay's Route approval for our rent, deposit, broker and visit
> fee use cases, with the eligibility declaration/evidence they request;
> (3) your actual negotiated PG + Route + tax/other applicable fee schedule;
> (4) one consenting owner and broker onboarded securely with verified bank
> destinations, app identities and Linked Account/product IDs; (5) exact owner
> fee/base and co-owner splits, brokerage payer/collection source, payout dates,
> cancellation/refund rules, provider-fee payer and deposit custody decision;
> (6) named finance approvers, reserve/recovery policy and written money-flow
> sign-off. Please use Razorpay/private company channels for KYC, bank details
> and credentials. We will finish the allocation, transfer, settlement and
> recovery workflow in staging, demonstrate it, and seek a separate controlled
> production release approval. No API secrets should be sent in chat.

## Official sources checked on 21 December 2026

- [Route eligibility](https://razorpay.com/docs/payments/route): turnover and
  payer/payee requirements, separate from working checkout.
- [Linked Accounts](https://razorpay.com/docs/payments/route/linked-account),
  [account fetch](https://razorpay.com/docs/api/payments/route/fetch-with-id),
  [product fetch](https://razorpay.com/docs/api/payments/route/fetch-product-config):
  actual destination/product validation.
- [Settlement scheduling](https://razorpay.com/docs/payments/route/schedule-settlement):
  bank hold/schedule behavior; this is not deposit-custody legal approval.
- [VPA settlements](https://razorpay.com/docs/payments/route/linked-account/vpa-settlements):
  separate enablement, Live-only VPA creation, name matching and immediate
  settlement; use bank destinations for sandbox testing.
- [Payment-linked transfers](https://razorpay.com/docs/api/payments/route/create-transfers-payments):
  payment-specific transfer contract.
- [Transfer fees](https://razorpay.com/docs/payments/route/transfer-fees-example):
  the quoted percentages there are examples, not verified merchant pricing.

The precise merchant approval, bank-credit cycle and contracted rates must come
from this merchant's provider decision/dashboard; public documentation is not
account-specific acceptance.
