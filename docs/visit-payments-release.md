# Visit-payment staging release — TrustKeyper 2.0.0+48

Application source: `9a1ba8c`; backend implementation source: `6ccddc1`. This release includes the
four newer staging changes through `8379875` and the visit-payment integration.
Later publication changes do not change that implementation. The target is
**trustkeyper-app-staging**, region **asia-south1**. Production has not been
promoted. Scope, source paths and arithmetic: [visit payments](visit-payments.md).

## Verified deployment

| Component | Verified result |
|---|---|
| Python Firebase functions | All 95 ACTIVE on Python 3.14, including six new payment functions and updated private-code confirmation |
| Auth guards | All six updated/new callable checks reject unauthenticated requests with HTTP 401 |
| Staging web | [Tenant/owner app](https://trustkeyper-tk2-staging.web.app/); four published asset hashes match the release |
| Website API | Existing Python/Flask health check returns HTTP 200 |
| Database | Seven composite indexes ready; visit/payment rules published, preserving unrelated live policy |
| Provider webhook | Dedicated Razorpay TEST webhook active for capture/order/refund events; valid raw-body signature accepted, unsigned body rejected |
| Actual provider test | ₹137 TEST capture → automatic webhook-created booking/private code → full ₹137 TEST refund processed |
| Recovery/idempotency | Receipt lookup recovered the original order; exact refund retry returned the original processed refund |
| Cleanup | Eight synthetic staging records removed; no real customer account or real-money transaction used |

The provider test used synthetic identities seeded through the authorised backend,
not real phone/carrier sign-in. The SDK returned a genuine signed sandbox callback.
The deployed webhook created the booking before callback confirmation; subsequent
confirmation did not create it twice. Refund submission first remained pending,
then provider status confirmed processed. Physical phone acceptance remains open.

The merchant test account has an active webhook for another app. It was left
unchanged. Test checkout uses fixed synthetic contact fields; the customer's
actual name/verified phone stay in Firebase. Merchant isolation, beneficiaries and
transfer/refund reconciliation need review before live-money launch.

## Automated and build checks

| Check | Result |
|---|---|
| Complete Python backend/website selection | 416 passed, including 44 visit-payment cases |
| Flutter TrustKeyper feature suite | 127 passed |
| Auth/Firestore/Storage security rules | 62 passed |
| Native Firestore transaction acceptance | Isolated demo-project capture/private-code/refund round trip passed |
| Flutter analysis | No issues found |
| Staging web release compilation | Passed with local web resources and PWA registration disabled |
| Android compilation | Signed release APK built after backend/web/provider verification, with pinned Flutter 3.38.6 and enforced Dart lockfile |

## Signed Android APK

[Download TrustKeyper 2.0.0+48](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-payments-2.0.0-48-9a1ba8c/TrustKeyper-staging-2.0.0%2B48.apk)
— [release/checksum/testing notes](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-payments-2.0.0-48-9a1ba8c).

- Package: `com.trustkeyper.mobile`; application label: **TrustKeyper**.
- Version: **2.0.0+48**; 87,326,118 bytes (83.3 MiB).
- SHA-256: `83fcc950fc86b0269db89b965f448480e74b4504334e7c9f79b07b7d36b41e0d`.
- Existing upload signature, manifest identity/version and 16 KiB ZIP page alignment verified.
- Signing material stays outside the repository; provider secrets stay in Secret Manager.

Use a test device/profile because the package is the existing app identity.
Follow [Aman's testing and Mac handoff](staging-access.md), using different verified
broker/tenant phone accounts. Staging test mode cannot become live merely by
replacing a key: the provider adapter rejects live keys.

## Limits

This implements **visit-fee** collection/refunds. Broker entitlements are test
ledger entries. Bank payouts, verified beneficiaries, rent/consultancy extensions
and live-money activation are not established. Razorpay Route readiness and Aman's
business/compliance approval remain required. Manual merchant refunds outside the
recorded cancellation operation need reconciliation review before live launch.
Actual Android device and Mac/Xcode acceptance remain open. Website SMS remains
disabled; app phone OTP uses Firebase independently. Other product gaps remain in
[product coverage](product-requirements-coverage.md).
