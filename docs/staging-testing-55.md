# TrustKeyper staging build 55

## Release candidate

Build 55 uses the same Android package, display name and USB test signer as
build 54. It is an ARM64 release candidate for the OnePlus. Keep build 54
installed until the staging rules and backend changes are in place. The
development-signed APK is for local testing only. Do not upload it to Play.

### Staging deployment order

1. Compare the active staging Firestore rules with the repository. At preparation
   time the two differed outside the broker section. Preserve the active rules
   and add only the three private subcollection rules inside
   `match /tk2Brokers/{uid}`. Test this exact combined file in the emulator.
   Stop and recheck if the remote rules changed after that comparison.
2. After staging deployment approval, deploy the validated rules to
   `trustkeyper-app-staging`. Keep production and unrelated rules unchanged.
   The new app reads and writes private records, so allow for Firestore costs.
3. Deploy the Python preview and affected Test finance functions, verify the
   applicable existing callable and webhook permissions, and serve the matching
   web build on the staging hosting target. Check a missing and an active
   listing. Both should load the normal Flutter shell. Only an active listing
   with a public photo should advertise the photo.
4. Confirm the new rules, endpoints and hosted files before updating a device.

### Backup and recovery

- Use two staging logins you control. After upgrading, wait for **Profile →
  Tenant, property and task backup → Synced to your account**. Before signing
  out, resolve any waiting or retry message. Use a second device to test a fresh
  login. Do not uninstall the original app to test restore.
- Check an existing tenant, a managed home and a Plan task. Edit one on each
  phone. Turn connectivity off on one phone, add a task, edit a tenant, and
  restart. Reconnect and confirm the edits reach the other phone.
- Remove a synthetic tenant and check that restarting a device with an older
  copy does not restore it. Switch accounts and check that the other account
  has no access. Use only this build or later for concurrent edits. Older
  builds cannot read the new collections.
- The new collections are `tk2Brokers/{uid}/tenants`, `managed` and `tasks`.
  Each record has its own document. The app imports legacy records with
  create-only transactions. The original profile arrays are preserved.
  Deletions keep a marker without the old record body. Separate edits to
  different records are independent. Concurrent edits to the same record
  use the last accepted write. There is no field-by-field conflict resolver.

### Finance and notifications

Use **Test payments & payouts** on a contract assigned to your account.
Check your own bank status. An approved Test operator can check each broker
or owner destination. These checks do not create accounts or move money.
An unlinked destination, a legacy fixture or multiple active settlement
destinations must not be presented as a verified bank account.
See [Aman's outstanding decisions](aman-build-55.md).

In **Profile → Notifications**, check the device registration status. A phone
with denied permission must offer recovery. Schedule a task five minutes ahead
and return to the home screen. Confirm one notification, tap it, and verify
that Plan opens. See [signed iPhone checks](ios-macos-setup.md).

### Play distribution

The existing app's normal Play signer did not match either staging fingerprint
in the build 55 preflight. Do not remove the production OAuth client. The
normal Play SHA-256 can be considered for staging Play Integrity after approval.
This does not resolve the SHA-1 conflict or guarantee reCAPTCHA fallback.
See [Firebase Android phone sign-in](https://firebase.google.com/docs/auth/android/phone-auth)
and [Google's OAuth client guidance](https://support.google.com/firebase/answer/6401008?hl=en).

Internal App Sharing is a separate problem. The earlier Play Store metadata
lookup failed before download, even for a universal APK. The device catalogue
reported support for the OnePlus. [Device diagnosis](android-phone-auth-staging.md)
records the prior testing. Never clear an installed tester's data automatically.

Suggested private Google Play support message

> Our existing TrustKeyper listing, com.trustkeyper.mobile, shows Internal App
> Sharing builds on an enrolled tester's OnePlus Nord 5 running Android 16.
> Both the AAB and universal APK for version code 53 fail before download.
> Google Play reported INSTALL_ERROR with status_code=1010 and no item metadata.
> Other apps install normally. Please check Internal App Sharing availability
> and tester entitlement for this existing listing. We can provide the private
> upload links through your secure support channel.
