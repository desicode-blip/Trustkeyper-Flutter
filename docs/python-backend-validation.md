# Migration validation — 17 December 2026

Baseline: publication staging `d2f7212`. Runtime: Python 3.14.8. Emulator tooling:
Firebase CLI 15.37.0 and Java 21. All data used was synthetic and local; provider
delivery, live payments, deploys and customer records were outside these checks.

| Check | Result | Meaning |
|---|---|---|
| Python domain characterization | 265 passed | Original backend cases carried into Python |
| Independent native checks | 23 passed | Endpoint manifest, SDK adapters, secrets, exact money, recovery states, timestamp encoding and token classification |
| Independent staging output vectors | 13 passed | Snapshot/hash, calendar rent, rounding ties, visit windows and email normalization matched actual JavaScript evaluation |
| Python website API | 31 passed | Validation, delivery failures, OTP consumption, rate limits, signed token compatibility, lead idempotency, CORS and proxy handling |
| Native Firebase emulator | 7 passed | Real transactions/query, four concurrent updates, private file finalization/retry, visit confirmation, Auth, HTTP and authenticated callable |
| Existing security-rule emulator suite | 61 passed | Policies and reference business-rule scenarios; the original client-rule harness remains JavaScript |
| Frozen JavaScript domain baseline | 265 passed | Confirms reference code remains runnable after moving into its excluded directory |
| Python syntax / focused static checks | Passed | Compile and Ruff E9/F63/F7/F82 |
| Dependency consistency | Passed | `pip check` |
| Flutter Web recovery harness | Passed | Existing invitation-link cache recovery |
| Project and native tooling tests | 9 passed, 5 failed | Five inherited iOS configuration preflight failures; see below |

The Python command totals **332 passing cases**. Do not combine the reference
corpus with the port and present it as distinct product feature coverage.
No performance benchmark, deployment acceptance, customer usage or production
reliability claim is implied by a test count.

## Inherited iOS preflight failures

The publication staging source already causes the iOS configuration checker
to compare three matching bundle-ID configurations against an expected six.
The first error is `3 !== 6` in `scripts/check-ios-configuration.cjs:25`; it
also masks four later negative-case assertions. The affected cases concern
the shared native configuration, missing callback, camera disclosure, callback
ownership and normal deep links. Native application files and this checker
have no migration diff. This is not evidence that an iPhone build was tested.

The migration updates the five project-layout assertions to verify Python
runtime/source and excluded reference fixtures. All five pass. The native
configuration issue needs its own Apple configuration review; this backend
change does not alter bundle IDs or split shared Flutter screens.

## Other release limits

- Docker is installed on the host, but its Linux engine was unavailable.
  The website's Python Dockerfile was reviewed; a Linux image build and Cloud
  Run startup/provider check still need execution before deploying it.
- The pinned dependencies include resolved version constraints. Local install
  and consistency checks passed on Windows. Linux/macOS wheels, native builds
  and production IAM/secret bindings need validation in their release environment.
- No Flutter application source or Firebase database/Storage policy was changed.
  The full Flutter widget/golden suite and native XCTest were not rerun for this
  backend migration. Device acceptance remains required before promotion.
- Local Python 3.14 tests emit two deprecation warnings from the pinned
  pytest-asyncio plugin's event-loop policy import. They do not fail the suites.
- The Storage emulator's missing rewrite endpoint required the strictly local
  demo fallback described in the migration guide. Real GCS rewrite behavior
  still needs the staging private-upload acceptance check.
- The rule harness's stale fixed move-in date was replaced with an explicit
  date 14 days after its injected clock. No policy or backend validation was
  weakened; all 61 cases then passed on the audit date.

Local logs are under `D:\Temp\ajayb\trustkeyper-python-port`. They are operational
evidence, excluded from the repository and not a portable runtime dependency.
No PR, remote branch update, Firebase deployment or website publication was
performed by these checks.
