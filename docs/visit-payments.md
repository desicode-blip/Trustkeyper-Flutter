# Visit payments — Razorpay test integration

This implements the current TrustKeyper **visit fee** journey. The server charges
the listing's fee (₹0–500), in integer INR paise. It does not charge rent,
brokerage, a configurable commission or a new convenience fee. A ₹137 listing
creates an order for **13,700 paise**. A free listing creates a server-owned visit
without contacting Razorpay.

## Source ownership

- Flutter checkout/recovery: `apps/flutter_app/lib/src/tk2/data/visit_payment_repository.dart`.
- Firebase/SDK/local request persistence: `apps/flutter_app/lib/src/tk2/data/firebase_visit_payments.dart`.
- Tenant checkout screen: `apps/flutter_app/lib/src/tkweb/tkweb_tenant.dart`;
  the native preview uses the same store/gateway and existing Razorpay native SDK.
- Thin Python handlers: `functions/backend/api/visit_payments.py`.
- Pricing, identity, booking/refund rules: `functions/backend/domain/payments/visit_payments.py`.
- Bounded test provider requests: `functions/backend/infrastructure/payments/visit_test_provider.py`.
- Client database permissions: `database/firestore.rules`.

## API and records

| Function | Responsibility |
|---|---|
| `tk2BeginVisitPayment` | Verify the Firebase phone identity, listing, visiting hours/lead time, rate limit and server price; reserve one operation before creating its order |
| `tk2VisitPaymentStatus` | Recover an uncertain order by receipt and verify provider captures; recover the private booking/code and pending refund |
| `tk2ConfirmVisitPayment` | Check the standard checkout signature against the stored order, fetch provider state and accept only an exact captured payment |
| `tk2AbandonVisitPayment` | Persist a cancellation/tombstone; any later capture receives a full refund request |
| `tk2CancelVisit` | Authorise the customer/broker, apply the server-clock cancellation policy and process/recover the same refund |
| `tk2RazorpayTestWebhook` | Verify the raw-body webhook signature, fetch provider state and apply payment/refund events idempotently |

Existing `tk2ConfirmVisit` still checks the tenant-only four-digit code and its
lockout/window. For the new server-created visits it also requires a captured
payment or a free booking. Completion records a **Test broker entitlement**.
The Test finance worker checks the beneficiary and transfer separately.

New paid completions use `net_gateway_v1`. The broker earns the captured paise
minus the verified Razorpay payment `fee`. The [payment API](https://razorpay.com/docs/api/payments/fetch-with-id/)
defines that field as including GST. The separate `tax` field is recorded for
audit. For example, a ₹137 capture with a ₹3.23 fee including ₹0.49 tax gives
the broker ₹133.77 and assigns zero commission to TrustKeyper. This is a test
fixture. It does not establish a merchant rate. Route transfer expenses have
a separate reserve. Rent, consultancy and prior earned allocations are unchanged.

When the fee is unknown the visit can finish with status `fee_pending`. The
finance worker re-reads the provider payment before allowing a transfer. A
changed fee or capture fails reconciliation. Free visits never enqueue money.
See [the staging test guide](staging-testing-54.md) for the current checks.

All five supporting collections are server-only: `tk2VisitPayments`,
`tk2VisitOrders`, `tk2VisitCaptures`, `tk2VisitRefunds` and
`tk2VisitPaymentLimits`. Existing `tk2Visits` and `secret/code` are created by the
server, including free visits. Parties can read the visit; only its customer can
read the code. A broker can still add a gate pass. Clients cannot change payment,
refund, allocation or new-visit status fields. Legacy pilot status changes remain
non-financial and do not become verified gateway receipts.

```mermaid
sequenceDiagram
    participant T as Tenant Flutter/web
    participant S as Python Firebase API
    participant D as Firestore
    participant R as Razorpay TEST
    T->>S: Begin with persisted request ID + listing/time
    S->>D: Atomically reserve identity, price and attempt quota
    S->>R: Create order once
    S->>D: Bind gateway order
    S-->>T: Public checkout key + stored order/amount
    T->>R: Hosted/native checkout
    R-->>T: Checkout callback
    T->>S: Confirm callback / recover status
    R->>S: Signed payment webhook (when subscribed)
    S->>R: Fetch actual captured payment
    S->>D: Atomically claim capture + create visit/private code once
    S-->>T: Verified booking
```

A lost order POST response is recovered by its persisted receipt; the service
does not blindly repeat the order POST. A closed checkout retains the request on
the device. **Check payment status** uses that request, without opening another
checkout. The request is cleared after the journey is saved, or after the server
acknowledges abandoning it. Concurrent clicks and account changes are guarded.
Removing a home or passing its visit time before capture causes cancellation and
a full refund request. Replayed captures do not recreate codes or overwrite an
ended visit.

## Cancellation arithmetic and refunds

- Broker cancellation: refund the full captured amount.
- Customer cancellation strictly before five minutes from the server-created
  booking: retain 2% under the existing product policy; refund 98%.
- At/after five minutes: no customer refund under that policy.
- No-show: allowed only fifteen minutes after the scheduled visit; record half
  as the broker's test entitlement, with no customer refund.
- Abandoned/invalidated checkout followed by a late capture: request a full refund.

For ₹137, the early-cancellation retention is **274 paise (₹2.74)** and the refund
is **13,426 paise (₹134.26)**. The no-show test entitlement is **6,850 paise
(₹68.50)**. These values are retained and displayed without rupee rounding.
The 2% policy is **not a claim about Razorpay's negotiated gateway fee or GST**.
Provider processing fees and actual settlement deductions require merchant terms.

The persisted refund operation uses the same receipt and `X-Refund-Idempotency`
key on retries. A timeout leaves it pending. Only the provider's processed state
marks it processed; failed refunds require review. Refund webhooks/status recovery
cannot regress a processed refund to pending/failed.

## Staging and acceptance boundary

The API accepts only `trustkeyper-app-staging` or isolated `demo-*` projects, and
refuses live Razorpay keys. Existing approved test credentials and the webhook
secret stay in Secret Manager. No credential values belong in the repository,
APK, screenshots or test report.

Configure the **test-mode** merchant webhook to the deployed
`tk2RazorpayTestWebhook` HTTPS endpoint, subscribing to `payment.captured`,
`order.paid`, `refund.created`, `refund.processed` and `refund.failed`. Use the
existing approved staging webhook secret privately. Confirm auto-capture is
enabled in the merchant test configuration: authorised payments alone do not
book a visit. The old rent webhook remains separate.

Automated tests cover server pricing/phone identity, duplicate orders/captures,
signature rejection, SDK raw buffers, missing callbacks/order responses,
authorised-versus-captured states, exact refunds, abandoned/late payments,
refund uncertainty/webhooks, account changes, local acknowledgement and direct
database write denial. Native emulator acceptance uses only a `demo-*` project.
The release receipt records actual deployment/provider/device acceptance.

**Broker/owner payouts are not enabled by collecting a visit fee.** A verified
Razorpay Route linked account/product, beneficiary mapping and transfer/refund
reconciliation are still required. The editable `account.payout` preference is
not a verified provider beneficiary. Test allocations and pilot records are
excluded from real received-money totals. Aman must approve the business and
compliance flow before real-money launch. Post-token/rent/consultancy extensions
are separate from this visit-fee integration.

Official references: [Standard checkout](https://razorpay.com/docs/payments/payment-gateway/quick-integration/integration-steps/),
[webhooks](https://razorpay.com/docs/webhooks/),
[refund API](https://razorpay.com/docs/api/refunds/create-normal/).
