# Test payment and owner/broker payouts

Implemented on 21 December 2026. This is a staging sandbox, with hard project
and `rzp_test_` guards. It cannot authorize Live money, legal signing, tenancy
key release or a real bank beneficiary. Deployment/provider acceptance is
recorded separately in `test-finance-release.md`.

## Boundaries and entry points

- Shared Flutter UI: `apps/flutter_app/lib/src/features/payments/presentation/finance_screen.dart`.
  Native profile → Test payments; web `#payments`. The data gateway in
  `features/payments/data/finance_gateway.dart` uses Firebase Auth/Functions,
  account-scoped stable operation IDs and the existing Razorpay checkout.
- Thin API: `functions/backend/api/finance.py`, sixteen authenticated callables,
  one raw-body HMAC webhook and one authenticated five-minute scheduled worker.
- Money rules: `functions/backend/domain/payments/finance/`. Immutable contracts,
  server-priced invoices, integer-paise allocation, holds, release gates,
  reversals, refunds, reconciliation, operator audit and synthetic scenarios.
- Provider HTTP: `functions/backend/infrastructure/payments/finance_test_provider.py`.
  Native Python, bounded timeout/pagination, redacted upstream errors. No Live key path.
- Persistence: `functions/backend/infrastructure/repositories/finance_records.py`.
  Firestore transactions reserve financial operations before HTTP calls; HTTP
  calls are never made inside a Firestore retrying transaction.
- Policies: `database/firestore.rules`. Eighteen financial original collections
  are server-only. Two nested projection collections are read-only for their
  verified, unpaused owner; other recipients' bank references and payment data
  are excluded. Finance operator grants are server-owned and Test-only.

## Money flow

1. A named Test operator creates an explicit immutable Test contract: tenants,
   prices, owner shares totaling 10,000 basis points, exact contractual owner
   fee, maintenance destination, dates, separate brokerage/consultancy payers,
   approved repair deductions and expense budget. No global commission default.
2. The tenant's first invoice contains one current rental month, deposit and
   maintenance. Brokerage/consultancy have separate invoices and funding sources.
   After the first capture, up to twelve selected months can be invoiced within
   the contract. Partial first/last months use actual calendar days. Unique
   period claims prevent another invoice charging the same period.
3. A single server-priced provider order is stored. Checkout confirmation verifies
   the signature and fetches the actual capture; the webhook also recovers known
   orders. Duplicate callbacks cannot create another capture ledger entry.
4. Rent minus the explicit owner fee and approved repairs is divided among owners
   with largest-remainder allocation. Deposit and held maintenance remain
   liabilities. Separate brokerage is assigned to the broker; consultancy is
   retained. Earned Test visit fees use the server's existing entitlement.
5. Each recipient/component gets a payment-linked transfer on hold. Owner release
   is gated by signing evidence, move-in, every tenant's first capture and the
   month's seventh day. Brokerage waits until move-in plus two days. Test visit
   completion/no-show enqueues earned entitlement automatically, then releases
   only to an explicitly bound Test beneficiary.
6. A processed transfer is **not** a settled bank payment. The system stores
   held/processing/awaiting-settlement/settled/reversed states separately. Only
   a matching processed recipient-settlement expansion establishes settlement.
7. Refunds select exact invoice components. Unposted entitlements are reduced;
   posted entitlements are reversed before customer refund. Repeated fractional
   refunds partition remaining balances, preserving exact paise. Failed refunds
   or transfers have bounded, audited retries only after conclusive provider
   failure. Unknown transfer/reversal outcomes are reconciled, never blindly reposted.

An explicit **synthetic expense budget** is required before planning transfers.
It is an application-side Test budget, not a deposit into Razorpay and not
evidence of provider balance. All provider costs are reserved independently of
refundable deposits and commission. Costs over budget, an external capture,
external transfer/reversal/refund or dispute freeze release for review.

The provider payment's `fee` is recorded as the fee total, with `tax` retained
as a component; tax is not added twice. The merchant's negotiated prices remain
unknown. Customer capture is the PG fee base; each recipient transfer is the
Route fee base. Our commission does not replace the original capture base.

## Test access and generated fixtures

Phone-verified users see only assigned invoices and their own payout records.
Copy the app identity from the Test payments screen and have the authorized
operator grant reviewed Test access privately. The client cannot self-grant.
The server-only `tk2FinanceOperators/{uid}` requires `enabled: true`, `mode: test`.

An operator can explicitly create a synthetic scenario. It generates an
immutable sample contract and owner/broker app references; the sample 5% fee
is labeled synthetic. It does not create a Firebase login, approve real KYC,
or silently collect money. Checkout still requires the payer's action.

Razorpay composite Test bank onboarding was attempted with synthetic fixtures
and returned **HTTP 403 Access is forbidden** for this merchant. Code for that
documented idempotent onboarding path exists; upstream enablement is needed.
Do not manufacture KYC, rotate shared keys or use undocumented endpoints.
Existing activated legacy Test destinations may be explicitly bound to
synthetic app identities with dashboard evidence expiring within 24 hours.
These records say `bankVerification: not_live_verified`; they cannot prove real
bank verification. Private account IDs/configuration never belong in Git.

## Recovery and operations

- The private scheduler reads at most five due jobs per invocation, with leases,
  no cross-project target and no broad client finance access. An operator can
  reconcile a particular invoice. Successful settlement/fully refunded records
  back off to daily checks; active work polls every five minutes.
- The original invoice, transfer/refund reservations, provider claims, prior
  failed attempt IDs, exact reversed/withheld amounts and append-only audit
  documents survive process restarts. Unknown outcomes remain visible for review.
- Provider restrictions, expired beneficiary evidence, missing expense policy or
  budget, fees exceeding the budget and any unexplained provider movement block
  release. Fix the verified cause; do not edit money fields to make a screen green.
- The older visit/rent Test APIs remain for compatibility. Historical paid flags
  and demo invoices are not automatically adopted as captured money.
- Production requires reviewed Live adapters/configuration, provider/compliance
  decisions, real signing/move-in authority, named operators, reserve/recovery
  policy and separate controlled real-money acceptance. This sandbox does not
  implement tax reporting, legal escrow or an accounting general ledger.

## Verification

```sh
node scripts/run-python-backend.cjs test
cd apps/flutter_app
flutter analyze --no-pub
flutter test --no-pub test/finance_screen_test.dart
# From the repository root, with JDK 21 and Firebase CLI:
firebase emulators:exec --project demo-trustkeyper-finance --only auth,firestore,storage "node scripts/test-finance-emulator.cjs"
```

`tests/backend/unit/test_finance.py` covers exact allocations, refunds, duplicate
callbacks, concurrency, uncertain HTTP recovery, release races, missing tenant
captures, bank revocation, external transfers, beneficiary identity claims,
private views, synthetic fixtures and automatic visit payouts. The native
emulator test exercises real Firestore transactions/repository/projections;
the rules tests deny every financial original and isolate each private view.

Full-suite limitations must remain visible: all 22 existing Flutter failures
reproduce on unchanged staging in `broker_document_states_test.dart`,
`design_layout_test.dart` and `document_request_visual_test.dart` (including
missing external artboards). New finance tests and analyzer pass. Physical
Android/iOS, real phone sign-in and real bank settlement are separate acceptance.
