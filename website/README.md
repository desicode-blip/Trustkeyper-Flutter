# TrustKeyper Website (trustkeyper.com)

Everything for the public marketing website lives in this folder. It is separate from the Flutter app (`apps/flutter_app`) and does not change it.

| Folder | What it is |
| --- | --- |
| `site/` | The website: page sources, styles, scripts, images and the build script |
| `api/` | The Python/Flask backend on Google Cloud Run: OTP verification and enquiries |
| `docs/DEVELOPER_GUIDE.md` | **Start here.** What has been built, what the developer still has to do, and every consideration |

## Quick start

```bash
# Website: build the deployable files into site/dist/
cd site && python3 build.py

# Preview locally
python3 -m http.server 8080 --directory dist

# From the repository root, install the pinned Python environment and run tests:
npm run setup:backend
npm run test:website

# Optional local website API, after setting a local TK_SECRET of 32+ characters:
cd website/api
../../functions/venv/bin/python -m flask --app wsgi run --port 8081
```

Pages: Home (homeowners) `/`, Property Agents `/for-property-agents` (English, Hindi, Telugu), Builders `/for-builders`, Contact `/contact-us`, About, FAQs, Privacy, Terms, Delete account.

Read `docs/DEVELOPER_GUIDE.md` before deploying anything.

Local `console` providers capture synthetic messages in memory and do not print
verification codes. Cloud Run requires Firestore and the actual MSG91/Resend
providers. See [the Python migration guide](../docs/python-backend-migration.md).
