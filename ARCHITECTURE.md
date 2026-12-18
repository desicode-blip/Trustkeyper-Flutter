# Supported architecture

`apps/flutter_app` is the only application. Flutter provides broker, owner,
tenant and administrator interfaces on Android, iOS and web. Recipient links
enter the same app's scoped document-request flow. The offline UI Test entry
uses synthetic gateways and a separate debug-only Android package.

Firebase Authentication identifies users; Firestore stores participant-scoped
records. Firestore and Storage rules enforce access boundaries. Python 3.14
Cloud Functions in `functions/backend`, registered by `functions/main.py`, handle privileged identity, document, agreement,
notification and lifecycle operations. Firebase Hosting serves
`apps/flutter_app/build/web` with SPA fallback and cache-revalidation headers.
The functions codebase remains `authentication` for selected deployments.

The newer broker mobile and owner/tenant web journeys use `main_tk2.dart` and
`main_tk2_web.dart` in the same Flutter package. The existing callable names,
roles, Firestore document shapes, file grants and Test payment gates are retained
by the Python migration. Native Firebase Admin SDK adapters handle transactions,
Auth, private Storage copies and push delivery. The public marketing website's
four-route API is Python/Flask on Cloud Run in `website/api/web_api`.
`tests/backend_reference` is test-only reference code, excluded from deployment.
See `docs/python-backend-migration.md` for limitations and staging acceptance.

Client state must not authorize an account merge, signed agreement, payment,
payout or beneficiary verification. Administrators publish actual externally
signed documents using the protected admin workflow. Demo agreements are not
legally signable. Final provider transfer work remains deferred.

The primary Firebase project is `trustkeyper`; existing `.firebaserc` aliases
are preserved. Emulator tests use `demo-trustkeyper-rules`. Signing keys live
outside the repository. Secret Manager stores backend provider credentials;
no legacy application's environment file is required.

There is no active Expo/React app, Express API, pnpm monorepo, SQL schema,
Supabase client or Vercel build. Historical local code/data were archived, not
automatically migrated into Firebase. Remote services, DNS and customer records
remain unchanged. See `docs/handoff-status.md` and
`docs/product-requirements-coverage.md` for current product acceptance.

See [project structure](docs/project-structure.md) for the API/domain/infrastructure boundaries and [database ownership](database/README.md) for policies. The client still uses Firebase directly for permitted reads/writes; privileged operations pass through the Python API.
