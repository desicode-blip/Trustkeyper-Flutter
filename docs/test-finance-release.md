# TrustKeyper Test finance staging release — 21 December 2026

Implementation: [test-finance.md](test-finance.md). Ready-to-send draft:
[aman-payment-handoff.md](aman-payment-handoff.md). **Live remains disabled.**

## Source and deployment

- Finance implementation and shared Flutter screen: `8f61bef`.
- Final backend refund-status/concurrency corrections: `ca90cbe`.
- `trustkeyper-app-staging`, `asia-south1`: **113 ACTIVE Python 3.14 functions**.
  Eighteen new finance functions and the two earned-visit bridge functions were
  deployed; all eighteen finance functions were then updated with `ca90cbe`.
- [Staging Test payments screen](https://trustkeyper-tk2-staging.web.app/#payments).
  New web build/deployment succeeded; web and the existing Python website API
  health both returned HTTP 200. App source is unchanged between the two commits.
- Firestore received an additive finance policy only. The published rule bytes
  were fetched and checked; removing the finance insertion reproduces the prior
  live policy exactly. Do not replace unrelated live rules with a blanket deploy
  of the repository's different policy baseline.
- Dedicated Test finance webhook is enabled for capture/order/payment failure,
  refund, transfer, settlement and dispute events. All **four other provider
  subscriptions** were retained unchanged. No Live webhook was altered.
- Unsigned webhook HTTP 400; signed no-op HTTP 200; anonymous finance callable
  HTTP 401. The private five-minute scheduler rejects anonymous HTTP with 403;
  an actual authenticated Cloud Scheduler execution returned status code 0.

Firebase CLI reported failure to add the public invoker binding under the
existing organization policy. Deployment was verified independently from
ACTIVE function/runtime/update metadata and real requests. Callable/HTTP
services retain the staging project's existing Cloud Run transport pattern,
with Firebase Auth and raw-body HMAC enforcement. The scheduler retains
authenticated IAM invocation; its IAM check was not disabled.

## Automated verification

| Check | Result |
| --- | --- |
| Complete Python backend/website suite | 475 passed, including 59 finance cases |
| Auth/Firestore/Storage rule suite | 64 passed |
| Proposed additive live-policy finance access tests | 2 passed |
| Native Firestore transaction/repository/queue/capture/transfer/refund acceptance | 1 passed, rerun after the final backend fix |
| Shared finance Flutter screen | 6 passed, including month selection, account switching and stale-data isolation |
| Flutter analyzer | No issues |
| Release web build | Passed |
| Signed Android release build | Passed; signature, package/version and 16 KB ZIP alignment verified |

The full Flutter run had **575 passing and 22 failing tests**. All 22 failures
reproduce against unchanged `origin/staging`: fourteen broker document-state,
seven design-layout and one missing-external-artboard test. These remain
unresolved existing defects; this release does not claim a fully green app
suite. The full run included five finance tests; the subsequently added sixth
month-selection test passed separately. Xcode/device acceptance is not established.

## Actual Razorpay Test acceptance

Official checkout and its sandbox bank Success flow created actual Test captures
for synthetic invoices. The dedicated **deployed** webhook captured each invoice
before the local confirmation/reconciliation probe; this was not a signed replay
substituted for provider delivery. The probe used temporary synthetic domain
actors, not a real Firebase phone login, and removed their temporary operator grant.

The first ₹310 invoice allocated ₹100 rent, ₹200 refundable deposit and ₹10 held
maintenance. Its explicit **sample Test 5%** owner fee retained ₹5; the owner
received a payment-linked ₹95 transfer on hold, then a gated release to
`awaiting_settlement`. A ₹100 deposit refund processed without reversing owner
rent; the remaining ₹210 refund reversed the ₹95 transfer and processed. A
separate ₹25 brokerage capture/held transfer was also refunded. Refunding the
first invoice correctly blocked a later brokerage release.

The final combined flow against backend `ca90cbe` passed with **both** initial
captures preserved until owner and broker release. Both genuine deployed
webhook deliveries were observed before confirmation. The ₹95 owner and ₹25
broker transfers each moved from held to `awaiting_settlement`. The deposit
partial refund and both remaining full refunds processed; a final fresh
provider/Firestore audit verified each transfer fully reversed, both invoices
fully refunded, retained balances zero and review flags empty. The temporary
synthetic operator grant was removed. No real bank credit is claimed: neither
transfer supplied a recipient-settlement reference before reversal.

Observed **sandbox** provider charges (tax shown as a component of the fee,
not added again; these are not the merchant's negotiated Live rate card):

| Operation | Amount | Provider fee including tax | Tax component |
| --- | ---: | ---: | ---: |
| Rent/deposit/maintenance capture | ₹310.00 | ₹7.32 | ₹1.12 |
| Owner transfer | ₹95.00 | ₹0.28 | ₹0.04 |
| Separate brokerage capture | ₹25.00 | ₹0.60 | ₹0.10 |
| Broker transfer | ₹25.00 | ₹0.09 | ₹0.02 |

The synthetic expense budget covers provider costs independently of refundable
deposits. It does not put actual funds into the merchant's bank/provider balance.

Actual provider acceptance uncovered a status difference absent from the
initial mock: a fully refunded payment changes to `status: refunded`. The final
backend handles that as a terminal refunded capture and checks refund identity
as well as totals. Regression tests also cover a stale GET racing refund
completion and an external refund equal to an active refund budget. Earlier
synthetic records retain their historical review flag for audit; no financial
values were manually changed to make the final proof pass.

## Android artifact

- Version **2.0.0+49**, package `com.trustkeyper.mobile`, label **TrustKeyper**.
- Signed with the existing upload certificate; staging Firebase configuration
  was validated before compilation. Signing material remains outside Git.
- Flutter build input: `8f61bef`; `apps/flutter_app` is byte-identical in backend
  fix commit `ca90cbe`. Backend/provider corrections do not require another APK.
- APK: **87,555,498 bytes**.
- SHA-256: `fde6b517b1b1855ddcd30ecb367fc56d57093fa88567e8e0bfd8d540412f2dd8`.
- [Signed APK](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-finance-2.0.0-49-ca90cbe/TrustKeyper-staging-2.0.0%2B49.apk)
  and [release/checksum](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-finance-2.0.0-49-ca90cbe).

## Remaining external and acceptance gates

- The merchant's documented composite Test onboarding request returned **403
  Access is forbidden**. Existing explicit legacy Test fixtures support sandbox
  transfer testing but are not real verified bank beneficiaries. Product
  enablement/modern onboarding still needs Razorpay's decision.
- Aman must supply his staging app UID for reviewed Test operator/role access.
  No real user was silently promoted. See the exact linked handoff for the
  separate Live business, commercial, compliance and secure credential inputs.
- True recipient settlement/bank credit, real phone/physical Android/iOS flows,
  operational sign-off and all Live acceptance remain unverified.
- No production deployment, Live charge/payout, Live credential rotation or
  production schema change was performed. No PR was created.
