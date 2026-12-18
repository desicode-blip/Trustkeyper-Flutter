# Project structure and debugging

The Flutter app, trusted Python services and database policies have distinct owners. Function names and stored document shapes are preserved. These are source boundaries in the same project, not independent microservices.

```text
apps/flutter_app/                    Flutter application and Flutter tests
  lib/src/tk2/data/                  Managed-document gateway and account-scoped cache
functions/                          Firebase Python deployment source
  main.py                           Entrypoint only
  backend/bootstrap.py              Composition and export registration
  backend/api/                      Feature handlers, transport and public error mapping
    registry.py                     Explicit list of feature API modules
    function_catalog.json           Original staging endpoint inventory
    presenters/                     Public preview HTML, no database access
  backend/domain/<feature>/         Business rules and authorization, injected ports
  backend/infrastructure/
    repositories/                   Queries and transaction persistence
    firebase/                       Native Firestore/Auth/Storage/FCM SDK adapters
    identity/                       Account identity adapter
    files/                          Storage finalization, PDF and image processing
    payments/                       Test Razorpay transport/signatures
    email/                          Resend adapter
    http.py                         Bounded provider HTTP transport
  backend/shared/                   Semantic compatibility, crypto, safe diagnostics
website/api/web_api/                 Separate website contact backend
  bootstrap.py                      Configuration and dependency composition
  http.py                           Flask parsing, CORS, HTTP errors
  domain/                           Contact/OTP policy and abstract ports
  persistence/                      Memory and Firestore implementations
  integrations/                     MSG91, Resend and synthetic local delivery
database/                           Access policies and Firestore indexes
tests/backend/                      Ported unit, independent unit, emulator suites
tests/backend_reference/            Test-only original JavaScript and rule clients
tests/website/                      Website API tests
scripts/                            Local verification and release tooling
```

```mermaid
flowchart TD
    UI[Flutter widgets and workflows] --> Client[Client data gateways and sync]
    Client --> API[Python feature API handlers]
    API --> Domain[Domain services: validation and authorization]
    Domain --> Ports[Injected repository and provider ports]
    Ports --> Repo[Infrastructure repositories]
    Ports --> Adapters[File, identity, email and Test payment adapters]
    Repo --> SDK[Native Firebase SDK adapters]
    Adapters --> SDK
    SDK --> DB[(Firestore, Auth, Storage, FCM)]
    Adapters --> Providers[External providers]
    Client -->|permitted client operations| Rules[Database and Storage access rules]
    Rules --> DB
    Website[Website Flask HTTP] --> Contact[Website contact domain]
    Contact --> WebAdapters[Website persistence and delivery ports]
    WebAdapters --> DB
    WebAdapters --> Providers
```

## Where a change belongs

| Concern | Owner | Keep out |
|---|---|---|
| Widgets, forms, loading and retry states | Flutter feature screens | Admin SDK, provider credentials, trusted financial decisions |
| Managed-document upload and URL cache | `apps/flutter_app/lib/src/tk2/data/managed_document_repository.dart` | Widget state and backend business policy |
| Request parsing, service selection, public error codes | `functions/backend/api/<feature>.py` | Firestore queries and business transitions |
| Role/participant checks, state transitions, money arithmetic | `functions/backend/domain/<feature>/` | HTTP, Firebase SDK and deployment configuration |
| Queries, limits, timestamps and transactions | `functions/backend/infrastructure/repositories/` | Public API response decisions |
| Provider/file SDK calls and timeouts | `functions/backend/infrastructure/` adapters | UI and business authorization |
| Client access permissions and indexes | `database/` | Customer records, application secrets and data exports |
| Website contact/OTP policy | `website/api/web_api/domain/` | Flask, cloud SDK or provider requests |

The API composes injected domain dependencies. The domain decides whether an action is permitted; repositories implement the selected reads/writes. Infrastructure may use domain errors/types. Domain code must not import infrastructure or API modules. `tests/backend/unit/test_architecture.py` enforces these dependency boundaries and rejects direct query construction in API modules.

The Flutter app still has existing state/sync gateways such as `tk2_store.dart`, `tk2_cloud.dart` and `tk2_sync.dart`; this cleanup does not claim that every historical screen has been rewritten. Managed documents were an actual mixed concern: upload/MIME/path handling and URL caching now live behind an injectable gateway. Cache entries are scoped to the current account, failed lookups can retry, and results from an account that changed during the lookup are discarded.

The initial Python migration retains explicit compatibility helpers and generated internal function names in some domain modules. Those helpers preserve validation and arithmetic semantics while domain refactoring proceeds. They contain no network or SDK adapters. New code should use descriptive Python functions and direct imports; do not generate another combined API entry file.

## Trace an operation

From the repository root, inspect registrations without starting a server, initializing a Firebase app or reading credentials:

```bash
npm run inspect:api -- beginRentPayment
npm run inspect:api -- requestEmailOtp
npm run inspect:api
```

The output identifies the feature API source and, for service dispatch, the factory/action. Open that factory to see the domain constructor and injected repository/file/provider adapters. The tool lists metadata only and never invokes a handler or secret value.

| Example | HTTP/callable entry | Rule implementation | Persistence/provider |
|---|---|---|---|
| Email sign-in | `backend/api/email.py` | `domain/accounts/email_otp.py`, `email_identity.py` | `repositories/accounts.py`, `email/resend_email.py`, Firebase Auth |
| Test rent checkout | `backend/api/payments.py` | `domain/payments/rent_payments.py` | `repositories/records.py`, `payments/razorpay_test_provider.py` |
| Document submission | `backend/api/documents.py` | `domain/documents/document_requests.py` | `repositories/records.py`, `files/document_request_files.py` |
| Visit confirmation | `backend/api/tk2.py` | `domain/tk2/tk2.py` | `repositories/records.py` |
| Website contact | `website/api/web_api/http.py` | `web_api/domain/contacts.py` | `web_api/persistence/`, `web_api/integrations/` |

Paths beginning `backend/` in this table are relative to `functions/`. API modules import concrete implementations; use those imports to follow a call without searching the entire repository.

Unexpected callable service failures log JSON under logger `trustkeyper`: `request_id`, function name, operation, exception class and up to five code locations. The same ID is included in provider failure diagnostics. HTTP responses include `X-Request-Id`; Firebase callables use the function/request ID in server logs. Expected domain errors retain their existing public code/message. Website HTTP responses also include `X-Request-Id`, with safe failure locations logged under `trustkeyper.website.http`.

Do not add payloads, exception messages, tokens, file contents, headers, contact details or provider response bodies to diagnostic logs. Use synthetic fixtures when reproducing an issue. Public preview fallbacks still work if a read or hosted shell fails, with a safe diagnostic entry for the failed step.

## Run focused checks

```bash
npm run setup:backend
npm run test:backend
npm run test:website
npm run check:backend
npm run setup:rules
npm run test:reference
npm run test:rules
```

`test:backend` already selects all Python suites; use the virtualenv Python directly for a single file, for example `functions/venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_repositories.py` on Windows or `functions/venv/bin/python -m pytest -q tests/backend/unit/test_repositories.py` on macOS/Linux. Use `npm run test:backend` for the full Python suite.

With Java 21 and Firebase CLI available, native SDK/transport checks use an isolated loopback demo target:

```bash
firebase emulators:exec --config firebase.python-emulators.json \
  --project demo-trustkeyper-rules --only auth,firestore,storage,functions \
  "node scripts/run-python-backend.cjs test-emulator"
```

Use only synthetic `functions/.secret.local` values from `.secret.example` for emulator acceptance. For Flutter managed documents, run from `apps/flutter_app`:

```bash
flutter test --no-pub --concurrency=1 test/tk2/managed_document_repository_test.dart
flutter analyze --no-pub
```

These local commands do not deploy. Staging deployment, live-provider acceptance, paid actions, iOS signing/build acceptance and production promotion remain separate reviewed work under `AGENTS.md` and `docs/python-backend-migration.md`.
