# Broker access to the Rental Desk: what Ajay does

Change 97 (staging). Message to Ajay is at the bottom.

## What changed
On the web app (trustkeyper.web.app), after login and OTP the person picks a role. If they pick **Broker**:
- **Allowed** -> the browser opens the Rental Desk (https://desk.trustkeyper.com).
- **Not allowed** -> they see "You are not authorised as a broker yet" with the admin number +91 8088516875 (WhatsApp and call).
- Owner and tenant are unchanged. The mobile app is unchanged.

A person is **allowed** when any one of these is true (checked on the server in `functions/account-roles.js`, never in the browser):
1. Their account is an approved broker (`users/{uid}.approvalStatus == "approved"`, the existing approval flow).
2. Their **verified phone** is on the allowlist.
3. Their **verified email** is on the allowlist (an unverified email never counts).

## Allowlist (Aman's authorisations)
Firestore collection `brokerDeskAllowlist`, one document per person. Server-only: the app and website cannot read or write it (default-deny rules); use the Firebase console.
- Document id: the 10-digit phone number (no +91, no spaces), or the email in lower case.
- Field `status` (string): `approved`. Anything else, or deleting the document, removes access.
- Optional fields: `name`, `note`, `approvedBy`, `approvedAt`.
Example: id `9876543210`, `status = approved`, `name = Suresh Reddy`.

## Ajay: your checklist
**Before approving anyone (quality check, manual)**
1. Ask Aman for the list, or take the sign-up request. Confirm the person is a real property agent: call them, check RERA number or a reference in the area.
2. Add the allowlist document (above). Note who asked in `approvedBy`.
3. Do not approve in bulk: the desk has one shared team password and no per-agent access, so every approved agent can see every lead. Never give agents the team password.

**Before go-live (deploy, billable)**
4. Deploy the function: `firebase deploy --only functions:readAccountRoles,functions:selectAccountRole,functions:addAccountRole` on the staging project first.
5. Build and deploy the web app from staging (same way as other web releases).
6. Test on staging with three people: (a) an approved broker, (b) a phone number on the allowlist, (c) a number not on any list. Expect: desk / desk / contact-admin message. Also test an owner and a tenant still reach their homes, and that removing the allowlist document blocks the person again.
7. Check the browser opens the desk in the same tab and Back returns to the app without a loop.

**Known gaps (for Aman and Codex)**
- The desk still asks for its team password. One-click entry needs a desk change (Codex): accept a short signed token from the app. Not built; the desk is a separate project.
- Per-agent lead visibility and area routing do not exist yet.

## Message to send to Ajay
> Hi Ajay, a small change is on staging that sends approved brokers from the web login straight to the Rental Desk (desk.trustkeyper.com). Anyone not authorised sees a "contact admin" message with Aman's number.
>
> Please do the following:
> 1. Deploy the three role functions (readAccountRoles, selectAccountRole, addAccountRole) and the web app from staging to the staging project.
> 2. Create the Firestore collection `brokerDeskAllowlist`. One document per approved person: id = 10-digit phone or lower-case email, field `status = approved`. Aman will send you the names. Please check each person is a genuine agent (call them or check RERA) before adding them.
> 3. Test with an approved broker, an allowlisted phone, and an unlisted phone. Expected: desk, desk, contact-admin message. Check owner and tenant logins are not affected.
> 4. Please don't add agents in bulk yet: the desk has one shared password, so every approved agent sees all leads. Don't share the desk password with agents.
>
> Details: docs/HANDOFF-broker-desk-access-ajay.md. Thanks!
