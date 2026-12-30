# TrustKeyper mobile work

Read AGENTS.md and [Aman's current mobile guide](docs/aman-live-mobile.md) first.
For TestFlight or App Store work follow [the Mac release guide](docs/aman-mac-release.md).
Use the next available iOS build number and keep upload and release under Aman's control.
Inspect the latest `origin/staging` while preserving local edits. The current
broker app uses `apps/flutter_app/lib/main.dart` on Android and iOS **Runner**.
Trace the approval and bank gate into `src/tk2/production_broker.dart` and
the shared workspace before editing a similarly named screen.

For the live app on Mac use `bash scripts/run-live-ios.sh` with one simulator open.
This is production data. Do not perform transactions or change credentials.
Use the separate `tk2` scheme only for isolated staging tests. Keep Razorpay,
bank verification, payouts, refunds and production networking intact.
