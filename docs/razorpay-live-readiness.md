# TrustKeyper live payments and owner/broker payouts

Audit and dashboard follow-up: 21 December 2026. Source baseline: staging
`65f525f6641027a099c8090f1424f52c9efb5ab7`.
**Live launch is blocked.** Checkout success in Test mode does not complete
beneficiary onboarding, payment allocation, bank settlement or compliance.
This file is a launch handoff, not approval to create credentials, activate a
product, submit KYC, transfer money or deploy production.

## IP confirmed on 25 December 2026

The Paravent / TrustKeyper dashboard shows the Integrations Support case
for Route Test onboarding HTTP 403 and pricing as resolved. Its last reply
confirms that the requested production IPv4 address is active on Razorpay's
allowlist. It matches the single manual NAT address in Mumbai. All twelve
reviewed payment functions have all-traffic egress through that network.

Support asked us to retry onboarding. The existing staging functions still
use dynamic egress. Retrying there cannot verify the production address.
The [private diagnostic](razorpay-static-egress.md) tests only Live reads.
The original Test onboarding POST needs a separately approved, isolated
Test-mode retry from the allowed IP. Never use a real beneficiary as a
connectivity test or copy production secrets to staging. The ticket contained
no merchant-specific rate card or written approval for holding rental funds.
See [release boundaries](tk2-production-isolation.md) for the outstanding work.

## Live merchant check on 24 December 2026

Razorpay listed the existing Integrations Support case as Active, with a
response expected by 25 December at 12:27 PM on the dashboard. The thread
contained the initial inquiry only. No fee offer or use-case approval was
visible there. There was one enabled Live webhook for another application.
The approved website and the active Primary public key and secret were visible.
Do not change the existing subscription or rotate that secret.

The separate Public keys and Secrets sections confirm that this merchant
supports [multiple API secrets](https://razorpay.com/docs/payments/dashboard/account-settings/api-key-secrets).
Ajay approved a separate secret. The dashboard confirmed both Primary
and TrustKeyper Production were active with the original public key. The
existing webhook retained its prior update time and three events. Do not
repeat provisioning or rotate Primary.

### Verified credential storage on 24 December 2026

The production project `trustkeyper` has one enabled version each of
`RAZORPAY_LIVE_KEY_ID` and `RAZORPAY_LIVE_KEY_SECRET`. There were no
additional secret-level IAM bindings. A fresh read from Secret Manager
authenticated GET requests to the Live orders and transfers endpoints.
This proves read access only. No checkout, beneficiary creation, transfer,
refund, settlement or Live webhook was attempted. The 99 production functions
inspected did not reference either new credential. The active Firestore rules
had a default deny rule and no explicit Live ledger matches.

### Initial provisioning procedure (already completed)

1. Confirm the Paravent / TrustKeyper account, Live mode, approved site and
   the independent public ID fingerprint described below. Set the private
   operator environment variable `TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256`.
2. Use **Generate secret** under Secrets and give it the unique name
   **TrustKeyper Production**. Leave Primary intact. Complete OTP verification
   directly in Razorpay. Store the one-time environment export outside the
   repository in a restricted location. Keep OTPs, the file and its contents
   out of messages and logs.
3. Point `TRUSTKEYPER_LIVE_EXPORT_FILE` at that private file. The parser
   accepts one KEY_ID and one KEY_SECRET, optionally prefixed with RAZORPAY_
   or RZP_. It never evaluates shell code. Use Node with the installed
   Firebase CLI module available and the authorized company login.
4. Run the export check first. This sends two authenticated GET requests to
   the merchant's orders and transfers endpoints. No order or transfer data
   appears in the report. After Ajay approves the exact Secret Manager
   operation, use create-only and verify the stored versions.

```sh
node scripts/live-merchant.cjs --project=trustkeyper --check-export
node scripts/live-merchant.cjs --project=trustkeyper --create-only
node scripts/live-merchant.cjs --project=trustkeyper --verify-stored
```

The destination names are `RAZORPAY_LIVE_KEY_ID` and
`RAZORPAY_LIVE_KEY_SECRET` in Google Secret Manager. No IAM grants are made.
The bootstrap tool accepts only version 1. It can resume a partial import
of its own labelled records. It refuses other existing values. If a failure
occurs, inspect secret metadata and recheck before retrying. Keep the private
export protected until readback succeeds, then remove the temporary copy
under the company's approved retention procedure. Exit 1 indicates denied
transfer read access, which can coexist with a successful import. Exit 2
means incomplete verification. A successful read cannot prove onboarding
or transfer write access.

### Webhook implementation and remaining rollout work

Production currently has Node.js payment functions. The existing Flutter
checkout and Python finance service target staging. Do not deploy all
functions or point a Live subscription at any Test endpoint.

The Python registry exposes `tkLiveFinanceWebhook` for production discovery
only. The receiver in `functions/backend/api/live_finance.py` requires an
independent signing secret (`RAZORPAY_LIVE_WEBHOOK_SECRET`) and a verified
provider event account reference (`RAZORPAY_LIVE_MERCHANT_ACCOUNT`). The
function does not need checkout credentials. Neither the new subscription
nor production deployment is part of the credential import.

The receiver verifies the [raw request signature and delivery ID](https://razorpay.com/docs/webhooks/validate-test/),
checks the merchant and matches one of the private Live indexes in
`functions/backend/domain/payments/finance/live_events.py`. Only a trusted
ledger can populate `tkLiveOrders`, `tkLiveCaptures`, `tkLiveTransfers` and
`tkLiveSettlements`. Each mapping needs the Live mode, merchant account ID
and invoice ID or settlement batch ID. The receiver atomically records
delivery and body digests and queues matching events in `tkLiveEvents`.
No raw payload is persisted. Duplicate deliveries are harmless. No callback
marks an invoice paid, moves funds or certifies bank credit.

Before subscribing, verify the production rules deny client access to these
collections, implement the trusted Live ledger writer, approved checkout and
payout operations, and a reconciliation worker. The worker must recover
missed or out-of-order events independently, including events arriving before
an index exists. Verify dispute holds, refunds and recovery with the approved
contract rules. Review the specific production deployment and webhook
subscription separately. Do not start collecting until they are validated.

## Staging recheck on 23 December 2026

The merchant dashboard showed the approved TrustKeyper domain and active
account. Live and Test each listed four activated recipients and three with
“Contact Support”. [Razorpay shares linked accounts between modes](https://razorpay.com/docs/payments/route/faqs).
Treat the list as shared. Do not create duplicate recipients or treat a label
as verified ownership. No merchant settings were changed.

A read-only Test API check found exactly one enabled staging subscription for
each of visits, rent and finance. The finance subscription included payment,
refund, transfer, settlement and dispute events. The two prior sandbox transfers
in the [acceptance receipt](test-finance-release.md) still matched the reported
amounts, fees and taxes. Both were fully reversed, with the corresponding
payments refunded and no recipient settlement reference. Their linked account
lookups did not return a product configuration ID.

The earlier HTTP 403 on composite bank onboarding remains unresolved. Ask
Razorpay for the supported verification flow and the merchant-specific price
schedule. [Composite onboarding](https://razorpay.com/docs/api/payments/route/create-linked-account-composite)
can return an activated product with a pending bank verification. The operator
check and finance backend require a matching Route account/product and exactly
one active, verified bank destination. This check cannot certify ownership,
payment release approval or bank credit.

## Verified state

| Component | Evidence and current state |
| --- | --- |
| Visit-fee checkout | Deployed staging TEST capture, webhook-created visit and full refund were verified in [release 48](visit-payments-release.md). |
| Test transfer API | Read-only `GET /v1/transfers?count=1&skip=0` returned HTTP 200 on 21 December. This establishes read access in that sandbox, not Live transfer capability or ownership of any existing beneficiary. |
| Visit webhook | One enabled staging configuration with `payment.captured`, `order.paid`, `refund.created`, `refund.processed`, `refund.failed`; read-only configuration lookup HTTP 200. No configuration changed in this audit. This is not a Route settlement webhook or rent acceptance test. |
| Rent webhook | Added the missing dedicated **TEST** subscription to the deployed staging `razorpayTestWebhook`: `payment.captured`, `order.paid`, `payment.failed`. Registration and enabled events verified; unsigned request rejected with HTTP 400 and signed no-op event accepted with HTTP 200. A genuine rent-payment delivery/capture through this handler is still unverified. Other subscriptions were retained. |
| Beneficiaries | Route dashboard has seven linked accounts: four show Activated and three show Contact Support. Two explicitly labelled Test owner/broker candidates were fetched with staging TEST credentials: HTTP 200, matching IDs, `type=route`, `status=created`. Engineering has their private references. No real app-identity binding, matching product activation or current bank/name verification was established. Saved app bank/UPI preferences do not establish a Route beneficiary. |
| Live merchant | **Verified:** legal business Paravent, customer-facing brand Trustkeyper, merchant activated 22 July 2026 with Complete account access. `https://trustkeyper.com/` is Approved. Primary and the dedicated TrustKeyper Production secret are both active. No new merchant account or KYC restart is needed based on this evidence. |
| Live webhook | The sole existing Live subscription targets a separate application. There is no dedicated TrustKeyper Live subscription in the inspected list. The other application's integration was not changed. |
| Live credential storage | The separate Live pair is stored and verified in `trustkeyper`. The three existing Test secrets remain separate. |
| Contract pricing | No merchant-specific agreed PG/Route fee schedule was established from the inspected settings, onboarding support history, repository or reviewed connected work-mail search. Do not apply advertised/example rates as the account's contract. |
| End-to-end payouts | Staging Test orchestration is now implemented: [design and recovery](test-finance.md), [current deployment/acceptance receipt](test-finance-release.md). Live release and real bank settlement remain blocked. |
| Production | Only the approved new API credential and its storage changed. Production application, rules, existing subscription and payouts were untouched. Staging remains Test-only. |

The former checker read secrets from `trustkeyper`. It now rejects that target
before authentication and is limited to `trustkeyper-app-staging`. It accepts a
capability-only audit when beneficiary IDs are unavailable and returns only
allowlisted status fields. Twelve mocked tests exercise environment/mode gates,
GET-only requests, all three webhook configurations, account-only lookup boundaries,
destination mismatch and redaction. Account/product lookup reuses the Python
provider through a private local pipe; its full personal fields never appear
in the checker report.

```sh
node --test scripts/test/razorpay-route-readiness.test.cjs
node scripts/verify-razorpay-route-test.cjs --project=trustkeyper-app-staging --capabilities-only
# An existing dashboard account can be checked before product IDs are available:
node scripts/verify-razorpay-route-test.cjs --project=trustkeyper-app-staging --account-only --linked-account=acc_ACTUAL_ID
# Run separately for each approved bank-destination TEST owner/broker:
node scripts/verify-razorpay-route-test.cjs --project=trustkeyper-app-staging --linked-account=acc_ACTUAL_ID --product=acc_prd_ACTUAL_ID
```

The audit does not enumerate linked accounts using the undocumented collection
endpoint `GET /v2/accounts`: that request returned 404, which does **not** mean
that there are no accounts or that Route is disabled. Use actual dashboard IDs.
`--capabilities-only` passing never certifies an owner/broker destination.
`--account-only` passing confirms only that the configured Test credentials can
fetch the specified Route reference. It explicitly returns `ready: false` and
leaves product activation, bank verification and app identity binding unassessed.
Do not infer Live payout eligibility from synthetic account labels or the
dashboard Activated badge. Linked Accounts can be shared across provider modes;
the badge does not verify this app's contractual recipient or release gates.
The Python backend environment is required for the account/product check; if
CLI resolution needs an explicit installation path, use
`TRUSTKEYPER_FIREBASE_TOOLS_DIR`. No private values belong in command arguments.

## Reviewing real recipients without creating new accounts

The original HTTP 403 came from the Test request to `POST /v2/accounts`
with a settlement destination. It preceded checkout fees and transfers. See
the [acceptance evidence](test-finance-release.md) and the provider's
[composite errors](https://razorpay.com/docs/api/payments/route/create-linked-account-composite).
Ask support on the existing case to confirm composite access for this
merchant separately in Test and Live. If they require the
[standard flow](https://razorpay.com/docs/api/payments/route), ask how to
retrieve the active product and current verified bank reference for existing
recipients. No separate fee settlement needs to be created to investigate
this denial. Do not submit new onboarding data just to test access.

In the staging backend, a new 403 on this specific operation returns a
fixed message and records `route_access_denied` for the matching unfinished
operation. The existing app displays that message on a status check. Previous
pending records are unchanged. After access is restored, an authorized operator
can resume with the same operation. Checking status never initiates creation.

### Private operator check

`scripts/review-live-route.py` is an operator tool separate from the app.
It only issues GET requests to Razorpay. It has no Firebase writes, account
creation, transfers, releases or refunds. It does not read Firestore or establish
that a bank belongs to a user. Confirm identity, consent, roles, contract
revision and bank ownership against the authoritative records separately.

1. Use a trusted checkout and the authorized company Firebase CLI login
   with Secret Manager read access. The Node command reads the pair directly
   from the production project and pipes it to the isolated Python reviewer.
   No credential file, manual key copy or client-side configuration is needed.
   Obtain `TRUSTKEYPER_APPROVED_LIVE_KEY_SHA256` independently from the
   reviewed TrustKeyper dashboard key ID (lowercase SHA-256 hex of the exact
   public ID, UTF-8, no newline). Deriving it from an unverified input defeats
   the cross-merchant check. A matching fingerprint only checks that ID.
2. Set `TRUSTKEYPER_ROUTE_REVIEW_FILE` to an absolute, access-restricted
   UTF-8 JSON path outside the checkout. Use only private references. Obtain
   the linked account from the merchant dashboard and the product and bank
   references from approved onboarding records. Never supply raw bank details.
   The angle brackets below mark placeholders.
3. From the repository root, run the command below using Node with the
   Firebase CLI module installed and the backend virtual environment in
   `functions/venv`. Unset any emulator or staging project selection.

```sh
node scripts/live-merchant.cjs --project=trustkeyper --review-recipients
```

A single owner or broker can be reviewed before the contract is available.

```json
{
  "project": "trustkeyper",
  "mode": "live",
  "recipients": [
    {
      "role": "owner",
      "uid": "<app UID>",
      "accountId": "<acc_ reference>",
      "productId": "<acc_prd_ reference>",
      "settlementAccountId": "<sa_ reference>"
    }
  ]
}
```

If the product reference is omitted, the reader looks for it on the account.
A missing bank reference, a changed destination or a legacy
[product response](https://razorpay.com/docs/api/payments/route/fetch-product-config)
without explicit bank verification requires provider or operator review.
Only a matching activated Route product and one active, verified INR bank
with the approved reference can pass. The checker excludes known synthetic
markers. Unmarked Test fixtures can also appear in Live and must be excluded
by the operator.

For a contract, add `contract` with `id`, positive integer `revision`,
`brokerUid` and a list of `ownerUids`. Supply one recipient per role and UID,
each with a distinct linked account. For optional payment reconciliation
add `receipt` with `invoiceId`, `orderId`, `paymentId`, `amountPaise` and
`transfers`. Each transfer requires `accountId`, `operationId` and
`amountPaise` from the approved ledger. Do not reconstruct the expected
plan from the provider response. This supports TrustKeyper finance invoice
and transfer notes only. Visit orders or unrelated applications use other
identifiers. The reader checks supplied references against provider data,
including a matching paid order, capture, transfer and
[expanded settlement](https://razorpay.com/docs/api/payments/route/fetch-settlement-details).
It cannot authenticate a supplied contract or determine entitlement.

The report follows input order. All money is in integer paise. Provider
costs are the payment fee plus the observed transfer fees. Tax components
are already included. Missing transfers have null costs. Treat incomplete
totals as provisional. A processed settlement does not confirm bank credit.
Reversals, refunds, unmatched transfers and truncated results require separate
review. Exit 0 means supplied checks passed, 1 means unresolved status, and
2 means invalid input, provider failure or conflicting evidence. No exit code
authorizes payout.

The mobile checkout, payment functions and scheduled processing remain
Test-only. Live execution still needs an approved production target, an
independent identity and contract binding, Live payment and payout handlers,
a dedicated signed webhook, authorization and reconciliation controls, and a
separately approved rollout. Never switch a Test deployment to Live by
replacing its keys.

## Exactly what Aman must supply or approve

These are business/provider decisions. Engineering will implement and verify
the configuration once these are resolved. Share commercial decisions and
non-secret provider references privately; submit KYC and bank information
through Razorpay's secure onboarding, not source control or chat.

| Deliverable | Exact information/evidence needed | Why it blocks launch |
| --- | --- | --- |
| Merchant/activation | **Already verified in the dashboard:** Paravent / Trustkeyper, activated with Complete access and the TrustKeyper website approved. Aman only needs to confirm any changed legal/business scope and the intended production app/domain if it differs from the approved website. | Do not ask Aman to recreate this merchant or repeat completed KYC. Account activation is distinct from business sign-off for the new money flow. |
| Route eligibility/use case | Route is accessible and existing linked accounts are present. Confirm the merchant's provider approval/declaration covers our rent, deposit, broker and visit-fee flow, including intended overseas-tenant payment methods; supply an existing approval reference rather than requesting activation from scratch. | The public Route eligibility page currently specifies domestic turnover **over ₹40 lakh** or export turnover **over ₹5 lakh**, plus payer-payee transparency evidence. Do not infer approval for long-term deposit custody from an enabled menu or manufacture declarations. |
| First real owner and broker | Identify at least one consenting real owner and broker, their exact TrustKeyper app identities and contract/property roles, and completed provider bank/name verification. Engineering will capture and privately verify the correct provider account/product references from onboarding. Establish authority/verification procedure for later accounts and bank changes. | Existing Test candidate IDs have been found; Aman need not hunt for undisplayed product IDs. Their Test labels/legacy activation cannot authorize Live funds or a client-editable bank preference. Bank details remain with the provider/private records. |
| Dedicated Live credential | Completed. No action required from Aman. | Primary remained active and the new credential passed authenticated read checks. |
| Destination and coverage | Bank settlement for initial sandbox tests; approve bank-only initial launch or separately request provider VPA capability. Confirm Indian INR destinations versus any intended foreign beneficiaries. | Bank holds and immediate VPA settlement differ. Global SMS/OTP does not activate international payment methods or foreign-bank payouts. |
| Owner contract | Exact fee percentage **and calculation base**, GST-inclusive/exclusive treatment, effective contract revision, explicit co-owner percentages/amounts and approved repair deductions. Confirm target payout date, cutoff, bank holidays and failed-settlement procedure. | Historical requirements say a 5–20% contractual fee and the 7th payout; 5% is not a global default, and equal co-owner splits cannot be inferred. |
| Brokerage and visit fees | Who pays brokerage (owner/tenant/split), how it is collected, total and each payer's share, when earned/released, cancellation/no-show treatment, and how provider fees reduce or do not reduce the broker entitlement. Confirm signed-original and move-in gates. | The current first tenant invoice is rent + deposit + maintenance, with no brokerage. A funding source is required; the security deposit cannot silently fund brokerage. Visit-fee Test entitlements are not bank transfers. |
| Deposit custody | Written provider acceptance and business/legal approval of collection, custody destination, permitted holding duration, move-out deductions, dispute approvals and refund funding. | A Route hold API is not evidence of legal escrow or approval to retain a tenancy deposit. Do not promise indefinite lawful custody based on an API parameter. |
| Commercial schedule | Merchant-specific signed offer or dashboard rate card: PG by payment method, Route transfer fees/basis/minimums, taxes, settlement/instant/VPA charges, verification fees, refunds/reversals/returns, disputes/chargebacks, setup/annual/platform fees **where applicable**, and any waiver/negotiated duration. | Exact costs and margin cannot be established from public examples. Identify who absorbs each cost and who invoices whom. An accountant should confirm applicable GST/withholding treatment. |
| Operations/sign-off | Named approvers for payouts, bank changes, refunds and disputes; thresholds, reserve/float source, recovery for insufficient balance or settled funds, daily reconciliation owner and support escalation. Explicit written approval of the final money-flow specification. | Failures/refunds can occur after a beneficiary was paid. An unverified callback or manual paid flag cannot authorize release. |

The API credentials are in Secret Manager. Aman does not need to send them
to engineering. The dedicated Live webhook requires a separate signing
secret. Keep all credentials out of Flutter assets, Git, screenshots,
release notes and Test settings.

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

## Live engineering and acceptance still required

The Test implementation now covers the allocation, reservation, transfer,
refund and scheduled reconciliation mechanisms below. Live still requires the
authoritative business/provider inputs and reviewed production implementation;
replacing `rzp_test_` with `rzp_live_` is not a release procedure.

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

- `functions/backend/api/finance.py`: sixteen Test finance callables, a signed
  webhook and a private five-minute scheduled worker, deployed to staging.
- `functions/backend/domain/payments/finance/`: explicit contract pricing,
  exact allocations, durable operation claims, release gates, private views,
  component refunds/reversals and review handling. Fully refunded provider
  payments remain terminal; external refund identity is checked separately
  from its amount, including while a legitimate refund is in progress.
- `functions/backend/infrastructure/payments/finance_test_provider.py`: native
  Test-only provider transport. Composite onboarding returned 403; explicit
  expiring legacy Test fixtures do not certify a real bank beneficiary.
- `functions/backend/domain/payments/visit_payments.py` and `tk2/tk2.py` enqueue
  earned Test visits atomically; real tenancy/key release is not authorized.
- `apps/flutter_app/lib/src/features/payments/`: shared Test UI and data gateway;
  backend/client project and key-mode guards both remain enforced.
- `functions/backend/domain/payments/rent_payments.py`: existing Test invoice
  path; it does not complete the new verified beneficiary/allocation workflow.
- `database/firestore.rules`: eighteen server-only financial originals and two
  private projection paths. Rules and native Firestore transaction tests pass;
  staging received only an additive policy preserving its unrelated rules.
- `docs/razorpay-route-integration.md`,
  `docs/product-requirements-coverage.md`: prior approved requirements and open
  acceptance, not evidence of Live bank credit. See [the new Test release
  receipt](test-finance-release.md) for actual provider verification.

Keep domain money rules under `functions/backend/domain/payments`, provider
HTTP/SDK code under `functions/backend/infrastructure/payments`, thin Firebase
entry points under `functions/backend/api`, access policies under `database`,
and Flutter payment UI/data gateways under `apps/flutter_app`. No account
activation flag should bypass missing business rules or ledger implementation.

## Message for Aman (draft only, superseded)

Use the current [exact Aman handoff](aman-payment-handoff.md). The historical
audit draft below predates the new staging Test implementation.

> Aman, TrustKeyper's staging visit-payment capture/refund is verified in
> Razorpay Test mode. We verified that Paravent is the legal business behind
> the Trustkeyper brand, the account is activated, the website is approved and
> Route has existing linked accounts. The missing staging rent webhook is now
> registered. Live collection and broker/owner bank payouts are not launched.
> Please provide: (1) confirmation the existing Route approval covers our rent,
> deposit, broker and visit-fee use cases; (2) the actual negotiated PG + Route +
> tax/other applicable fee schedule; (3) the approved private source for the
> original active Live secret, without regenerating shared keys or sending values
> in chat; (4) one consenting real owner and broker
> with approved app identities/contract roles and secure verified bank onboarding;
> (5) exact owner fee/base and co-owner splits, brokerage payer/collection source,
> payout dates, cancellation/refund rules, provider-fee payer and deposit custody
> decision; (6) named finance approvers, reserve/recovery policy and written money-flow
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
