# Broker bank verification recovery

The Route subscription is independent of the checkout webhook. The new code only becomes operational after the receiver, the Live visit API, the worker flag and the subscription are in place. Keep the checkout subscription and its signing secret unchanged.

## Fast bank activation and closed-app delivery

The first [Razorpay composite response](https://razorpay.com/docs/api/payments/route/create-linked-account-composite/) can report penny testing in progress before the destination appears in a later read. For a single active INR bank with matching original request, phone, product and routing details, preserve its explicit pending bank reference when available. If no reference is supplied, retain only a keyed binding of a fully matched account number. Require a fresh exact match, signed webhook match and timely provider activation for this fallback. Masked digits alone are insufficient. Recovered GETs and retries cannot substitute for the first response. Existing registrations without this evidence still require review if no other bank verification result is available.

The API can receive a timeout or an incomplete reply even when Razorpay created the linked account. For that case it checks recent signed webhook hints for up to nine seconds and reads at most four distinct candidates. The Live account, request reference and phone must all match before the API can pin a bank ID. The scheduled recovery process continues independently if the response or event is late. A late matching reference wakes a parked check. Never repeat the registration to force a notification.

If the creation response lacks a valid modern settlement reference, the original submission can make up to seven short, read-only bank observations within 16 seconds. These stop on a conclusive response, transport failure or timeout. Subsequent checks can also record a pending bank while the product reference is missing or under review. Scheduled retries use minute boundaries so variation in the worker start time does not routinely add a five-minute delay.

An explicit pending result can identify the bank even while Razorpay still has activation fields to collect. Approval still requires a fresh completed result for the same bank. A fast activation with no pending observation stays under review unless an independent confirmation is available. Checks for an unresolved activation continue with bounded backoff. An error, a changed bank, a blocked broker or an unverified payout destination cannot trigger a success alert.

For a lost observation there are two optional enrollment settings on the Live API and recovery worker. Keep the earlier single-broker pilot intact. Neither setting can come from a client.

- `TK_ROUTE_REVIEWED_CREDIT` is the private `registration_key` selector for one reviewed first submission with a confirmed penny credit. Check its original request, matching Live webhook and timed activation. Never log or commit the selector or the inputs. After an approved rollout, a parked registration can be requeued by updating **only** its due time with a precondition on the reviewed document update time. Never set approval or verification fields manually.
- `TK_ROUTE_MANDATORY_PENNY_FROM` is for future registrations after Razorpay confirms mandatory testing on this merchant and the meaning of activation for the current bank. Use a Unix timestamp in seconds no earlier than both confirmation and rollout. Leave unset while awaiting confirmation. Do not infer the setting from a sample transaction. This enrollment gate preserves older bindings and is independent of the older `TK_ROUTE_PENNY_TEST_FROM` mode. Do not enable multiple merchant-wide modes.

Both settings require a matching webhook record and fresh Live checks including the original broker, phone, submission, product, bank suffix, IFSC, accepted terms, completed activation fields and no provider error. The activation must occur within 60 seconds after submission. The worker re-reads the provider destination before authorizing it. A changed destination will block payout even after enrollment.

To test, register the broker's phone for alerts before submitting. Leave the app closed and signed in. Check the scheduled worker and the matching `tkLiveBankNotices` email and push rows. Each must reach `accepted` independently. Confirm arrival with the broker since provider acceptance cannot establish lock-screen or inbox delivery. Reopening or refreshing a verified bank should create no second event.

## How recovery works

1. Before sending a registration, the API saves the generated request reference and broker UID in the server-only `tkLiveRouteRequests` collection in the same transaction as the onboarding request. It records the returned account, product and settlement IDs when available before making further calls. No raw bank details are stored in these recovery records.
2. The separate `tkRouteWebhook` endpoint authenticates the exact request bytes using its own Live signing secret. It accepts only Route product events for the same linked account in the envelope and payload. It creates one private `tkLiveRouteHints` document per account. Later deliveries cannot replace it. It does not retain the payload or use the event as proof of a verified bank.
3. A status refresh can use the hint directly when the original account ID was saved. For a lost registration response the existing production worker fetches the account through the static IP, then matches the server-issued reference and current operation. It stores candidate IDs only. It checks up to four hints per scheduled run, retries temporary failures with backoff, and marks the hint for review after ten failures.
4. The worker checks new registrations automatically. The broker may also open Payments and refresh. The app requires an approved profile, matching identity and a fresh provider result for a single active verified bank. Approval, rejection and clarification are evaluated from the current provider response. Old events cannot unlock broker tools. If the original response and all notifications are missing, or the product response has no bank verification evidence, support must recover the missing information.

## Automatic checks for new broker registrations

New submissions record a keyed phone binding and a due time on the private registration. The existing five-minute recovery worker checks up to four due registrations per run, with a transaction to prevent concurrent workers from claiming the same check. Retries back off to hourly and stop after 28 attempts or a terminal result. The worker never repeats registration. It requires the approved broker profile, matching phone, unchanged registration and an unclaimed destination. Existing verified registrations and bank edits are excluded. The app reads the saved status when reopened. A broker can also use **Payments → Refresh status**.

- For `settlement_accounts`, the server requires one matching active INR bank and an explicit verified result.
- For `settlements`, the server can observe [Razorpay's bank-specific pending state](https://razorpay.com/docs/api/payments/route/account-apis) directly on the managed account. Only a subsequent activation of the same bank can qualify through this path. The server also checks the original request, phone, account, product, submission time, bank suffix, IFSC, accepted terms, outstanding fields and verification errors. It binds the result to this broker and rechecks the destination before checkout and payout.
- A first lookup that already says activated without separate verification evidence cannot establish a pending-to-activated transition. [Penny Testing is conditional](https://razorpay.com/docs/payments/route/faqs). Keep ambiguous cases under review and preserve the existing one-registration pilot. Do not backdate a merchant-wide setting or resubmit bank details.
- To investigate delayed verification, check the last successful private worker invocation, then inspect only the registration state and next check time. Provider API errors and incomplete data can delay verification. No client should write a verified flag.

## When Payments still shows Review required

For an approved broker with a matched Route product, use **Payments → Refresh status** on the existing account. During the first 15 minutes after submission, a missing bank result on a new registration can show Pending. The clock starts at submission and a refresh does not restart it. A previously verified destination that loses verification evidence is suspended immediately.

Check the live visit API logs for the matching request time and the provider category `razorpay.route`. These categories only apply to revisions containing the diagnostics.

| Category | Check |
| --- | --- |
| `legacy_settlements_only` | The product includes `settlements` without a usable `settlement_accounts` list. Ask Razorpay which read endpoint returns the current settlement ID and bank verification status for this merchant. |
| `bank_result_missing` | The API could not confirm bank verification from the available result. Ask Razorpay to confirm whether bank verification is enabled and whether it completed. |
| `ambiguous_bank_configuration` | The configuration does not identify a single usable bank. Confirm the current active destination with support. Never pick the first entry. |

### Read-only account lookup on supported revisions

For an activated product with only legacy settlement data, the enrollment check validates the submitted suffix and IFSC digest before requesting the [managed account by ID](https://razorpay.com/docs/api/payments/route/account-apis) through the existing static IP. A mismatch or incomplete bank information produces `legacy_bank_unmatched` without a second lookup. The backend discards the raw account response.

- `legacy_pending`, `legacy_failed` and `legacy_inactive` distinguish the provider’s pending bank check, failed check and incomplete activation.
- `legacy_lookup_unavailable` means the request could not be completed. `legacy_unconfirmed` means the response did not meet the expected conditions.
- `legacy_activated_with_destination` confirms an active account with a legacy destination. A `ba_` destination cannot replace an `sa_` settlement reference. [Penny Testing](https://razorpay.com/docs/payments/route/faqs) is conditional. Keep the broker locked until a fresh, matching result confirms the active verified bank.

Keep personal details, raw responses and bank data out of logs and tickets. Do not repeat registration, edit the bank to trigger a check or change approval flags. After the provider resolves the issue, refresh the original account and confirm that Payments displays **Verified** before testing a paid visit.

See Razorpay's [composite registration](https://razorpay.com/docs/api/payments/route/create-linked-account-composite/) and [product lookup](https://razorpay.com/docs/api/payments/route/fetch-product-config/) examples.

## Conditional support for older Route bank IDs

Leave `TK_ROUTE_PENNY_TEST_FROM` unset unless Razorpay confirms the merchant's mandatory Penny Testing start time, that activation attests the current bank, and that the legacy destination identifies that bank. A reported credit alone does not supply this evidence. If the provider gives different semantics, keep this path off and use the confirmed API contract instead.

The setting is a server-only Unix timestamp in seconds. Never infer or backdate it from a broker's registration. A broker must have submitted after mandatory testing took effect, and the provider must report activation at or after that submission. A fresh Live account lookup must match the account, terms and completed fields with no bank error. The linked account reference, original submission, phone, IFSC and bank suffix are checked during enrollment. Only broker-owned registrations with a matching Route product and no modern settlement entry qualify.

The server stores the real `ba_` reference separately from `sa_`, the submission time and a keyed binding of the provider data. No raw bank number is recorded. A fresh check must match before approval, a new checkout or a new payout. A changed reference, activation timestamp, masked bank value, key or IFSC blocks the transfer and requires review. Support handles changes for these older destinations. Never rewrite a `ba_` reference as an `sa_` reference.

After staging validation and explicit production approval, coordinate the Firestore rules, services using broker access checks, visit worker and visit API. Enable the setting on the worker and API only after compatible code is ready. Preserve existing static egress. Refresh the original broker registration without resubmission. If disabling the feature later, suspend affected beneficiaries through the approved operations process as well. Removing the setting blocks fresh payment checks but does not rewrite stored access records.

### One-registration pilot

For an explicitly approved pilot on a newly registered bank with a reported penny credit, leave the merchant-wide setting unset. The operator can scope the API and recovery worker using `TK_ROUTE_PENNY_REGISTRATION`, the output of `registration_key` for the reviewed broker UID, account, product, request reference and server-recorded submission time in Unix seconds. Keep the selector and its inputs out of source control, logs and support replies. The selector limits eligibility. It cannot supply missing provider evidence.

Require explicit confirmation that the specific new bank received the matching penny credit before configuring a pilot. The [account lookup example](https://razorpay.com/docs/api/payments/route/account-apis) can omit the verification error field. The live legacy lookup can also return an empty string. Only the single-registration pilot accepts either variant with a positive activation delay of at most 60 seconds and no submission restriction. Missing timestamps, conflicting errors, incomplete fields, absent terms or a changed destination block the transfer. This is a TrustKeyper pilot decision using the reported credit and current account data. It does not establish merchant-wide coverage.

Both settings together disable this path. A pilot also requires activation within 15 minutes of the original submission. Fresh checks at registration, checkout and payout reject missing or conflicting evidence. The server does not initiate a new penny transfer. If Razorpay changes or contradicts the interpretation of the legacy fields, stop the pilot and review before any further collection. Reconcile outstanding payments before planned shutdown. Removing the selector blocks fresh checkout and payout checks. Separately suspend any stored beneficiary if access needs to be revoked.

## Production rollout after explicit approval

- Verify the project is `trustkeyper` and the existing Live visit API and worker use the approved static egress. Verify client reads and writes to the recovery collections are denied. Use the existing Python requirements and constraints.
- Package `functions/route_main.py` as `main.py` for the receiver. Use an isolated runtime account with Firestore entity creation only and read access to the independent `TK_ROUTE_WEBHOOK_SECRET` in Secret Manager. Do not grant checkout credentials. Expose the HTTPS handler solely for signed deliveries and check unsigned requests are rejected.
- Package `functions/live_visit_main.py` as `main.py` for the visit API and recovery worker. Preserve all existing bindings and egress. Enable `TK_ROUTE_RECOVERY=enabled` on the worker. Keep the existing schedule.
- In the correct Live merchant create a separate subscription for `product.route.under_review`, `product.route.activated`, `product.route.needs_clarification` and `product.route.rejected`. Use the exact receiver URL and independent secret. Never put the secret in logs, shell arguments or tickets.
- Check the next legitimate delivery, then confirm the broker can refresh without resubmitting. Historical events may require provider assistance. Do not create duplicate accounts or manually set verification flags.
- To roll back, disable only the new subscription and worker flag, restore the previous code revisions and preserve the private recovery records. Production changes require explicit approval.

## Validation

Use synthetic inputs in `tests/backend/unit/test_route_webhook.py` and `tests/backend/unit/test_live_onboarding.py`. Run `tests/backend/emulator/test_route_inbox.py` against a demo Firestore emulator only. Never use a real broker as a test fixture.

See [Route events](https://razorpay.com/docs/webhooks/route) and [webhook signature verification](https://razorpay.com/docs/webhooks/validate-test/).
