# Python staging release

Later provider setup: on 21 December 2026 the missing dedicated staging Test
rent webhook subscription was registered and its deployed signature handling
verified (unsigned HTTP 400, signed ignored event HTTP 200). This supersedes the
registration blocker in the historical release-47 notes below, but does not
establish real rent-payment delivery/capture or Live payout readiness. See
[the current payment setup](razorpay-live-readiness.md) and
[the newer visit-payment release](visit-payments-release.md).

APK application source: `fbad2f7`. Complete project source is published on `staging`; the APK and checksum are attached to the [staging release](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/tag/staging-python-2.0.0-47-fbad2f7). Verification: `2026-12-18T15:45:05.542Z`. This release targets **trustkeyper-app-staging**. Production was not promoted or deployed.

| Component | Verified result |
|---|---|
| Firebase Functions | All 89 existing names ACTIVE on Python 3.14 in asia-south1: 86 callables, two HTTP handlers and one Firestore trigger |
| HTTP/callable access | 89 live endpoint checks passed: public preview works; malformed or unauthenticated requests are rejected; event trigger retains IAM protection |
| Staging web app | https://trustkeyper-tk2-staging.web.app/ deployed; property preview rewrite reaches Python |
| Website API | https://tk-web-api-882743913919.asia-south1.run.app/health returns 200; Flask/Gunicorn image built on Linux |
| Email OTP | Website and Firebase function requests accepted by Resend using its simulated delivery recipient |
| App phone OTP | Firebase phone sign-in enabled; existing allow-by-default country policy retained |
| Database | Seven required composite indexes READY; three missing indexes added; existing indexes retained |
| Access rules | Live rules backed up and retained; all ten Firestore and seven Storage TK2 policy blocks match the repository |
| Secrets | Required staging provider/signing secrets configured in Secret Manager; values excluded from source and this report |
| Automated Python tests | 372 passed after the deployment fixes |

## Deployment fixes

The live checks caught an SDK mismatch: Python `SecretParam.value` is a property. The migrated email/payment handlers now use it correctly, with eleven additional native-secret API regression cases. Invalid-input checks were repeated against all deployed endpoints.

Cloud Run intercepts some paths ending in `z`. The website exposes `/health` for public health checks, retaining `/healthz` as a framework compatibility alias. The public `/health` response was verified after deployment.

The organisation disallows public `allUsers` IAM bindings. Callable/HTTP services use the existing staging invocation pattern; Firebase Auth, participant checks and webhook signatures still enforce application access. The Firestore event service keeps IAM checks. Eventarc permissions and runtime self-signing for Firebase custom tokens were provisioned in staging. Function artifact retention is seven days.

## Testing scope and remaining work

- App phone verification uses Firebase, independently of the marketing website's SMS provider.
- The website API explicitly uses `SMS_PROVIDER=disabled` because no MSG91 configuration exists. Phone-code requests return `503 sms_unavailable` before creating a challenge; email verification remains enabled. Configure MSG91 and its approved template before enabling website SMS.
- Razorpay credentials are test-mode credentials. No charge, transfer, refund or payout was executed. Automatic test webhook subscription could not be verified: the provider configuration API returned HTTP 429. The deployed webhook rejects unsigned payloads. Complete merchant-side webhook and checkout acceptance before relying on automated payment notifications.
- The newer app's visit-fee flow retains its existing test/simulation behavior. Deploying the legacy rent-payment APIs does not implement the planned visit-fee gateway or broker payouts. Aman's business/compliance sign-off still governs real money.
- A physical-device Android acceptance run remains the tester's next step. Actual Mac/Xcode acceptance and the inherited iOS preflight failures remain separate; this release does not certify an iOS build.
- Existing product gaps remain in [the requirements coverage](product-requirements-coverage.md) and [the product handoff](TK2-HANDOFF-AJAY.md). Deployment does not establish acceptance of planned features.

## Android artifact

[Signed staging APK](https://github.com/desicode-blip/Trustkeyper-Flutter/releases/download/staging-python-2.0.0-47-fbad2f7/TrustKeyper-staging-2.0.0%2B47.apk)

- Application: **TrustKeyper**, package `com.trustkeyper.mobile`, version **2.0.0+47**.
- Source commit: `fbad2f7`; size: **83.1 MiB**.
- SHA-256: `e4e184d548d2198e5e8f6cda4d5d1eec147bde25ae574d31a6655650f27d4272`.
- Existing upload signature verified with `apksigner`; 16 KiB ZIP page alignment verified.
- Staging project and staging web-link markers verified in the compiled ARM64 application.
- Built after all 89 deployed endpoint checks and website health verification passed.

Use a test device or Android profile: the package ID is the existing TrustKeyper app identity. Install the APK, sign in with your own phone including its country code, then test adding a property, sharing the staging owner/tenant link and the existing test-booking/code-confirmation journey. Check [product coverage](product-requirements-coverage.md) for acceptance gaps before testing payments or documents.

The build retains the pinned Flutter 3.38.6 and committed Dart lockfile. It uses the broker entrypoint with staging configuration; provider secrets and private signing material remain outside the APK/source. No application was installed or removed from the user's phone by this task.

## Reproduction

Use the pinned Flutter/Dart versions and committed dependency lockfile. For the Firebase CLI codebase selector use `functions:authentication:<functionName>`. The broker entrypoint is `apps/flutter_app/lib/main_tk2.dart` with `TK2_NATIVE=true` and the ignored staging client configuration. See [mobile build setup](TRUSTKEEPER2-MOBILE.md) and [project/debugging ownership](project-structure.md).

Provider credentials stay in Secret Manager. From `website/api`, run `PROJECT=trustkeyper-app-staging SMS_PROVIDER=disabled ./deploy.sh` with an authenticated Google Cloud CLI. Use `/health` for the deployment check.
