# Razorpay outbound IP

Only production (`trustkeyper`) uses a reserved IPv4 in Mumbai. Staging remains on dynamic outbound networking. Do not provision a staging address under the production approval. Only the verified production address goes to Razorpay for Live allowlisting. It is separate from the webhook URL.

## Scope

The function inventory in `scripts/razorpay-egress.cjs` covers the existing Gen 2 payment endpoints in each project. Recheck it when adding or promoting handlers. Some handlers only read local payment records. New functions with Razorpay secret bindings stop the audit until reviewed. A successful audit does not establish Route activation or permission to move money.

Laptop scripts such as `scripts/review-live-route.py` and `scripts/live-merchant.cjs` do not inherit cloud networking. Do not use them from a laptop for IP-restricted requests. Any future Live Route caller must run behind the verified production NAT before use.

## Rollout

Run from the repository root with Node 22 and a short-lived Google OAuth access token supplied privately as `CLOUDSDK_AUTH_ACCESS_TOKEN`. Never print or commit it. The read-only command is `node scripts/razorpay-egress.cjs PROJECT audit`. Substitute the exact project ID everywhere.

1. Confirm the exact target, functions and approved costs. For an existing network, audit first and skip provisioning if already configured. With authorization run `node scripts/razorpay-egress.cjs PROJECT provision --apply=PROJECT`. This enables Compute Engine if needed and creates a custom VPC, IPv4 subnet with Private Google Access, regional address and Cloud Router with manual Public NAT. Allow propagation before retrying. A partial deployment can incur charges. Inspect it before retrying.
2. Run `node scripts/razorpay-egress.cjs PROJECT probe --apply=PROJECT`. An ephemeral Cloud Run job checks its outbound address against two HTTPS IP echo services. Neither receives payment data. The job runs one task and is removed after the check. Inspect failed operations for residual jobs. Stop if the probe fails.
3. For one reviewed canary, run `node scripts/razorpay-egress.cjs PROJECT attach --apply=PROJECT VERIFIED_IP FUNCTION_NAME`. This patches only the two Direct VPC fields. The new revision routes all its outbound connections through the subnet, including any other external APIs it uses. Verify health, authenticated Test behavior, Firebase access and latency before proceeding one function at a time.
4. Repeat the audit and probe. Ensure the dynamic list is empty, serving revisions have all-traffic egress and the NAT has only the expected IP. Check again after any Firebase deployment. Keep the reservation while allowlisted.
5. For production, verify that the serving revisions have the expected source archive checksums, runtime, URLs, secret bindings and service identities. A network patch can rebuild the container from the existing source. Verify the production IP before sending it to Razorpay. Ask support to confirm observed source IP and Route activation. Keep real payments disabled until the separate launch requirements are met.

If a rollout fails, stop before touching further functions. Compare the affected function's previous network settings and serving revision. With approval restore only the previous network fields using the same narrow update mask. Suspend affected payment requests if the restored route is not authorized. Do not release an allowlisted IP or remove the network as part of a rollback.

See [Google Cloud Direct VPC for functions](https://docs.cloud.google.com/functions/docs/running/direct-vpc), [static outbound IP](https://cloud.google.com/run/docs/configuring/static-outbound-ip) and [Cloud NAT pricing](https://cloud.google.com/nat/pricing).

## Read-only Live verification after allowlisting

After specific approval, use a new, dedicated service account named `tk-rzp-read-` followed by twelve lowercase hexadecimal characters. It must have no project roles or keys and must not run any application. The existing shared payment runtime has no Live secret grants. Keep it that way. A separate approved operator action must provision a [conditional binding](https://docs.cloud.google.com/iam/docs/conditions-overview) for this account alone on each dedicated Live secret. Use only `roles/secretmanager.secretAccessor` and a condition of the form `request.time < timestamp("UTC_EXPIRY")` with at most 20 minutes left. Use the IP confirmed with Razorpay. This script does not create IAM grants.

`node scripts/razorpay-egress.cjs trustkeyper live-read --apply=trustkeyper APPROVED_IP TEMPORARY_READER_EMAIL`

The job checks two IP echoes before sending authenticated GET requests to Razorpay orders and transfers. It accepts only successful collection responses. An HTTP status is logged for each request, with no response contents. Check for orphan jobs after a timeout or interruption. Always remove both temporary bindings and the dedicated account, then verify cleanup independently. The check cannot prove that linked-account creation, actual transfers, refunds, webhooks or bank settlements work. Keep the separate [Live release checks](razorpay-live-readiness.md) in place.
