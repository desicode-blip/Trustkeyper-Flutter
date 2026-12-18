# Structure cleanup validation — 18 December 2026

Branch: `codex/python-backend`, continuing migration commit `018f96b` over publication staging `d2f7212`. `origin/main` and `origin/staging` were fetched and compared before work. This is local implementation evidence; it is not deployment or product acceptance.

The cleanup separates API/transport, feature domain rules, persistence and provider/SDK adapters. The website has its own HTTP/domain/persistence/integration packages. Database policies/indexes moved to `database/`, and tests/reference fixtures moved outside the Functions deployment root. Flutter managed-document transport/cache moved out of its screen into an injected data gateway.

| Check | Result | Scope |
|---|---|---|
| Full Python default suite | 358 passed | 265 domain characterization cases, 23 prior native checks, 13 independent staging-result vectors, 25 new architecture/API/repository/diagnostic cases, 32 website cases |
| Native Firebase emulator acceptance | 8 passed | Real SDK transactions and contention, extracted repository query order/update timestamps, private file finalization, visit rules, Auth and callable/HTTP transport |
| Original JavaScript reference | 265 passed | Frozen baseline remains runnable at its new test-only location |
| Security-rule emulator suite | 61 passed | Firestore and Storage policy/client regressions |
| Focused Flutter tests | 53 passed | Managed-document gateway/cache, plan and journey tests, broker desk gate |
| Flutter analysis | Passed, no issues | Pinned Flutter 3.38.6/Dart 3.10.7, committed dependency lockfile retained |
| Project-layout tooling | 5 passed | Runtime/database/test ownership and root tooling |
| Browser bootstrap recovery harness | Passed | Existing cache recovery, retry and invitation-link preservation |
| Python compile/static checks | Passed | Runtime compile; Ruff E9/F63/F7/F82 |
| Offline endpoint inspector | Passed | `npm run inspect:api -- beginRentPayment`, no application initialization or handler/provider call |
| Three-function review bundle | Passed | Generated Python entrypoint imports and exposes only the three expected TK2 functions |
| Complete Node tooling suite | 9 passed, 5 failed | Same inherited iOS preflight failures documented in the migration validation |

The native Functions emulator discovered all 89 names. An independently captured original JavaScript manifest checks resource settings and secret parameter **names**, and original source-derived action mappings check 78 service-dispatched routes. No secret values are in these fixtures.

Review confirmed 41 relocated backend modules have identical non-import ASTs. The other relocated helpers intentionally move PDF loading and provider HTTP transport out of the shared semantic layer. The previous combined API file and Firebase adapter are replaced by focused modules. Those changes were reviewed alongside the tests rather than inferred from filenames.

All three policy files are unchanged from the migration parent (Git records 100% renames). Existing Dart/Python dependency pins are unchanged, and the JavaScript reference lockfile is a 100% move. No native Apple configuration changed. A harmless missing-braces lint in the broker desk gate was corrected while clearing Flutter analysis.

## Remaining acceptance

The existing iOS checker stops at three original bundle-ID configurations versus an expected six (`scripts/check-ios-configuration.cjs:25`), masking four later negative checks. This cleanup does not change that checker or native Apple settings. An actual Mac/Xcode build and native Firebase configuration reconciliation are still required. See [prior validation](python-backend-validation.md) and [Apple setup](ios-macos-setup.md).

The tests use synthetic local fixtures and explicitly isolated `demo-trustkeyper-rules` emulators. They do not certify live SMS/email delivery, Test or real provider account configuration, cloud IAM/buckets, Linux container builds, mobile store release, financial compliance, performance or production reliability. Do not add overlapping reference/ported case counts and describe them as distinct product features.

No push, PR, deployment, customer-data migration, production write, provider-setting change, billable action or real-money operation was performed. Live staging acceptance and deployment remain outstanding under [the migration procedure](python-backend-migration.md). See [the project guide](project-structure.md) for ownership and manual debugging.
