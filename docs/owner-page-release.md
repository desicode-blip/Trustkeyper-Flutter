# Owner page release (trustkeyper.web.app)

The owner page needs one read-only function and the `lib/main.dart` web build. No rules change.

1. Function: `bash scripts/package-owner-homes.sh <empty folder>`, make `functions/venv` there with Python 3.13 and `requirements.txt`, then from that folder `firebase deploy --project trustkeyper --only functions:owner-homes`. The codebase `owner-homes` holds only `readOwnerHomes`. Never answer yes to deleting other functions.
2. Check a call without a login is refused (`UNAUTHENTICATED`).
3. Web: the live site is built from `main` (6ef6c97), not from the app branches. To change only the owner page, apply `release/owner-page-live.patch` to a detached copy of `main` (`git apply`, never commit to `main`), then `flutter build web --release --no-pub --target lib/main.dart`, compare with the live version, then publish to the hosting site `trustkeyper` only. Keep its live headers and rewrites. Note the version before it for undo.
4. The homeowner button opens `https://trustkeyper.web.app/#/login?as=owner`.

Never deploy `firebase.json` from the repo root to `trustkeyper`: it holds every function.

Live since 1 Jan 2027, 7:32 PM IST: hosting version `713b7f6bbc5f633f` (undo `d80d5074c3fefa20`). The patch has one test updated since; the app code is the same. Known: the flag beside +91 can show as an empty box until the page redraws.
