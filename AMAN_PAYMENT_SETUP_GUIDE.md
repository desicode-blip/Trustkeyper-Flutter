# TrustKeyper payment setup and staging handoff for Aman

Updated 22 December 2026. Start here after pulling `staging`.
This file contains instructions and public references only. Credentials, bank
details, customer data and private provider account references stay outside Git.

## 1. Fees: Aman does not make a separate fee settlement

No separate manual payment by Aman to Razorpay is part of this integration.
There is also **no assumed special negotiation or discounted pricing deal**.
We need to verify the merchant's currently applicable fees, not ask Aman to
negotiate a new deal or pay a fee to finish the code.

Razorpay normally deducts processing fees and applicable tax from the merchant
balance and accounts for transfers/refunds before settling the net funds to
the merchant bank. Owner/broker Route transfers and Razorpay's charges are
separate entries in that balance. See [Razorpay's settlement calculation](https://razorpay.com/docs/payments/settlements).

The PG fee base is the **whole customer capture**. The Route fee base is the
amount transferred to **each** recipient. TrustKeyper's commission does not
replace those bases. Provider charges reduce the merchant's available balance;
insufficient available funds can prevent a transfer. No separate fee checkout
or manual payment from Aman is implemented. See [the provider's fee/balance explanation](https://razorpay.com/docs/payments/route/transfer-fees-example).

These concepts must remain distinct:

| Item | Meaning |
| --- | --- |
| TrustKeyper commission | Our explicit contractual fee, allocated by the backend |
| Razorpay PG/Route fee | Provider charges applied to the capture/transfers |
| Merchant settlement | Net funds sent by Razorpay to the merchant's bank |
| Recipient settlement | Funds sent to the owner's/broker's verified destination after release |
| App Test expense budget | A synthetic reservation in Firestore; it does not fund Razorpay |

### Actual sandbox calculations already verified

These are observations from the Test proof in
[the release receipt](docs/test-finance-release.md), not a verified Live rate card.
Tax is included in each reported provider fee below and must not be added again.

| Operation | Gross amount | Provider fee including tax | Tax component |
| --- | ---: | ---: | ---: |
| First tenant capture | ₹310.00 | ₹7.32 | ₹1.12 |
| Owner transfer | ₹95.00 | ₹0.28 | ₹0.04 |
| Separate brokerage capture | ₹25.00 | ₹0.60 | ₹0.10 |
| Broker transfer | ₹25.00 | ₹0.09 | ₹0.02 |

The sample first invoice is ₹100 rent + ₹200 deposit + ₹10 maintenance.
Its explicitly synthetic 5% owner fee is ₹5, giving the owner ₹95.
Capture plus owner-transfer charges total ₹7.60. If TrustKeyper absorbs both,
that sample rent commission contributes **₹5 − ₹7.60 = −₹2.60**, before other
costs. The separate brokerage incurs ₹0.69 of observed provider costs while
the broker's agreed Test entitlement remains ₹25. A platform expense budget
is required; refundable deposits cannot silently pay the deficit. This sample
does not establish our Live commission or a promise of profitability.

### How to obtain the real applicable fees

1. Open the existing **Paravent / Trustkeyper** merchant in Razorpay, select
   Live mode and view the applicable payment/settlement reports and any
   account pricing document. No new merchant is needed.
2. Ask the merchant owner for the current fee schedule/standard plan or an
   existing commercial offer if one actually exists. No negotiated offer is
   presumed. Record payment-method rates, Route transfer basis/minimums, taxes
   and effective dates. Check whether settlement, verification, refund/reversal,
   return, dispute, setup/annual/platform charges apply to this account.
3. If pricing is not available, ask Razorpay Support for the complete applicable
   account schedule. It is a request for information, not a payment instruction.
4. Record the schedule's private location and who absorbs each cost. Keep
   statements containing bank/customer data in the company's private records.

## 2. Get the app and complete source

- Repository: [Trustkeyper-Flutter, staging](https://github.com/desicode-blip/Trustkeyper-Flutter/tree/staging).
- [Signed TrustKeyper Android APK 2.0.0+49](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-finance-2.0.0-49-ca90cbe/TrustKeyper-staging-2.0.0%2B49.apk).
- [Release and checksum](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-finance-2.0.0-49-ca90cbe).
- [Staging Test payments](https://trustkeyper-tk2-staging.web.app/#payments).
- Backend target: `trustkeyper-app-staging`, region `asia-south1`.
- APK SHA-256: `fde6b517b1b1855ddcd30ecb367fc56d57093fa88567e8e0bfd8d540412f2dd8`.

Clean checkout:

```bash
git clone --branch staging https://github.com/desicode-blip/Trustkeyper-Flutter.git Trustkeyper
cd Trustkeyper
git log -3 --oneline
```

For an existing clean checkout already on `staging`:

```bash
git status --short
git fetch origin staging main
git pull --ff-only origin staging
```

Preserve local edits and Mac signing work before changing branches. Do new
development on a feature branch based on staging. The complete Flutter app,
Python Firebase backend, Python website API, rules, tests and documentation are
in this repository. The signed binary is a release asset linked above; signing
material and local build output are excluded from Git.

## 3. What is already implemented and verified

| Component | Current evidence |
| --- | --- |
| Backend | 113 ACTIVE Python 3.14 functions on staging at the verified release |
| Finance | Explicit Test contracts, server-priced invoices, exact integer-paise splits and separate brokerage/consultancy invoices |
| Payouts | Payment-linked held owner/broker transfers, release gates, reversal/refund recovery and private five-minute reconciliation |
| Actual Test proof | ₹310 and ₹25 captures delivered by the deployed webhook; ₹95 owner and ₹25 broker transfers held/released, then fully reversed/refunded |
| Final financial audit | Both new invoices fully refunded, retained balances zero, no review flags; temporary synthetic operator grant removed |
| Automated checks | 475 Python tests, 64 rules tests, 6 finance screen tests; native Firestore acceptance and additive-policy checks passed |
| Existing limitations | Full Flutter run has 22 failures reproduced on unchanged staging; physical Android/iOS and real bank credit are not certified |
| Live | Disabled. No production deployment or real-money transaction was performed |

See [full verification](docs/test-finance-release.md) and
[implementation/recovery design](docs/test-finance.md). The app name remains
TrustKeyper; existing `tk2` code/scheme identifiers are internal project names.

## 4. Exactly what Aman needs to supply, and how to obtain it

| Item | How to obtain/create it | Where it belongs |
| --- | --- | --- |
| Own staging app UID | Sign in to staging, open Test payments and press **Copy my app identity for Test access** | Send the UID and requested Test role to Ajay/authorized administrator; no password/OTP |
| Test finance access | Administrator verifies the intended UID and grants the server-owned Test role described below | Staging Firestore only |
| Applicable provider prices | Current merchant plan, dashboard/report evidence or provider confirmation; no special negotiated deal assumed | Private commercial records, summarized without customer data |
| Composite onboarding access | Ask Razorpay to investigate the actual Test `POST /v2/accounts` 403 and enable the intended supported onboarding path | Existing support thread if available; draft below |
| Live use-case approval | Merchant owner confirms provider approval covers rent, deposit custody/holding duration, brokerage, visit fees and intended overseas payment methods | Written provider/business decision |
| Business money-flow policy | Approve owner fee and base, co-owner shares, maintenance/repairs, brokerage/consultancy payers, release dates, signing/move-in authority, refunds and deposit deductions | Versioned approved specification |
| First real owner and broker | Consenting participants sign in for their UIDs and complete provider-managed bank/name/KYC onboarding for the correct contract roles | Razorpay/private beneficiary records |
| Original Live credential source | Authorized owner locates the existing saved secret or secure-store reference; secret is masked in the dashboard | Approved private secret store, never chat/Git |
| Finance operations | Name payout/bank-change/refund/dispute approvers, reconciliation/support owner, limits and reserve/recovery policy; accountant confirms tax/invoicing treatment | Written operating policy and business/compliance sign-off |

The activated merchant and approved website were already checked. Aman is not
being asked to create another merchant, repeat completed merchant KYC, or send
Razorpay a separate payment for transaction fees.

## 5. Enable the existing Test screen and generate a scenario

1. Aman signs in with his own phone and copies his UID from the screen.
2. Ajay/authorized server administrator verifies that UID and the requested role,
   selects **`trustkeyper-app-staging`**, then creates/updates the document
   `tk2FinanceOperators/<VERIFIED_STAGING_UID>` with these typed fields:

   ```json
   {"enabled": true, "mode": "test"}
   ```

   The UID is the document ID, not an email address. The client cannot grant
   this permission, and the temporary acceptance-test operator was removed.
3. Administrator checks the private `tk2FinanceConfig/test` destination evidence
   and its expiry. Legacy Test bank bindings require fresh authorized sandbox
   evidence and expire within 24 hours. Existing private destination references
   must be verified; do not invent `acc_...` or product IDs. Do not extend old
   evidence without checking it again. If evidence expired, the screen will
   block scenario creation until the administrator renews the verified fixture.
4. Aman refreshes the Test screen, selects **Create synthetic Test scenario**,
   and explicitly confirms. The backend creates the sample contract, synthetic
   owner/broker references and idempotent virtual expense budget. It does not
   create real owner/broker logins, legal signatures or bank verification.
5. Create the current rent/deposit invoice and the separate brokerage invoice.
   Open each through **Pay / resume in Razorpay Test** and complete the gateway's
   sandbox flow. Use Test payment fixtures; no Live card/bank payment is needed.
6. Reconcile held transfers, then release due Test transfers after all gates
   pass. For a combined success test, keep the first rent capture intact until
   the broker has also released. A refunded first invoice blocks release.
7. Use **Refund components** for exact paise refunds. Wait for each refund to
   process before requesting another. The backend reverses transferred portions
   before the customer refund. Unknown outcomes require reconciliation.
8. Check separate transfer, release and recipient-settlement states. A released
   transfer is not proof that money reached a real bank account.

The server-only Test configuration fields used by `finance/scenarios.py` and
`finance/service.py` are listed here for the administrator. Use the current
verified private references, not a copy of someone else's account data:

| Field in `tk2FinanceConfig/test` | Required value/source |
| --- | --- |
| `mode` | String `test` |
| `enabled` | Boolean `true` for the approved Test workspace |
| `ownerAccountId` | Existing verified sandbox owner reference fetched using Test credentials |
| `brokerAccountId` | Existing verified sandbox broker reference fetched using Test credentials |
| `testEvidence` | Identifier of the fresh manual sandbox evidence, using letters/numbers/underscore/hyphen |
| `evidenceExpiresAtMs` | Integer Unix milliseconds after the check, no more than 24 hours ahead when binding |
| `visitRouteFeeBudgetPaise` | Explicit nonnegative integer Test expense budget per visit transfer; not a negotiated fee rate |

The scenario generator already supplies its separate sample contract's
`routeFeeBudgetPaise` and virtual budget. Do not top up a real Razorpay account
to make synthetic records work. Wait/reconcile while transfers are processing;
held transfer creation and customer refunds need not finish immediately.

Contract/order/invoice/refund operations have stable references for retries.
Do not manually edit captured/paid/refunded amounts or bypass phone, bank or
release gates to make a Test screen pass.

## 6. What gets generated, and by whom

| Artifact | Generator / procedure | Current state |
| --- | --- | --- |
| App UID | Firebase Auth after the user's own login; copy in the app | Aman supplies his own UID |
| Test contract/invoice/operation reference | Finance screen and Python finance service | Implemented; idempotent |
| Order/payment ID and signed checkout result | Razorpay Test checkout, initiated by the backend | Actual Test captures verified |
| Transfer/reversal/refund IDs | Razorpay responds to the backend's reserved operation | Actual Test proof verified |
| Linked-account/product reference | Provider onboarding creates the real reference after the supported setup | Composite Test creation is currently blocked by 403 |
| Settlement ID/UTR | Provider/banking settlement processing, when available | Not generated manually; real bank credit unverified |
| Test API credentials | Existing Razorpay merchant's Test keys, already installed in staging Secret Manager | Reuse; no new Test key needed |
| Webhook secret/configuration | Authorized integration administrator sets a private endpoint secret and provider subscription | Dedicated Test finance hook already configured |
| Current Live fee schedule | Merchant's applicable plan/provider confirmation | Must be obtained; code cannot generate contractual pricing |
| Business/legal consent | Authorized business/compliance owners and participants | Requires their decision; code cannot create consent |

### API credentials: where they come from

The normal dashboard path is **Account & Settings → API Keys** in the selected
Test/Live mode. New keys are generated there by authorized users. The secret
must be saved privately at creation; it is not subsequently displayed in full.
See [Razorpay API keys](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys).

For this merchant, an active Live key already exists and another integration
uses the merchant. Locate the existing approved private secret first. Missing
access is not permission to regenerate/rotate that shared credential. Any new
Live secret/rotation needs its own approved operation and coordination with
every affected integration; no Live credential operation is requested here.

The currently used staging secret **names**, not their values, are:

```text
RAZORPAY_TEST_KEY_ID
RAZORPAY_TEST_KEY_SECRET
RAZORPAY_TEST_WEBHOOK_SECRET
```

They are declared in `functions/backend/infrastructure/firebase/payment_secrets.py`.
Provider secrets stay on the Python backend. The Flutter app receives only
the public checkout identifier returned for an authorized Test invoice.

### Webhook setup, if a reviewed endpoint needs provisioning

Use Test mode → **Account & Settings → Webhooks**. Find the existing finance
endpoint before creating anything:

```text
https://asia-south1-trustkeyper-app-staging.cloudfunctions.net/tk2FinanceWebhook
```

For an authorized new configuration, add its HTTPS URL, matching private secret
and supported events; enable it and verify signature rejection/real delivery.
The secret can be a separate securely generated value; it is not the API secret.
Do not print a generated secret in a shared terminal/chat. For the existing
staging hook, retain its already-installed secret rather than generating a
different value that would break signature verification.
[Official webhook setup](https://razorpay.com/docs/payments/dashboard/account-settings/webhooks).

Current events: `payment.captured`, `order.paid`, `payment.failed`,
`refund.created`, `refund.processed`, `refund.failed`, `transfer.processed`,
`transfer.failed`, `settlement.processed`, `payment.dispute.created`,
`payment.dispute.won`, `payment.dispute.lost`, `payment.dispute.closed`.
Preserve the other applications' subscriptions. Future Live setup requires a
reviewed Live endpoint/adapter; do not point Live events at this Test handler.

### Real beneficiary onboarding, after approval

An authorized merchant administrator uses **Route → Accounts → Add Account**
and completes the provider-required details and bank/name verification with
the participant's consent. Razorpay creates the account reference; engineering
fetches the matching product/activation state through the supported integration.
An Activated label alone does not prove the intended app UID/contract binding.
[Official linked-account onboarding](https://razorpay.com/docs/payments/route/linked-account).

Never substitute invented KYC/bank details for a real participant, expose
beneficiary data in Git, or treat a saved app bank preference as verified.
The current code enables synthetic **Test** destinations only. Real Live
beneficiary onboarding/bank changes still require reviewed implementation and
the business/provider decisions above.

## 7. Draft Razorpay support query — not sent

Use Dashboard **Help → Create support ticket**, or reply to the relevant existing
ticket. See [official support instructions](https://razorpay.com/docs/payments/dashboard/support).
The authorized merchant owner reviews and sends this draft:

> Our legal business is Paravent and the brand is Trustkeyper. The merchant is
> activated and Route is accessible. Our supported composite linked-account
> onboarding request, POST /v2/accounts with Test credentials and synthetic
> fixtures, returned HTTP 403 “Access is forbidden.” Please confirm/enable the
> intended Test onboarding capability and tell us the supported account/product
> activation and bank-verification flow for this merchant. Existing legacy Test
> destinations can be fetched and Test transfers have worked. Please also
> provide the current applicable PG and Route fee schedule, tax treatment and
> any other applicable verification, settlement, refund/reversal, return,
> dispute or platform charges. We are not assuming negotiated rates or asking
> to change shared keys. Please confirm the approval requirements for our rent,
> deposit holding/custody, broker/visit-fee and intended overseas-payer use cases.

Add the merchant/reference details privately in the provider dashboard as
needed. Engineering has the private attempt reference. Do not attach API
secrets, bank details or customer records to this repository.

## 8. Pull, inspect and test the implementation

| Concern | Source |
| --- | --- |
| Shared payment UI and data gateway | `apps/flutter_app/lib/src/features/payments/` |
| Firebase callable/webhook/scheduled entry points | `functions/backend/api/finance.py` |
| Allocation, invoices, refunds, beneficiaries and release/reconciliation | `functions/backend/domain/payments/finance/` |
| Native Python Razorpay HTTP | `functions/backend/infrastructure/payments/finance_test_provider.py` |
| Database adapter | `functions/backend/infrastructure/repositories/finance_records.py` |
| Secret declarations | `functions/backend/infrastructure/firebase/payment_secrets.py` |
| Server-only originals and private view rules | `database/firestore.rules` |
| Finance domain tests | `tests/backend/unit/test_finance.py` |
| Real Firestore emulator flow | `tests/backend/emulator/test_finance_native.py` |
| Finance UI tests | `apps/flutter_app/test/finance_screen_test.dart` |

Use pinned Flutter 3.38.6 and the committed lockfile. Backend tests need Python
3.14; tooling uses Node 22; local Firebase emulator tests need JDK 21. Install
the documented prerequisites, then from the repository root:

```bash
npm run setup:backend
npm run test:backend
npm run setup:rules
npm run test:rules
```

From `apps/flutter_app`:

```bash
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub test/finance_screen_test.dart
```

These commands test local code/emulators, not Live payments. Source inspection
does not require a provider secret. Do not run a production deploy, change a
default Firebase target, or replace the staging rules baseline just to test.

### Mac/iOS staging build

Read [mobile staging setup](docs/TRUSTKEEPER2-MOBILE.md) and
[Apple prerequisites](docs/ios-macos-setup.md) before native changes. Reuse the
shared Flutter screens and existing Apple team; Android signing files and
Razorpay secret values are not needed for an iOS client build.

The plist/bundle mismatch is fixed. Xcode, the downloader, phone-auth callback
and preflight now agree on the existing `com.trustkeyper.tk2` staging app.
An old local plist is backed up and repaired after validating its replacement.
With the documented Mac prerequisites and staging Firebase access, run:

```bash
git pull --ff-only origin staging
bash scripts/build-ios-staging.sh
```

This prepares dependencies/configuration and compiles a debug simulator app.
Use the `tk2` scheme and authorized Apple team for a signed device run. No
manual source/configuration changes or new app registration are needed.
See [the fix and verified checks](docs/ios-staging-configuration-fix.md).
Actual Xcode compilation/device acceptance still needs the Mac; the Windows
configuration tests do not certify native execution.

## 9. Aman reply template

```text
Staging UID and requested Test role:
Other consenting Test participant UIDs/roles, if needed:
Current applicable pricing document/support reference (no assumed negotiation):
Composite Test onboarding support reference/status:
Approved rent/deposit/broker/visit use-case reference:
Owner fee/base, shares, brokerage/consultancy payers and release/refund policy:
Real participant onboarding status (details remain with provider):
Approved private source/reference for the original Live secret (not its value):
Named finance approvers, reserve/recovery owner and business/compliance sign-off:
Mac/iOS build/device result:
```

Only the staging UID/approved role and valid Test fixture configuration are
needed to use the existing synthetic Test workspace. The remaining decisions
are for Live readiness. Ajay's separate approval of the concrete production
credentials/deployment and real-money acceptance is still required.
