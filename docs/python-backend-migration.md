# Python backend migration

Source baseline: Flutter publication repository `origin/staging`, commit
`d2f7212`, fetched 17 December 2026. Work branch: `codex/python-backend`.
The newer staging broker/owner/tenant journeys are included. This branch does
not import unpublished changes from the separate historical checkout.

## Runtime and boundaries

The deployed application backend is Python 3.14 on Firebase Functions v2.
`functions/main.py` registers all **89 existing function names**: 86 callable
functions, two HTTP handlers and one Firestore event handler. The codebase name
remains `authentication`, in `asia-south1`. Function names, callable payloads,
domain error codes, secret parameter names, instance limits and file/database
namespaces remain compatible with the staging Flutter clients.

`website/api` is Python/Flask on Cloud Run. Its public contract remains:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` (`/healthz` compatibility alias) | Process health; Cloud Run uses `/health` |
| POST | `/api/otp/send` | Request website phone/email proof |
| POST | `/api/otp/verify` | Consume a website OTP and obtain a contact token |
| POST | `/api/contact` | Submit a verified enquiry |

Flutter, Firebase Auth, Firestore, Storage, Hosting, the mobile builds, public
site assets, security policies and client workflows are retained. The website
API is separate from Firebase Auth: its contact token cannot sign into the app.
Website SMS still follows the existing India/MSG91 contract. Firebase phone
sign-in and its country policy remain separate environment settings.

No live financial feature was enabled. Razorpay adapters remain Test-only.
Manual admin upload of externally signed agreements remains available. The
migration does not add AI extraction, automated eSign, real beneficiary
verification or previously planned product features.

## Implementation map

| Location | Responsibility |
|---|---|
| `functions/backend/api/` | Transport, named feature API modules and explicit endpoint registry |
| `functions/backend/domain/` | Framework-independent identity, agreement, tenancy, repair, inspection and payment rules |
| `functions/backend/infrastructure/repositories/` | Database queries and transaction units of work |
| `functions/backend/infrastructure/firebase/` | Official Python Firebase SDK adapters, native Firestore transactions, Auth, private Storage and FCM; API transport owns endpoint registration |
| `functions/backend/shared/compat.py` | Explicit undefined/null, strict validation, date, canonical JSON, array and exact arithmetic compatibility |
| `functions/backend/shared/crypto.py` | Python standard-library HMAC, hashes, secure randomness and constant-time comparison |
| `functions/backend/infrastructure/files/pdf.py` | pypdf, Pillow and ReportLab; private PDF validation, merging and camera orientation |
| `functions/backend/api/function_catalog.json` | Frozen staging endpoint inventory for regression checks |
| `tests/backend/test_ported/` | The original 265 domain characterization cases carried into Python |
| `tests/backend/unit/` | Independent native SDK, crypto, security and manifest checks |
| `tests/backend/emulator/` | Actual local Python SDK and transport acceptance |
| `tests/backend_reference/` | Frozen test-only JavaScript baseline, original unit tests and Firebase rule-test clients; excluded from deployment |
| `website/api/web_api/` | Separate HTTP, domain, persistence and delivery integration packages |
| `database/` | Client access rules and Firestore index configuration |

The initial domain conversion used AST-assisted translation, followed by
native adapter implementation and regression checks. The resulting business
modules are Python source. They do not execute JavaScript, launch Node, embed a
JavaScript interpreter or proxy requests to the reference implementation.
The compatibility helpers make sensitive semantic differences explicit; the
reference corpus provides a comparison while domains are refactored further.
Future changes should edit the Python services and their tests directly.

Node remains developer tooling for the Firebase CLI, Flutter build commands,
security-rule client tests and optional provider smoke drivers. Those smoke
drivers invoke the native Python provider through a developer-only stdin
bridge; credentials are not placed on command lines or echoed.

## Setup and local verification

Install Python 3.14, the committed Flutter SDK version and Java 21 for emulators.
Node is needed for CLI and repository tooling. On macOS, set
`TRUSTKEYPER_PYTHON=python3.14` if `python` does not select the pinned interpreter.
Installing the backend environment is optional for someone only compiling the
unchanged Flutter/iOS client.

```bash
npm run setup:backend
npm run test:backend
npm run check:backend

# Optional JavaScript reference and policy-client dependencies:
npm run setup:rules
npm run test:reference
npm run test:rules
```

The Python test command includes the website tests. The isolated native emulator
configuration uses functions 15001, Firestore 18080, Auth 19099 and Storage 19199:

```bash
firebase emulators:exec --config firebase.python-emulators.json \
  --project demo-trustkeyper-rules --only auth,firestore,storage,functions \
  "node scripts/run-python-backend.cjs test-emulator"
```

Copy `functions/.secret.example` to ignored `functions/.secret.local` for demo workers.
Never invoke a real delivery provider as part of local acceptance. Native
integration tests require a `demo-` project and loopback emulator hosts and use
anonymous emulator credentials. No customer records are test inputs.

Verified during the migration: all 265 original reference unit cases, 265
ported Python cases, 23 independent native cases, 13 frozen JavaScript-result
comparisons, 31 website cases and seven native emulator acceptance cases passed.
The separate security-rule suite passed all 61 cases. The emulator loaded all
89 Python exports and exercised an HTTP handler, an unauthenticated callable
and an authenticated profile read through the actual callable protocol.
Counts refer to separate suites; the reference corpus is not additional
production feature coverage. See [validation notes](python-backend-validation.md)
for the inherited iOS preflight failures and unverified release surfaces.

## Deliberate safety and reliability details

- Firestore uses the native async SDK with five-attempt transactions. Bounded
  jitter between retries avoids synchronized contention. A shared worker loop
  prevents pooled gRPC channels from crossing per-request event loops.
- Storage resolves the active Firebase project's bucket and rejects an explicit
  cross-project bucket. This removes the old hardcoded production bucket from
  staging service construction.
- Production file finalization uses a generation-pinned, create-only server-side
  rewrite with private metadata and download-token removal. Firebase's Storage
  emulator returns 501 for `rewriteTo`; only a loopback **demo** environment can
  substitute pinned download/create-only upload. Production has no such fallback.
- Firebase Python SDK 0.7.0 hardcodes Firestore trigger retry to false and exposes
  no retry option. The registration adapter preserves the existing true retry
  value in its discovery manifest. A regression test checks the emitted setting;
  review this localized workaround when upgrading the SDK.
- The website now consumes OTPs atomically, reserves pending deliveries and
  cleans up a failed send only if its challenge still matches. Existing OTP
  records without the additive `status` field remain readable as sent records.
- Website rate-counter IDs are hashed. Limits, hourly windows and collection
  names are retained; old hourly counters simply age out. No migration deletes
  those records. Configure TTL/retention separately after review.
- Proxy headers are trusted only for explicitly configured hops; raw caller
  `X-Forwarded-For` cannot bypass limits on a direct local connection. Cloud Run
  defaults to one trusted hop; confirm the setting for any additional proxy.
- Provider requests have bounded timeouts and disable redirects. Errors and
  local sender implementations do not print OTPs, tokens, provider bodies or
  credential values. Cloud Run rejects memory stores and local delivery modes.

## Staging release procedure

The staging deployment and its acceptance limits are recorded in [the release receipt](staging-python-release.md). Test-only behavior remains Test-only. Production promotion is a separate action governed by `AGENTS.md`.

1. Recheck the latest staging source, run the complete migration checks and read
   the diff. Confirm the release target is `trustkeyper-app-staging`.
2. Verify the active staging bucket, secret bindings, service identity, IAM and
   the 89-name API inventory against current dashboards. Do not print secrets.
3. Back up the current function inventory and record its source revision/runtime.
   Do not blindly deploy repository Firestore rules: the staging handoff says
   live non-TK2 policy differs from the repository.
4. Deploy reviewed function groups to staging with explicit function selection.
   Preserve regional names, existing IAM and secret bindings. Check generated
   manifests before accepting any function deletion, runtime or IAM proposal.
   `prepare-tk2-functions.cjs` can assemble a Python-only three-function TK2
   bundle; it never deploys it.
5. Exercise app login, same-account email binding, public/private property links,
   visit confirmation, immutable uploads, notification retries and Test payment
   reconciliation. Verify Web, Android and iOS clients against this backend.
6. Deploy the reviewed website container separately and check provider delivery,
   contact proof, duplicate submission and persisted lead behavior.
7. Promote only after staging acceptance. Rollback redeploys the recorded prior
   source/runtime with explicit function selection; it does not restore old
   security rules or overwrite application data.

Python runtime support and runtime configuration are documented by
[Firebase](https://firebase.google.com/docs/functions/manage-functions) and
[Google Cloud](https://docs.cloud.google.com/functions/docs/runtime-support).
Local Windows verification does not certify an iOS build, a Cloud Run container
build on Linux, live provider delivery or commercial/payment compliance.

## Structure cleanup, 18 December 2026

The migration is now organized by API, feature domain and infrastructure. Tests and JavaScript reference modules are outside the Functions upload root. Policy files moved unchanged to `database/` and both Firebase configurations use the new paths. See [project structure and debugging](project-structure.md) for the current map. Earlier validation counts above describe the original migration; [structure validation](structure-cleanup-validation.md) records checks for this cleanup.
