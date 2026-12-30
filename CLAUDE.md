# TrustKeyper mobile work

## When Aman asks to pull staging and build on his iPhone

Treat that request as a local build, install and launch on his physical iPhone.
Complete the steps yourself where possible. No separate prompt or attachment is required.

1. Read AGENTS.md. Verify the origin is desicode-blip/Trustkeyper-Flutter.
   Check `git status -sb`, fetch `git fetch --no-tags origin staging main` and
   compare `origin/main...origin/staging` and `HEAD...origin/staging`. Use the
   latest fetched staging commit. For a clean local staging branch use
   `git pull --ff-only origin staging` and switch to a fresh feature branch
   at that commit for later edits. If local edits or other commits would be
   displaced, use a separate worktree on a new branch from origin/staging.
   Preserve Aman's work. Do not reset, discard or merge unrelated changes.
2. From the updated root reread CLAUDE.md and docs/ios-macos-setup.md.
   Check the pinned Flutter SDK and Mac dependencies. Run
   `bash scripts/run-live-ios.sh --iphone`. It prepares packages and Pods,
   finds one physical iPhone, builds the current production Runner in release
   mode and launches it. Use the same command with the exact iPhone ID if
   multiple phones are available and Aman identifies his device.
3. If pairing or signing is incomplete, explain the specific step Aman must
   perform on his iPhone or in Xcode. Use `apps/flutter_app/ios/Runner.xcworkspace`,
   the existing TrustKeyper team, automatic signing and `com.trustkeyper.mobile`.
   Retry after that step. Never uninstall an existing app, erase data, invent a
   team ID, substitute the simulator or use the tk2 Test scheme for this request.
4. Report the built Git revision and working folder, installation and launch
   result, and any checks still needed. Leave this checkout ready for edits.
   Stop there. No UI changes, pushes, payment tests, Firebase deployment,
   TestFlight uploads or App Store submission unless separately requested.

## Other workflows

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
