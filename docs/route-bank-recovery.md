# Broker bank verification recovery

The Route subscription is independent of the checkout webhook. The new code only becomes operational after the receiver, the Live visit API, the worker flag and the subscription are in place. Keep the checkout subscription and its signing secret unchanged.

## How recovery works

1. Before sending a registration, the API saves the generated request reference and broker UID in the server-only `tkLiveRouteRequests` collection in the same transaction as the onboarding request. It records the returned account, product and settlement IDs when available before making further calls. No raw bank details are stored in these recovery records.
2. The separate `tkRouteWebhook` endpoint authenticates the exact request bytes using its own Live signing secret. It accepts only Route product events for the same linked account in the envelope and payload. It creates one private `tkLiveRouteHints` document per account. Later deliveries cannot replace it. It does not retain the payload or use the event as proof of a verified bank.
3. A status refresh can use the hint directly when the original account ID was saved. For a lost registration response the existing production worker fetches the account through the static IP, then matches the server-issued reference and current operation. It stores candidate IDs only. It checks up to four hints per scheduled run, retries temporary failures with backoff, and marks the hint for review after ten failures.
4. The broker opens Payments and refreshes. The app requires an approved profile, matching identity and a fresh provider result for a single active verified bank. Approval, rejection and clarification are evaluated from the current provider response. Old events cannot unlock broker tools. If the original response and all notifications are missing, or the product response has no bank verification evidence, support must recover the missing information.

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
