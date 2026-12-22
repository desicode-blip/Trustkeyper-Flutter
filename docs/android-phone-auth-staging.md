# Android staging phone sign-in diagnosis — 22 December 2026

## Status

**Current: USB staging test build installed; real-device OTP and login verified.**
Play's sharing-link delivery remains unresolved. The installed version is 2.0.0 (53),
package `com.trustkeyper.mobile`, using the existing development certificate
already registered in staging. Its on-device APK checksum matches the verified
test artifact. Ajay confirmed that the OTP arrived and login completed; the
running app's Firebase Auth log also emitted an authenticated-user notification.
No user identifier, phone number or token is included here. See the
connected-device sections below.

Ajay initially reported the same
generic failure on a directly installed APK and a Google Play testing build.
A later build 53 screenshot identifies **`app-not-authorized`**. No phone was
connected to ADB during that initial investigation, so that screenshot's
installation and signing certificate remain unverified. Do not infer a signing
certificate from the screenshot alone.

The initial investigation was read-only. Ajay subsequently explicitly approved
the Internal App Sharing route and staging certificate registration. Both public
test certificate fingerprints were added to the correct staging Android app and
verified after reloading Firebase Console. During that registration step, no SMS,
user record, production setting or signing key was changed. The later authorized
phone test sent an OTP and completed staging sign-in as recorded below.

**Upload complete:** after Ajay completed the first-use declaration, build 52 was
uploaded through Sumit's existing Play account. Google Play confirmed
**TrustKeyper**, package `com.trustkeyper.mobile`, display version
**TrustKeyper 2.0.0 (52) - Staging**, uploaded **22 December 2026 at 17:06**.
The generated link expires **20 February 2027 at 17:06** as displayed in Play.
Its Android download landing page was opened and verified to show TrustKeyper
and an internal test invitation. The link and install steps are saved locally in
`TrustKeyper-Staging-Testing-Link.txt` in Ajay's Downloads, and were given in chat.
The private tester link is intentionally omitted from Git documentation.

### Build 53 OTP retest

Ajay reported using Internal App Sharing for the later error. Dashboard checks
showed build 53 active on the normal **Internal testing** track, while Internal
App Sharing initially listed only build 52. These are separate distribution
routes with different signing certificates. The actual installed signer remains
unverified without the device; the user's report is retained rather than
replaced by an assumption about its install source.

**Build 53 is now also published through Internal App Sharing.** The completed
record shows **TrustKeyper 2.0.0 (53) - Staging OTP**, package
`com.trustkeyper.mobile`, uploaded **22 December 2026 at 17:46**, expiring
**20 February 2027 at 17:46**. The new link was copied from that exact build's
row and its Android landing page was verified to show TrustKeyper. Use this
specific link for the next retest; it is saved locally as
`TrustKeyper-Staging-53-Testing-Link.txt` in Downloads, outside Git.

- Source commit: `21f6733998027c891c5c89ec5eb0625431233342` (current staging plus
  the tested safe authentication-error handling).
- Bundle SHA-256: `30581294f893d393331fa1832ceb3ef7ff5fc35b7eddce836578c44576e5f156`.
- Bundle size: 65,675,904 bytes; package/name unchanged; release version code 53.
- Upload signature, bundletool, manifest/version, ZIP integrity and 64-bit 16 KB
  native alignment checks passed. All 554 exported source files matched the
  reviewed export before the build.
- The approved sharing SHA-1/SHA-256 persisted on the exact staging Android app
  at the latest Firebase check. No additional production credentials were moved.

If replacing a normally signed installation, explain that a fresh install may
require the user to uninstall the old test app, clearing local app data. Never
uninstall automatically. Test actual OTP after installing from the build 53
sharing link. If `app-not-authorized` persists, obtain the installed version and
public signing fingerprints from an authorized connected device before changing
more Firebase settings. Do not disable Play Integrity or reCAPTCHA.

## Build 53 installation failure investigation

Ajay subsequently reported that Play could not download the build 53 Internal
App Sharing release. He confirmed that TrustKeyper had already been uninstalled,
other Play apps install normally, and his OnePlus Nord 5 has the latest Android
and ample free storage. The exact Android version and the device installer error
have not been captured. This is an installation failure before authentication;
it does not establish that the previous phone-auth failure is resolved.

A read-only check of the selected Internal App Sharing downloader lists confirmed
that Ajay's stated Play account was already included in the enabled Internal
Testers list. No tester access, list membership or sharing restriction was
changed. Private list members' addresses are intentionally omitted here.

A diagnostic universal APK was derived from the verified build 53 AAB using
Google bundletool 1.18.3 and signed using the existing private upload key through
Android SDK apksigner. The package, app name and version remain unchanged.

- APK SHA-256: `ebbf6bd57ae825fba8ca70c244b18db631eae8195913d7a4b119bed867dfefac`.
- Size: 87,683,139 bytes; minimum SDK 24; target SDK 36; release debugging disabled.
- Upload signature, ZIP integrity and 16 KB APK alignment checks passed.
- All 15 native libraries are byte-for-byte identical to the verified AAB.
- This is a packaging diagnostic; a split-delivery defect has not been proven.

Distribute this diagnostic APK through Internal App Sharing so Play re-signs it
with the approved sharing certificate. Direct sideloading of the upload-signed
APK retains the unresolved cross-project upload-certificate OAuth conflict and
must not be described as an OTP fix. Google documents support for APK uploads,
reused version codes and automatic test-key re-signing in its
[Internal App Sharing guide](https://support.google.com/googleplay/android-developer/answer/9844679?hl=en).

The diagnostic APK was published as **TrustKeyper 2.0.0 (53) - Universal APK
OTP** through the existing TrustKeyper Internal App Sharing page. Play confirms
upload **22 December 2026 at 23:26** and expiry **20 February 2027 at 23:26**.
The link was copied from that exact row and its Android download landing page
was verified to show TrustKeyper and the internal-test invitation. The private
link and test instructions are saved in Ajay's Downloads as
`TrustKeyper-Staging-53-Universal-Testing-Link.txt`, outside Git.

Real-device installation and OTP remain unverified. If installation still fails,
capture the actual Package Installer error on an authorized connected device
before changing more signing or Firebase settings.

### Universal APK retest also failed

Ajay reported the same download failure for the universal APK; the 23:29 phone
screenshot identifies that exact diagnostic release. Both the AAB and universal
APK distribution attempts have therefore failed on his device. Another artifact
re-upload is not an evidence-based fix at this point.

Read-only Play Console checks confirmed that normal Internal testing release 53
is active and available to internal testers. Its artifact details explicitly
report 16 KB page-size support, API level 24+, target SDK 36 and the three native
platforms already verified locally. These checks do not establish compatibility
with the actual phone or explain the failure. The per-model Device catalogue
requires accepting additional terms, which were not accepted during diagnosis.

No Android device was attached at the subsequent ADB checks. Ajay was asked to
connect the OnePlus using a USB data cable, authorize debugging on this laptop
and retry Install so the actual installation error can be read. Inspect the
target package's state across Android profiles and its recent install error
before choosing a repair. Preserve all app data and security settings; do not
automatically uninstall packages, clear Play services data, reset the phone or
disable verification. No additional signing key, release or production change
was made for this failed retest.

### Connected-device findings and tester enrolment repair

After Ajay connected and authorized the phone, read-only ADB checks identified
a OnePlus CPH2707 running Android 16 / API 36, with only `arm64-v8a` in its CPU
ABI list, 4,096-byte memory pages and approximately 100 GB free on `/data`.
Only Android user/profile 0 was reported. Package Manager found neither an
installed nor a retained `com.trustkeyper.mobile` package. An old package or
cross-profile installation conflict was therefore not present at that check.

A fresh user-triggered sharing install produced Play Store / Finsky status
**`INSTALL_ERROR`, `status_code=1010`** while fetching app metadata. The relevant
message was **"Failed to load an Item com.trustkeyper.mobile, no data available."**
The request failed before APK download; this was not evidence of Android
rejecting the APK's signature, native libraries or manifest. Private account
identifiers and raw device logs are intentionally not retained in Git.

The normal internal-testing invitation, opened under Ajay's stated tester
account, still showed **"Accept invite"**, despite his email already being in an
enabled tester list. Google documents that Internal App Sharing downloaders must
also have access to the underlying store listing; a test-only listing can be
unavailable until the tester joins its track. After Ajay explicitly approved the
invitation's email/usage-data disclosure, it was accepted. Google confirmed
**"You're a tester for TrustKeyper (com.trustkeyper.mobile)"**. Opening the listing
under that account then showed TrustKeyper, an Install control and **"This app is
available for your device"**.

This repaired a confirmed missing enrolment step. However, Ajay's subsequent
sharing-link retry still returned Finsky status 1010 during metadata/delivery
processing, before downloading the APK. Enrolment alone did not resolve the
sharing-link failure. No Play cache/data, device security protection or
production authentication client was changed.

### Successful USB installation using the existing staging development certificate

Google Play's build 53 download page explicitly listed **OnePlus Nord 5 / Android
16** as supported. Its device-specific APK set was downloaded through Play
Console using the offered **Latest certificate** option. The selected base,
ARM64, display-density, English and Hindi APKs had matching valid signatures.
The APK set uses SHA-1
`0C:BD:E0:26:90:95:29:5F:58:63:3F:4D:91:D9:F5:E0:75:18:F3:99`, confirming
the previously documented production OAuth binding applies to this download.
All five ARM64 native libraries, including the compiled Dart application, matched
the verified staging AAB. The normal-track APKs were not installed as an OTP fix.

A separate **USB development test artifact** was prepared from the already
verified universal APK using the existing local Android development keystore;
no key was generated. Both of its public fingerprints were already registered
on staging Android app `1:882743913919:android:187b9e9baee7d355d4c50a`, with no
conflict warning on that SHA-1:

- SHA-1: `37:F8:68:67:42:73:E9:8C:04:C5:0B:2C:DA:D8:CA:2F:2A:8E:B2:48`.
- SHA-256: `ED:62:45:5C:19:10:33:0D:CD:43:4C:87:C5:17:97:7A:EB:CD:9E:75:EE:9A:F2:E3:B8:A9:2D:8E:CB:B0:F2:5C`.

The same release-compiled application contents were preserved byte-for-byte,
excluding signature metadata. Package, label, version, API levels and Firebase
staging configuration are unchanged; the application remains non-debuggable.
Android API 36 signature verification, archive integrity and 16 KB ZIP alignment
checks passed. This file is for USB/development testing and is **not** a signed
Google Play upload or a new Play release.

- File: `TrustKeyper-staging-localtest-2.0.0+53.apk` (also saved in Downloads).
- SHA-256: `0d3e399f2b71f6ac51a128654c0cba7e1509211555789a6d74a4787a273d319f`.
- Size: 87,683,139 bytes.
- Android and OnePlus verification completed, and Ajay manually approved the
  phone's installation prompt. The ordinary ADB installation returned **Success**.
- Package Manager confirmed version 2.0.0 (53), minimum SDK 24, target SDK 36 and
  `installed=true` for user 0. Its on-device APK SHA-256 exactly matched the
  validated artifact, confirming the actual installed binary and public signer.

Ajay opened the installed app and confirmed **"OTP received and login
completed."** A subsequent read-only check found the TrustKeyper process running
and a Firebase Auth authenticated-user notification from that process. Only the
boolean result was retained; no user identifier, phone number, OTP or token was
printed or recorded in this report. Installation and real-device OTP/login are
verified for this USB staging test build. The Play sharing-link error 1010 and
normal-track production OAuth binding remain separate unresolved release issues.

## Verified configuration

- Project: `trustkeyper-app-staging`; billing plan: Blaze.
- Authentication Phone provider: enabled.
- SMS region policy: Deny with an empty deny list (no blocked regions).
- Android package: `com.trustkeyper.mobile`.
- Android Firebase app: `1:882743913919:android:187b9e9baee7d355d4c50a`.
- The ignored build settings matched a fresh staging `google-services.json` for
  project, Android app ID and Android API key. No key values are recorded here.
- Staging's Android key has no application restriction and retains its 25 API
  restrictions, including Identity Toolkit and Token Service. The credentials
  page currently lists no staging OAuth clients. No key restrictions were changed.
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
Normal Play signing registration and any production authentication-binding
migration remain outside the approved staging-only test operation.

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
Both exact production Android OAuth client detail pages were inspected. Their
package and SHA-1 fields matched the upload and previous Play certificates above;
both showed **Active**, last used **22 December 2026**. This is credential usage
metadata, not a count of successful sign-ins or proof of active customers.
Any concrete production authentication change needs Ajay's explicit approval
because it can affect sign-in for already installed versions of TrustKeyper.

Google Cloud initially requested manual Google account verification; the console
became accessible during investigation and the checks above were then completed.
No password or OTP was entered by the agent. The local Firebase CLI credential
still needs reauthentication if CLI/API administration is required.

## Same Play app without moving production OAuth clients

The existing TrustKeyper Play Console app already exposes an **Internal app
sharing** certificate, distinct from both its normal Play signing certificate
and the upload key:

- SHA-1: `66:DE:AB:7D:AC:02:5E:19:B9:25:12:DA:9E:33:B1:6B:3C:0F:F8:94`.
- SHA-256: `C0:6F:C3:60:E6:D2:BC:EA:C5:81:2C:84:51:9E:A0:C2:76:1F:6E:9D:73:5F:E0:6A:B9:7B:4D:72:C3:8D:B1:1B`.

These values were read from the live existing app's Test and release → Internal
app sharing → Internal test certificate card. Its current download permission
is restricted to selected tester email lists. Do not broaden that access.

Approved staging-only option: distribute the existing package through the same
Play app's Internal App Sharing. No new package, Play listing, production OAuth
deletion or customer-data migration is required for that option.

Completed after approval on 22 December 2026:

- Added the exact SHA-1 and SHA-256 test fingerprints above to staging Android
  app `1:882743913919:android:187b9e9baee7d355d4c50a`.
- Reloaded the Firebase settings and verified both saved entries; neither new
  entry has a conflict warning. The pre-existing upload-key warning remains.
- Downloaded fresh staging SDK metadata and checked project, app ID, package and
  Android API key against the AAB's ignored build configuration. They match.
  The downloaded SDK metadata still contains no OAuth clients; this alone is
  not a successful app-attestation test.
- Read-only reCAPTCHA parameter retrieval with the Internal App Sharing
  package/certificate headers returned HTTP 200. No SMS or sign-in was attempted.
- Verified that the staging Firebase Auth domain and the staging website are
  already in Authentication's authorized-domain list. No domains were changed.
- Rechecked the existing build 52 AAB's SHA-256 before upload:
  `6cb6833cc5d1814b95a5a2c4e9915d5a2389be6a1a49c1ddaa737808b932282f`.

The artifact is `TrustKeyper-staging-2.0.0+52.aab`, source `b269e7b`, already
available in Ajay's Downloads. Its pre-existing signature/bundle validation
passed. Google Play accepted the uploaded AAB and generated a working Android
installation landing page. On-device installation, SMS delivery and OTP sign-in
still require verification; the desktop landing page does not establish these.

This uses a different installation link from the **Internal testing track**.
It does not fix an old upload-signed APK or the normal track's production-signed
build. Those exact signing identities still have the cross-project conflict.
The different certificate also means it cannot update an already installed
version signed by another key. Users may need to uninstall the other version
themselves, losing its local app data; explain this before asking them to do so.
Do not uninstall any user's app automatically.

[Google's Internal App Sharing documentation](https://support.google.com/googleplay/android-developer/answer/9303479?hl=en-GB)
describes the distinct test-signing certificate and API-provider registration.
Verify the approved test route with an actual OTP before declaring it ready.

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

1. Completed: Ajay approved Internal App Sharing for the existing package and
   listing; its SHA-1/SHA-256 entries persisted in staging without new conflicts.
   Google Play accepted build 52 and generated the test link. The existing
   restricted tester access was preserved.
2. On the authorized tester's Android device, enable Internal App Sharing in
   Google Play Store settings. If hidden, go to About and tap Play Store version
   seven times, then enable the Internal app sharing switch. Open the new link
   with the authorized tester account. If Android rejects replacing a differently
   signed app, the user must decide whether to uninstall the old test app first;
   warn that doing so clears its local data. Never uninstall it automatically.
3. After configuration propagation, test one real authorized number on the
   approved installation route. Complete OTP and confirm the intended account
   signs in. Report the old APK/normal-track conflict separately if Internal
   App Sharing is selected; do not claim those builds were repaired. If a
   production-binding migration is approved, test the normal Internal testing
   install and upload-signed APK as well as the older production login impact.
   Avoid repeated SMS retries if Firebase reports quota or throttling.
4. If an error remains, record the Firebase error **code only**, install source
   and build number from a connected authorized device or the updated app.
   Never share raw logcat, OTP, verification IDs, tokens or customer numbers.
5. Rebuild with a fresh version code if distributing the source change. Run the
   signed release checks and place the verified artifact in Downloads. Do not
   call the issue resolved until both installation paths pass on real devices.

Never use `setAppVerificationDisabledForTesting` or force production phones
through fictional test-number behavior as a workaround.
