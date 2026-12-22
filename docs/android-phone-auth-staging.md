# Android staging phone sign-in diagnosis — 22 December 2026

## Status

**Open: real-device OTP has not been verified.** Ajay reported the same generic
failure on a directly installed APK and on a Google Play internal testing build.
No phone was connected to ADB during diagnosis, so its Firebase exception code
was unavailable. A screenshot of the generic message cannot establish that code.

The following checks were read-only; no SMS, user record, production setting or
signing key was changed during this investigation.

## Verified configuration

- Project: `trustkeyper-app-staging`; billing plan: Blaze.
- Authentication Phone provider: enabled.
- SMS region policy: Deny with an empty deny list (no blocked regions).
- Android package: `com.trustkeyper.mobile`.
- Android Firebase app: `1:882743913919:android:187b9e9baee7d355d4c50a`.
- The ignored build settings matched a fresh staging `google-services.json` for
  project, Android app ID and Android API key. No key values are recorded here.
- The standard read-only Identity Toolkit `getRecaptchaParams` request returned
  HTTP 200 using the build's Android API key, both with the upload certificate's
  Android headers and with the staging Firebase Auth domain as referrer. This
  checks parameter retrieval only; it does **not** verify app attestation,
  reCAPTCHA completion, SMS delivery or sign-in.

Evidence: Firebase Console → staging → Authentication → Sign-in method/Settings;
Project settings → Android `com.trustkeyper.mobile`; Google Play Console →
TrustKeyper (`com.trustkeyper.mobile`) → Protected with Play → Play app signing.
The SDK comparison used local ignored files only.

## Confirmed gap: Google Play signing fingerprints are missing

Staging currently has the local upload and debug certificate SHA-1/SHA-256
fingerprints. It does **not** have any of the three Play app-signing certificates
reported by the existing TrustKeyper Play Console app. Signing an AAB with the
upload key does not make that key the signer of the APK Google Play installs.

Ajay explicitly chose to **keep updating the existing Play app**. Preserve the
package and Play listing. A separate staging package was considered but was not
selected. This choice does not authorize deleting production OAuth clients.

The six public fingerprints copied using Play Console's **Copy all certificate
fingerprints** controls are below. These are public certificate identifiers,
not private signing material. The intended staging target is the Android app
above, not the older `com.trustkeyper.tk2` Android app. Resolve the ownership
conflict described below before treating registration as a complete fix.

| Type | Missing Play app-signing fingerprint |
| --- | --- |
| SHA-256 | `CF:72:B1:D8:7B:1C:5B:22:40:BA:3D:6C:B9:E7:83:E3:C4:5C:2F:15:EF:B5:24:CF:3A:B2:ED:69:06:48:AB:75` |
| SHA-256 | `41:9B:08:EE:D0:ED:9A:87:7A:8C:BC:D8:56:27:2C:55:52:62:61:B6:77:22:98:21:2C:1E:F0:33:F5:C5:DE:42` |
| SHA-256 | `D8:94:53:56:B7:F9:94:85:4C:68:17:5F:17:66:42:6D:75:D9:83:83:B9:E6:7F:D4:E0:5B:01:81:8E:A4:C1:EE` |
| SHA-1 | `1E:E3:6D:8F:78:10:66:CE:C5:A7:12:36:B2:03:5B:9E:5F:60:E5:38` |
| SHA-1 | `0C:7D:33:C3:2D:4A:97:20:92:01:4C:38:D4:18:E4:25:C0:68:F4:36` |
| SHA-1 | `0C:BD:E0:26:90:95:29:5F:58:63:3F:4D:91:D9:F5:E0:75:18:F3:99` |

Firebase requires SHA-256 for Play Integrity and SHA-1 for reCAPTCHA fallback:
[official Android phone-auth setup](https://firebase.google.com/docs/auth/android/phone-auth#enable-app-verification).
Registration and any authentication-binding migration remain pending review.

## APK investigation remains open

The upload certificate is already present on the correct staging Android app:

- SHA-1: `94:E2:48:81:D0:EC:4D:EF:34:52:1A:C0:62:82:1C:91:42:89:69:C7`.
- SHA-256: `53:DD:E3:06:AC:4A:FC:FA:F3:6A:CB:47:A9:51:F3:00:22:9B:78:A1:5D:AE:BD:C4:B1:62:7B:6E:2D:47:B2:04`.

Firebase warns that another project contains an OAuth 2.0 client with the same
package/SHA-1 combination. A read-only check of the existing production project
`trustkeyper`, Android app `1:539073703501:android:df506ba532ff9694c5b604`, confirmed
that it already holds both the upload certificate pair above and the previous
Play certificate pair:

- SHA-1: `0C:BD:E0:26:90:95:29:5F:58:63:3F:4D:91:D9:F5:E0:75:18:F3:99`.
- SHA-256: `D8:94:53:56:B7:F9:94:85:4C:68:17:5F:17:66:42:6D:75:D9:83:83:B9:E6:7F:D4:E0:5B:01:81:8E:A4:C1:EE`.

[Google's explanation of this conflict](https://support.google.com/firebase/answer/6401008?hl=en)
states that the package/SHA-1 OAuth client combination must be unique across
projects and that Phone authentication is affected. This establishes a relevant
configuration conflict, but the installed APK's precise exception still needs
verification. Registering the same SHA-1 again does not resolve OAuth ownership.
Safelisting an external client for Google sign-in is not the documented solution
for Phone sign-in.

Do not delete the production client, remove certificates, rotate keys, redirect
the app to production data or disable app verification to suppress the warning.
First inspect the exact OAuth client configuration and usage. Any concrete
production authentication change needs Ajay's explicit approval because it can
affect sign-in for already installed versions of TrustKeyper.

Google Cloud's staging credentials page requested manual Google account
verification. Complete that step privately to inspect actual API restrictions
and the existing OAuth configuration. No passwords or OTPs should be put in
chat or Git. The local Firebase CLI credential also needs reauthentication if
CLI/API administration is required.

## Prepared application change

`apps/flutter_app/lib/src/tk2/tk2_auth_error.dart` maps known Firebase failures to
actionable feedback and fixed support references. Provider messages, details,
phone numbers and tokens are never displayed. The shared
`apps/flutter_app/lib/src/tk2/tk2_cloud.dart` uses it for both requesting and
verifying login codes; failed automatic sign-in now completes the pending
request with an error instead of escaping the callback.

This source change is not included in the already delivered build 52 AAB.
It is diagnostic/error handling, not a substitute for fixing Firebase setup.

Validation: six new error-handling tests and nine existing phone-auth service
tests passed (15 total). Targeted Dart analysis found no issues. Existing tests
do not establish actual SMS delivery on Android.

## Finish and accept

1. Complete private Google verification; inspect the exact conflicting OAuth
   clients and staging Auth domain/API restrictions. Keep the existing package
   `com.trustkeyper.mobile` and the existing Play listing, as Ajay selected.
2. Prepare a concrete authentication-binding plan, impact and recovery steps.
   Obtain explicit approval before any production authentication/credential
   change. Register missing staging Play certificates only as part of the
   approved setup; reload and verify persistence and any conflict warnings.
3. After configuration propagation, test one real authorized number on the
   existing Play internal testing install and one on the upload-signed APK.
   Complete OTP and confirm the intended account signs in. Avoid repeated SMS
   retries if Firebase reports quota or throttling.
4. If an error remains, record the Firebase error **code only**, install source
   and build number from a connected authorized device or the updated app.
   Never share raw logcat, OTP, verification IDs, tokens or customer numbers.
5. Rebuild with a fresh version code if distributing the source change. Run the
   signed release checks and place the verified artifact in Downloads. Do not
   call the issue resolved until both installation paths pass on real devices.

Never use `setAppVerificationDisabledForTesting` or force production phones
through fictional test-number behavior as a workaround.
