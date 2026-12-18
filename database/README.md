# Database policies and ownership

This directory contains configuration, not a database server or customer data.

| File | Purpose |
|---|---|
| `firestore.rules` | Client role, participant, field and workflow access controls |
| `firestore.indexes.json` | Composite index definitions and field overrides |
| `storage.rules` | Client upload/read permissions, namespaces, size/content restrictions |

Both `firebase.json` and `firebase.python-emulators.json` reference these paths. The files moved from the repository root without policy changes in the 18 December structure cleanup. No data migration is required by a path move.

Firestore is document-based. Existing namespaces include `users`, `agreements`, `properties`, `ownerProperties`, `accountClosures`, `tenantSetups`, `rentPaymentIntents` and the `tk2...` journey collections. The rules file is the access-policy evidence; domain modules define business validation and transitions, and `functions/backend/infrastructure/repositories/` owns backend query mechanics. This is not a complete schema catalogue. Review the actual domain/query/rule definitions together when changing a document shape.

Firebase Admin SDK operations bypass client security rules. Their authorization must remain in the Python domain services. Do not treat a client rule or a filtered UI as authorization for trusted backend writes. Backend repository transactions use the native Firestore transaction adapter; client operations must satisfy both Firestore and Storage policies where applicable.

Rule regression clients are in `tests/backend_reference/rules-test/`. Run `npm run setup:rules`, then `npm run test:rules` against `demo-trustkeyper-rules`. Python domain/repository tests and native emulator acceptance live in `tests/backend/`.

Do not place credentials, service-account files, customer exports, generated Firestore data or payment payloads here. Schema/data migrations are separate, additive and staging-first. The handoff records differences between live staging policy and repository non-TK2 policy: a local path update is not approval to overwrite live rules. Deployment and production changes remain governed by `AGENTS.md`.
