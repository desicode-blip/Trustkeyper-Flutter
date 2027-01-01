# Owner page release (trustkeyper.web.app)

The owner page needs one read-only function and the `lib/main.dart` web build. No rules change.

1. Function: `bash scripts/package-owner-homes.sh <empty folder>`, make `functions/venv` there with Python 3.13 and `requirements.txt`, then from that folder `firebase deploy --project trustkeyper --only functions:owner-homes`. The codebase `owner-homes` holds only `readOwnerHomes`. Never answer yes to deleting other functions.
2. Check a call without a login is refused (`UNAUTHENTICATED`).
3. Web: `flutter build web --release --no-pub --target lib/main.dart`, compare with the live version, then publish to the hosting site `trustkeyper` only. Keep its live headers and rewrites. Note the version before it for undo.
4. The homeowner button opens `https://trustkeyper.web.app/#/login?as=owner`.

Never deploy `firebase.json` from the repo root to `trustkeyper`: it holds every function.
