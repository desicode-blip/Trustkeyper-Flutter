# TrustKeeper 2 (TK2) – handoff for Ajay

Updated: 25 Dec 2026 · Branch: `staging` (never `main`; main = production) · Firebase: `trustkeyper-app-staging` only

**Read this first.** It explains what the app is, how it works inside, what each
person (broker, owner, tenant) sees, what changed in the last two weeks, what is
already running on the staging server, and what the backend still needs.
Older notes go deeper on single topics; they are listed at the end. Where an older
note disagrees with this one, this one is newer.

---

## Rent paid by UPI straight to the owner (30 Dec 2026, not on staging yet)

Branch `claude/direct-rent-preview`, built on your `0a6a19f`. Read `docs/DIRECT-RENT.md`. Your Razorpay code is not changed.
It adds 14 `tkRent…` functions and 7 server-only collections, all switched off. Please don't merge it before Aman says so.

---

## 0. New since your 18 Dec staging version (21 Dec 2026)

Dart and Swift only. **No change to Firestore rules, Storage rules, functions, indexes or
stored data, so there is no backend deploy to do.** Details: `CHANGELOG-staging.md`, Changes 114 and 115.

| What | How it works now | Where |
| --- | --- | --- |
| Photos were blank on the property page, Home card and tenant link | The app opened uploaded photos (https) as files on the phone. On the web, the photo bucket sends no CORS header, so the page now falls back to a plain `<img>` | `tk2_widgets.dart` (`Tk2Photo`) |
| Every link sent books a new visit | Each property link carries when it was made: `/p/<id>/<phone>?s=<base36 ms>`. A link newer than the one last booked with shows "Book a visit" again; the same or an older link, or one without `s`, opens the known visit. `tk2Trips` has one new key inside `answers`: `link` | `tk2_link.dart` (`tk2ShareMark`), `tkweb_session.dart` (`bookAgain`), `tkweb_tenant.dart` |
| Warning before sending a visited home again | "Send again?" with the number of visits and dates. Matches the last 10 digits of the phone; cancelled visits don't count | `tk2_send.dart` (`tk2SureToSendAgain`) |
| Home, Today's work | Collapsed at 0 tasks, open with tasks, one line per visit, arrow to the next days | `tk2_today.dart` |
| New visit rings | Loud bell, vibration and a banner, only while the app is open or when it is next opened | `tk2_alert.dart`, `ios/Runner/AppDelegate.swift` |
| "Upload sale deed" and "Upload old rent agreement" | Locked, "Coming soon". Open them with `_papersOpen`. The main app shares this screen | `broker_property_screen.dart` |

**Running now:** iPhone build 50 on Aman's phone (installed from the Mac, not TestFlight). The tenant
website `trustkeyper-tk2-staging.web.app` was published on 21 Dec from this version. No Android build was made.

### Aman's answers to your payment questions (22 Dec 2026)

Answers to `AMAN_PAYMENT_SETUP_GUIDE.md` section 4, from Aman's own message on 22 Dec, written up by Claude.

1. **App ID (staging UID):** `p5OnkvTUCEcuqXO6WC5royqo0tB2`. This is the broker account named "Aman" that
   owns the Tower 9 listing (`tk2Listings/php8wyeu5js521`, `brokerUid`). Note: on 22 Dec Aman's iPhone was
   signed in to a **different** staging account (name "Shubhangi", another number). If that account also needs
   access, its UID comes from "Copy my app identity for Test access" on the phone.
2. **Test role:** **broker** only for now. Owner comes later.
3. **Money rule:** replaced on 25 Dec, see "Visit-fee rules from Aman (25 Dec 2026)" below. The 22 Dec
   "no profit, no loss" rule and the 5-minute / 98% rule no longer apply.
4. **Live payments:** Aman wants real (Live) payments, not only Test. Still open before that can happen
   (your `razorpay-live-readiness.md`): Razorpay confirming the use case and enabling linked-account
   onboarding, the fee schedule, the original Live key from its private store, a first real broker with
   completed bank/KYC onboarding, written business/compliance sign-off, and your approval of the production
   credential, deployment and first real-money test.
5. **Not answered yet:** deposits, whether the 5% also applies to brokerage and consultancy, the first real
   broker for payouts, and who approves payouts, bank changes, refunds and disputes. Aman says these will be run from the admin web panel. That panel is
   now built, see `docs/ADMIN-PORTAL.md`.

### Visit-fee rules from Aman (25 Dec 2026, simplified)

You asked for something simpler, so Aman gave these three rules on 25 Dec (06:32 UTC). They replace every earlier
visit-fee rule, including the 4-hour limit and the 5% broker charge written here earlier the same day.
Aman then raised the broker's share on a tenant cancel from 10% to 50% (06:34 UTC).
Percentages are of the visit fee. **Razorpay and Route charges (and GST) come out of the platform's part.**

| What happens | Tenant gets back | Broker gets | Platform gets | ₹500 visit |
| --- | --- | --- | --- | --- |
| Visit done | 0 | 95% | 5% | broker ₹475, platform ₹25 |
| Tenant cancels | 10% | 50% | 40% | tenant ₹50, broker ₹250, platform ₹200 |
| Broker cancels | 100% | ₹0, and the next paid visit is free | ₹0 now, then 100% of that next visit | tenant ₹500 back; on the broker's next paid visit, broker ₹0 and platform ₹500 |

- **Penalty visit:** the customer pays as usual, the broker earns nothing and the platform keeps it, which is how
  the platform recovers what it paid. In the broker's app it shows as one free visit.
- *Coordinator's reading, not Aman's words:* there is no time limit, and not coming counts as cancelling, for both
  the tenant and the broker.

**Implementation in source, pending deployment and device verification**

- New paid Test bookings use `gross_visit_v2` in `functions/backend/domain/payments/visit_policy.py`.
  Existing bookings keep their original policy. The fixed visit rule overrides editable visit rates.
- The broker must enter the correct tenant code to complete a visit. A broker cancellation adds one
  free visit. Each completed paid visit uses at most one. Free bookings, wrong codes, cancelled bookings
  and duplicate requests do not use one. Consecutive broker cancellations accumulate.
- A tenant cancellation or tenant no-show uses the same split. The broker can mark a no-show after
  15 minutes. The finance queue waits for a processed refund and reconciles it with the provider.
- A tenant can report a broker no-show after 15 minutes. While under review the code is paused.
  The broker can acknowledge by cancelling. An independent administrator can confirm or dismiss
  the report in the payment receipt. Confirmation applies the broker cancellation rule.
- The Visits screen, Payments, in-app notices and broker push alerts explain the outcome.
  TrustKeyper bears actual provider costs including applicable taxes. No fixed ₹11.80 assumption.
  These changes do not activate live payments or change rent.

**Staging checks after deploying the updated backend, tenant web, admin and broker builds**

Use fresh paid Test bookings and test payment details. Keep one broker and a separate tenant.
Use an independent administrator for the report checks.

1. Book for ₹500. Dismiss both cancellation warnings. The booking must remain open. Enter a wrong
   code once, then the correct one. Expect a single ₹475 broker allocation and ₹25 before expenses.
2. Cancel another ₹500 booking from the tenant link. Expect a ₹50 refund, ₹250 broker allocation
   after refund verification and ₹200 before expenses. Check the receipt and the notification.
3. Cancel from the broker app. Expect a full ₹500 refund and one free visit due in Plan and Payments.
   A zero-fee booking must not clear the balance. Complete another paid ₹500 visit with a valid code.
   Expect ₹0 to the broker, ₹500 before expenses and the following paid visit back to 95%.
4. Repeat two broker cancellations before completing a paid visit. Expect two free visits due.
   A tenant cancellation must not use either one.
5. After a scheduled start plus 15 minutes, report a missing broker. Confirm that code entry is
   paused. Open the payment receipt in admin and dismiss the report. Check that code entry resumes.
   Use a separate booking to confirm a report and verify the full refund and one free visit due.
6. Check the notification bell and push with the broker app in the background. Test a failed
   or delayed refund using a provider fixture and verify that no transfer goes out prematurely.

**To check with Razorpay:** can the visit payment be authorized at booking and captured only after the visit, so
that a broker no-show is refunded at no cost? Razorpay's capture settings give a 3-day default maximum before an
automatic refund. It doesn't say whether uncaptured payments are free, or whether this works with UPI.

**Suggestions from the coordinator, not confirmed by Aman:**
- Release the broker's money when the visit code is entered. For a tenant cancel or no-show, release it
  24 hours after the visit time, so either side can object in the admin portal.
- If a penalty visit is cancelled and refunded, the penalty moves to the next paid visit.

**Rent paid directly to the owner (Aman wants this):** the tenant pays the owner without Razorpay, and the app
only records that it was paid. *Corrected 25 Dec:* the app **cannot** open the tenant's UPI app with the owner's
UPI ID and amount already filled in. NPCI circular OC/76A (12 March 2024) makes UPI apps refuse such links when
the payee is a personal UPI ID. The way that works:
- **Owner gave a UPI ID:** the tenant copies the UPI ID (or scans the owner's QR from another phone), pays in
  GPay or PhonePe, then enters the UPI reference in our app.
- **Owner gave bank details:** the tenant copies the account number and IFSC, pays from the bank app, then enters
  the UTR. UPI usually stops at ₹1 lakh a day, so higher rents need this. Ask owners for both.
- The owner taps "Yes, received". That is the proof, because nothing reports back automatically without a bank
  or payment company. The broker is told when the tenant says it's paid, when the owner confirms, and if the
  owner says it hasn't arrived or doesn't reply within a day.
- The owner gives these details at the rent agreement stage, not at property onboarding.
- Clickable design (not built yet): https://claude.ai/artifact/WAADkNdcahHUUusJSvJv8L. Opening GPay and
  PhonePe from the app needs testing on real phones.

**Still open:** whether the 5% also applies to brokerage and consultancy, how deposits work, who approves
payouts and refunds, and the first live broker.

### Admin portal for brokers (22 Dec 2026)

Your admin login and panel are reused as they are; new broker pages open first at `#admin` on the TK2 web site.
Two of your files changed: `finance/transfers.py` (a paused broker's payout is not claimed or released) and
`visit_payments.py` (`begin` refuses when new bookings are stopped). Read and deploy steps: `docs/ADMIN-PORTAL.md`.

### Mac check of your 22 Dec staging (b95e349), run by Aman's Mac on 22 Dec

- `bash scripts/bootstrap-macos.sh tk2` passed: plist check, pub get with the lockfile, pod install.
- `npm run check:ios`, `npm run test:tooling` and the nine `test_ios_staging_setup.py` tests all passed.
- `flutter analyze lib test` found no issues. Full Flutter suite: +559, 39 failures, all in older main-app
  files (`broker_document_states`, `account_screens`, `design_layout`, `build44_design`). None are in TK2 or payments.
- A signed release iPhone build compiled with `--flavor tk2` (app name now "TrustKeyper", bundle
  `com.trustkeyper.tk2`, build 51). It is installed on Aman's iPhone and opened without a crash.
  Phone OTP, push and the Razorpay test checkout on the device have **not** been checked yet.
- Left uncommitted on the Mac, for you to decide: `pod install` adds the CocoaPods lines to
  `project.pbxproj` and `contents.xcworkspacedata`, and `ios/Podfile.lock` and `ios/Gemfile.lock` are
  untracked. The Mac also needs `DEVELOPMENT_TEAM` for signing, which is kept locally.

**Please keep in mind**
- `tk2Preview` leaves the query out of `og:url`. The link itself still works; keep `?s=` if you change link handling.
- A bell while the app is closed is not built. It needs push on the `com.trustkeyper.tk2` app ID, an APNs key in
  Firebase, saved phone tokens and a function on new `tk2Visits`. Aman has not asked for it yet.
- Tests: all 114 in `test/tk2` pass. The full suite still has about 40 failures in older main-app tests
  (account, broker documents, design layout); your 18 Dec version had them too.

---

## 1. What TK2 is, in one minute

TK2 is the **broker (property agent) app**. Aman's decision (6 Dec 2026): this is
*the* TrustKeyper app going forward, an AI-first tool for brokers with full
property management. Lead scraping stays in the separate Rental Desk.

The first live launch is small on purpose (MVP):

1. The broker keeps his **properties** and his **tenants** in the app.
2. He **sends a tenant property details** on WhatsApp (short link).
3. The tenant opens the link, sees the house and **books a visit for a small fee**.

Pilot users: Madhav (broker), Aman (admin), real customers.

There are three faces, all in one Flutter project (`apps/flutter_app`):

| Who | What they use | Entry point | Code |
| --- | --- | --- | --- |
| Broker | iPhone / Android app "TrustKeeper 2" | `lib/main_tk2.dart` | `lib/src/tk2/` (~22k lines, 38 files) |
| Owner | Web app, opened from a link the broker sends | `lib/main_tk2_web.dart` | `lib/src/tkweb/` |
| Tenant | Same web app, opened from a property link or a "fill your details" link | same | same |

The TK2 code reuses the main TrustKeyper app's screens where it can (login, OTP,
Onboard property steps, account/profile panel, design system in `lib/src/core`).
The main TrustKeyper app (`lib/main.dart`, `lib/src/features/`) is the older
production product (agreements, rent, repairs, move-out) and is **not** part of
this handoff, except the shared screens TK2 borrows.

---

## 2. How the app works inside

### Two builds from the same code

| | Demo build | Server build (what TestFlight runs since 9 Dec) |
| --- | --- | --- |
| How | plain `flutter run -t lib/main_tk2.dart` | add `--dart-define-from-file=tk2_cloud.json` (copy `tk2_cloud.example.json`, git-ignored) |
| Data | only on the phone (SharedPreferences key `tk2_store_v1`) | phone first, then mirrored to Firestore |
| Login | OTP is always `123456` | real Firebase phone OTP (email OTP via existing `requestEmailOtp`/`verifyEmailOtp`) |
| Links | carry the data inside the link (`#p-…`, `#owner-…`, `#tenant-…`, `#photos-…`) | short id links (`/p/<id>`, `#i-…`, `#t-…`, `#u-…`) |

### The three layers

```
Screens (tk2_*.dart, tkweb_*.dart)
   │  only talk to ↓
Tk2Store (lib/src/tk2/tk2_store.dart)       TkwSession (lib/src/tkweb/tkweb_session.dart)
   │  saves on the phone first, then calls sync?.…   (web login + tenant/owner answers)
Tk2Sync (lib/src/tk2/tk2_sync.dart)  ── Firestore reads/writes + live listeners
Tk2Cloud (lib/src/tk2/tk2_cloud.dart) ── Firebase start, OTP, uploads, callable functions
```

With the server off, `Tk2Store.sync` is `null` and nothing goes online. This is
why every screen works offline and why the demo build still works.

### Main files (broker app, `lib/src/tk2/`)

| File | What it is |
| --- | --- |
| `tk2_app.dart` | App shell, routes, bottom bar, Home, Properties tab, root tap-away keyboard |
| `tk2_store.dart` | All broker data + rules (listings, visits, tenants, contacts, managed houses, plan tasks, reminders, payout) |
| `tk2_sync.dart`, `tk2_cloud.dart` | Server mirror and Firebase plumbing (see above) |
| `tk2_listing.dart` | Property page, add/edit listing steps, share |
| `tk2_link.dart` | Builds every link; `tk2PublicPayload` = the only fields a tenant may see |
| `tk2_send.dart`, `tk2_invite.dart` | One share sheet for everything; WhatsApp / WhatsApp Business / SMS / Email / Gmail / Copy |
| `tk2_owner_setup.dart` | "Waiting for <owner>" screen after sending the owner link |
| `tk2_tenant.dart`, `tk2_tenants.dart` | Tenant model, matching to own homes, Tenants tab, 3-step Add tenant, tenant page |
| `tk2_assistant.dart` | Call assistant: listens (iOS native, `AppDelegate.swift` `TK2ListenPlugin`) and fills the tenant form; `tk2ExtractTenant` is the rule-based stand-in for the future server AI |
| `tk2_places.dart` | Hyderabad areas/societies for suggestions |
| `tk2_today.dart` | "Today's work" task list on Home (`tk2TodayTasks`) |
| `tk2_plan.dart`, `tk2_plan_screens.dart` | Plan tab = calendar of everything to do |
| `tk2_manage.dart`, `tk2_manage_screens.dart` | "Managed by me" houses: rent, fee, repairs, renewal, inspections, TDS, documents, tenant history |
| `tk2_payout.dart` | Profile → "Bank for my money" (bank / UPI ID / UPI QR) |
| `tk2_visits.dart`, `tk2_money.dart` | Visits and the Payments tab |
| `tk2_deal*.dart`, `tk2_token.dart`, `tk2_agreement.dart` | After the token: the 10-stage deal to move-in (built as screens, **outside the MVP**) |
| `tk2_notes.dart` | Bell / notifications list |
| `tk2_language.dart` | English / Hindi / Telugu choice (only English built) |

Web (`lib/src/tkweb/`): `tkweb_app.dart` (reads the link and routes), `tkweb_auth.dart`
(login with pre-filled name/number), `tkweb_owner.dart` (owner adds the house),
`tkweb_tenant_form.dart` (tenant fills their needs), `tkweb_forms.dart` (photo upload
page), `tkweb_deal.dart` (deal steps).

### Product rules that must never break

1. A tenant never sees the door number, full address, owner name/number, keys or
   private notes: not in the message, link, web page or booking. Code:
   `tk2PublicPayload` (`tk2_link.dart`); rules: `publicOnly()` in `database/firestore.rules`.
   A test checks both lists match.
2. Card heading = society name, else area. Never the broker's own label.
3. Visit fee ₹0–500 (₹0 = free visit). Only the server function `tk2ConfirmVisit`
   can mark a visit done (broker types the tenant's 4-digit code).
4. **Confidential look:** every "only for you" section uses the light green panel,
   lock icon, green heading "Confidential · only for you" and a line saying it is
   never shared.
5. Tapping empty space closes the keyboard, on every screen of every app
   (`TkTapAwayKeyboard`).
6. Property onboarding (owner, house, rent, keys) is separate from rent-agreement
   papers (Aadhaar, bank, old agreement). Those are asked only after a tenant blocks
   the house.
7. Simple words on screen, no repeated steps. Reuse existing screens; change only
   what Aman asks.

---

## 3. User journeys (as built on staging today)

### 3.1 Broker (mobile app)

**First open**
1. Splash → welcome slides → language (English / हिन्दी / తెలుగు; only English is built)
   → login with name + mobile → OTP.
2. Usual token amount is asked with the first property, not at sign-up.
3. Until he adds a house, one **example property** is shown (tag "Example").

**Bottom bar:** Home · Properties · Tenants · Plan · Payments. Profile opens from the
photo at the top left of Home.

**Home**
- "Today's work · N" line → list of what to do now, most urgent first: visits due or
  passed without the code, deal steps, tenants to call back, owner added the house
  ("Check and share it"), tenants with suiting homes not yet sent, rent late on
  managed houses, renewals, open repairs, inspections, TDS certificates, own tasks.
- Properties below with a small "+ Add".

**Add a property**, two ways:
- **Add manually**: name only he sees → address in parts (flat no. is private, society,
  area with suggestions, city) → size, facing, parking → BHK, floor, furnishing →
  rent + maintenance, deposit, who can rent, pets, available from → visit days/times →
  visit fee → photos (up to 10; camera or gallery; or "Get a link to upload photos"
  that anyone can use) → **Confidential · only for you**: owner name/phone, flat no.,
  keys, note, brokerage (who pays, how much).
- **Send link to owner**: number/email + name → pick app (WhatsApp, WhatsApp Business,
  SMS, Email, Gmail, Copy link). The broker then sees "Waiting for <owner>" with four
  parts (Owner, Property, Rent, Keys and visits: Received/Waiting), Remind, Call,
  Stop this request. When the owner submits: "Check and share".

**Property page**
- Photo slider; tap the photo to change/add photos (opens only the Photos step).
- Two tabs: **Customers see** (with "Edit what customers see") and **Only you** (with
  "Edit only-you details", the confidential step only).
- Pill "Finding a tenant · tap if you manage it" / "Managed by me".
- Active / Not active switch (asks why; 10 months later the bell asks if it is free again).
- **Share**: one share sheet. His own tenants first (suiting first, "Already sent"
  last), then Copy link and the apps. The house must be active and saved on the
  server before a link goes out (`Tk2Sync.ensureOnline`).

**The WhatsApp message** (PR 5, 13 Dec):
```
🏠 *2 BHK for ₹25,000 in Sri Sai Residency*
📍 Madhapur, Hyderabad
🛋️ Semi-furnished
📅 Available now

👉 *Know more:* https://trustkeyper-tk2-staging.web.app/p/<id>

– Broker name, number
```
"Hi <name>," on top when sent to one tenant. WhatsApp's link preview shows the
house's first photo with the headline (served by the `tk2Preview` function).
WhatsApp cannot hide a URL behind text, so the link stays visible.

**Tenants tab**
- Search, "Add tenant", newest first. Card: what they need, "Details missing",
  "Call today", how many of his homes suit, "Waiting for their details".
- **Add tenant** starts with a choice:
  - *Add details myself*: 3 screens: (1) name, number, budget (+ adjustable), areas;
    (2) home or room, BHK (multi), furnished (multi), tenant type, move-in;
    (3) optional: people, work, food, pets, brokerage, email, LinkedIn.
    The **Assistant** switch listens to a speaker-phone/in-person conversation and
    fills the boxes (never overwrites what the broker typed). Or paste notes.
  - *Send link to tenant*: tenant fills the same 3 screens on the web; answers land
    in the app by themselves. Meanwhile the tenant page shows a waiting spinner,
    "Cancel link and add manually" and "Send the link again".
- **Tenant page**: "Send properties" (main button; suiting homes ticked; one message
  for all), Call, WhatsApp, **Status** dropdown (Still looking / Found a home / Not
  interested → Rental Desk's "Where did the tenant go?" questions → 10-month
  check-back call), next call date, call notes, "Homes for <name>".
- Matching rules (own active homes): BHK, rent + extra maintenance within budget
  (+stretch), furnishing, who can rent, pets, free within 15 days of move-in, areas first.

**Plan tab** (calendar, replaced Visits on 13 Dec)
- Week/Month view with dots, Today, chosen day's list, "Coming up · next 2 weeks",
  search a year back and ahead, Add task (title, day, time, house, note).
- The app fills it: visits, own tasks, rent/fee days of managed houses (tap = mark
  paid), inspections (tap = done, optional WhatsApp report to owner), renewal talk,
  agreement end, TDS certificate dates.
- Visit handling: call the tenant, add gate pass, type the tenant's 4-digit code to
  get the fee, Did not come, Cancel.

**Managed by me (property management)**
- Mark a property "Managed by me" → asks which reminders (inspection gap, report to
  owner, tenant cuts TDS).
- Managed house page: tenant + owner (Call/WhatsApp); this month's rent, your fee,
  rent to owner (mark paid/received/sent); earlier months; agreement with **Renew**;
  **Repairs** (Request → Owner OK → Work booked → Fixed → Closed); management log;
  **Documents** (owner: Aadhaar, ownership proof, bank/cancelled cheque, previous
  agreement, PM agreement; tenant: rent agreement, move-in/out photos, Aadhaar, PAN);
  "Tenant moved out" → Tenant history.

**Payments tab**: every transaction (visit fees held/released/refunded, tokens…).

**Profile**: Held for you / Yours money cards, **Bank for my money** (bank account
with IFSC lookup, UPI ID, or UPI QR read on the phone; one main way; nothing marked
verified yet), **Reminders** (six switches, rent-late day, renewal window),
**Notifications** (choices saved; the phone does not ping yet), Language, logout.

### 3.2 Owner (web, from "Send link to owner")

1. Opens `https://trustkeyper-tk2-staging.web.app/#i-<invite>-<pack>`. The pack
   pre-fills the owner's name and number on the login (editable).
2. "We will ask for these": address, phone, email, rent and deposit, keys (and a
   note that Aadhaar/bank/old agreement come only at agreement time).
3. OTP login (phone or email; any country code).
4. Same house steps the broker uses (no visit fee, no brokerage) → photos → **Keys**
   (Me / another broker / security / someone else) → **Save and submit**.
5. "All done": Upload documents now (placeholder, files not stored yet) or Done.
6. The house appears in the broker's app with owner name, number and keys in the
   private part; Today's work says "Check and share it".

### 3.3 Tenant (web)

**From a property link** (`…web.app/p/<listingId>[/<phone base36>]`)
1. Sees photos, rent card, facts, fee rules, "What happens next". No login to look.
2. **Book a visit**: day + time inside the broker's window, at least 1 hour ahead.
3. Login: name + mobile (pre-filled when the broker sent it to them) → OTP.
4. Pays the visit fee (**test payment only**) → "Your visit": when (add to Google
   Calendar), where (no flat number; Google Maps), broker (Call), **4-digit visit
   code**, cancel.
5. At the house he gives the broker the code → fee is released to the broker.
6. Money rules: cancel within 5 min = refund minus 2%; later = no refund; no-show =
   broker gets half; broker cancels = full refund.
7. After the visit (outside the MVP, screens built): liked it → token blocks the house
   → documents → agreement → e-sign → deposit + rent + brokerage → keys → move-in.

**From a "fill your details" link** (`#t-<linkId>-<pack>`)
1. Same 3 screens as the broker's Add tenant, in the tenant's words. Name filled
   (editable), number locked, "Add another number".
2. "Send my details" → saved to `tk2TenantLinks/{id}` → the broker's app takes it in.

**From a photo link** (`#u-<dropId>-<pack>`): anyone picks photos (≤10 MB total),
"Upload N" → photos land on the house in the broker's app.

---

## 4. What changed recently (6–13 Dec 2026)

Full detail per change: `docs/CHANGELOG-staging.md` (Changes 98–113).

| Date | Change | What |
| --- | --- | --- |
| 6 Dec | 98 | Today's work on Home; Tenants tab + matching; new bottom bar; language screen |
| 7 Dec | 99 | Owner links from the phone open again on the website |
| 7 Dec | 100 | Reminders really open WhatsApp/SMS/email; 3-step Add tenant; area suggestions; call assistant; tap-away keyboard |
| 7 Dec | 101 | Choose WhatsApp or WhatsApp Business |
| 7 Dec | 102 | One share sheet; Send properties; tenant link; photo link; BHK naming |
| 9 Dec | 103, 107 | Owner/tenant links pre-fill name and number (demo and server links) |
| 9 Dec | 104 | **TestFlight app moves to the staging server**; photo link uploads straight to the house |
| 9 Dec | 105 | Profile → Reminders; "My Properties" for managed houses |
| 9 Dec | 106 | Onboarding kept apart from agreement papers; new "Setting up" screen |
| 9 Dec | 108, 109 | Form headers hide on scroll; owner web "Save and submit", HEIC photos fixed |
| 13 Dec | 110 | Tenant link form like "Add details myself"; answers land in the app; Status dropdown |
| 13 Dec | 111 | **Plan tab** (calendar); managed-house reminders, documents, tenant history; Notifications choices |
| 13 Dec | 112 | Bank for my money (bank / UPI ID / UPI QR) |
| 13 Dec | 113 (PRs 3, 4, 5) | Short `/p/<id>` links + WhatsApp photo preview (`tk2Preview`); per-tab Edit; tap photo to change photos; headline-style WhatsApp message |

---

## 5. What is running on the staging server today

| Piece | State |
| --- | --- |
| Website `https://trustkeyper-tk2-staging.web.app` (Hosting target `tk2`) | Published 13 Dec from staging `755335c`, with the `/p/**` rewrite to `tk2Preview` |
| Firestore rules | TK2 blocks live, including `tk2PhotoDrops` and `tk2TenantLinks`. **Live staging rules differ from the repo outside TK2**: merge only new `tk2…` blocks into the live rules, never deploy the repo file as-is. Backups of live rules: `~/tk2-rules/` on Aman's Mac |
| Functions | `tk2ConfirmVisit`, `tk2FinalizeFile`, `tk2Preview` (asia-south1). `tk2Preview` invoker IAM check is off because org policy blocks public invokers. **Check:** PR 5 (`d850e7c`) changed `functions/tk2.js`; redeploy `tk2Preview` if it was not done after 13 Dec |
| iPhone app | TestFlight "TrustKeeper 2", bundle `com.trustkeyper.tk2`, team `28JNT7H8KA` (Sumit's), Firebase iOS app `1:882743913919:ios:0e6387885a884e92d4c50a`. Builds are uploaded from Aman's Mac |
| Android | Not on the store. An old APK branch (`fix/tk2-android-apk`, 2 Dec) is not merged |
| Payments | Test only. No Razorpay connected for TK2. **Real money needs Aman's sign-off** |

Firebase access: `info@trustkeyper.com` has staging access. Aman's Gmail has none;
`sumit@trustkeyper.com` sees production only.

---

## 6. Data model (Firestore, all `tk2…`)

| Collection | Holds | Read | Write |
| --- | --- | --- | --- |
| `tk2Brokers/{uid}` | Profile, default token, contacts, `account` (incl. `payout`), **and** `reminders`, `managed[]` (managed houses with rent log, repairs, documents, tenant history), `planTasks[]`, `notify` | that broker | that broker |
| `tk2Listings/{id}` | Public listing (`tk2PublicPayload` + brokerUid, ownerUid, inviteId, active, photo URLs) | anyone by id | broker; owner who added it |
| `tk2Private/{id}` | Full listing: flat no., owner, keys, note, owner answers | broker; that owner | broker; that owner |
| `tk2Invites/{id}` | Owner link | broker; verified recipient | broker; owner claims once |
| `tk2PhotoDrops/{id}` | Photo-upload link (7 days) | broker | broker; marks `seen` |
| `tk2TenantLinks/{id}` | Tenant "fill your details" link + answers | by id, no sign-in | tenant once while `waiting`; broker cancels/takes |
| `tk2Visits/{id}` (+ `secret/code`) | Visit + 4-digit code (tenant only) | broker, tenant | tenant books; limited status changes; only `tk2ConfirmVisit` sets `done` |
| `tk2Trips/{tenant}_{listing}` | Tenant journey answers | tenant, broker | tenant |
| `tk2Deals/{id}` | Post-token deal (outside MVP) | parties | server reserves create/payment/signing |

Storage: `tk2/listings/{id}/` photos (public read) · `tk2/drops/{dropId}/` photo
link uploads · `tk2/visits/{id}/` gate passes · `tk2/people/{uid}/managed/{houseId}/`
managed-house documents (owner-only).

**Still only on the phone (not on the server):** the broker's **tenants** (the
Tenants tab), call-assistant recordings (`tk2_call_queue`), language choice.

---

## 7. What the backend needs (in priority order)

### A. Needed for the MVP launch (properties + tenants + share + paid visit)
1. **Tenants on the server.** Add `tk2Tenants/{id}` (broker-only) and mirror
   `Tk2Store` tenants through `Tk2Sync` like listings. Today a reinstall or new phone
   loses them. Rules + a rules test.
2. **Real visit-fee payment (Razorpay, test mode first).** Create order on booking,
   verify by webhook on the server, hold → release on `tk2ConfirmVisit` → refund per
   the money rules (section 3.3). Broker payouts to the `account.payout` main way.
   Aman signs off before live money.
3. **Verify `tk2Preview` is on the latest code** and that WhatsApp shows the house
   photo for `/p/<id>` links.
4. **Pilot run on staging** with Madhav's and Aman's numbers: add house → share →
   tenant books → code confirms. Check OTP on real phones (iOS reCAPTCHA fallback
   today; APNs silent verification not set up).
5. **Production plan**: today everything is on `trustkeyper-app-staging`. Decide
   whether launch stays on staging for the pilot or moves to a new/prod project.

### B. Soon after launch
6. **Phone notifications.** The Notifications choices are saved but nothing pings.
   Needs FCM + APNs key + a scheduled function that reads `tk2Brokers` reminders,
   managed houses and plan tasks (morning ping hour in `notify`).
7. **Split `tk2Brokers/{uid}`.** Managed houses, rent logs, repairs, documents and
   plan tasks all live in one document; it will hit Firestore's 1 MB limit. Move to
   subcollections (`tk2Brokers/{uid}/managed/{houseId}`, `…/tasks/{id}`).
8. **Owner documents.** The owner web "Upload documents now" is a placeholder.
   Store under `tk2/people/{uid}/…` with owner-only rules.
9. **Bank verification** (penny drop / UPI validate) for `account.payout`; then show
   "Verified".
10. **Call assistant on the server**: upload `tk2_call_queue` recordings,
    transcribe, extract the same `Tk2Heard` fields; Android native listener.
    The AI is a placeholder for now (Aman's decision).
11. **Automatic WhatsApp/SMS** (today the broker's own WhatsApp sends everything).

### C. Later (screens exist, not in the MVP)
Token, deal stages, agreement generation from templates (lawyer review pending),
e-sign (Leegality), society email, signed-agreement PDF, photo watermark burned in
on upload, videos on the photo link, Hindi/Telugu.

---

## 8. Build, test, deploy (cheat sheet)

Flutter 3.38.6. From `apps/flutter_app`:

```bash
flutter analyze --no-pub lib/src/tk2 lib/src/tkweb
flutter test test/tk2                      # ~100 tests, all pass on staging
npm --prefix ../../functions test          # functions
# rules tests: functions/rules-test/tk2.test.mjs on the emulators
```

Known noise: about 39 old golden/layout test failures in the full `flutter test`
suite exist on staging without TK2 changes; one old `info` in `broker_desk_gate.dart`.

- **iPhone (Xcode):** clone `staging`, put the staging plist at
  `ios/Runner/GoogleService-Info-TK2.plist` (git-ignored), `tk2_cloud.json` next to
  `pubspec.yaml`, then
  `flutter build ios --flavor tk2 -t lib/main_tk2.dart --dart-define-from-file=tk2_cloud.json --release --config-only`,
  open `ios/Runner.xcworkspace`, scheme **tk2**, Run. On Aman's Mac the working
  checkout is `~/tk2-web-deploy` (has the plist and settings).
- **Website:** `scripts/tk2-build.sh web staging` then `scripts/tk2-build.sh deploy-web`.
- **Functions:** deploy only the TK2 ones, e.g. `firebase deploy --only functions:tk2Preview --project staging`.
  Functions before hosting (hosting refuses the `/p/**` rewrite while the function is missing).
- **Rules:** fetch live staging rules, add only the new `tk2…` block, deploy, keep a backup.
- Git: feature branch from `staging` → PR into `staging`. Never push to `main`.

---

## 9. Other notes (deeper detail)

| Doc | Use it for |
| --- | --- |
| `docs/CHANGELOG-staging.md` | Every change with files and checks (newest at the end) |
| `docs/TRUSTKEEPER2-BACKEND.md` | Original backend handoff (Nov): rules detail, pilot scope, deploy steps, deal backend |
| `docs/TRUSTKEEPER2-MOBILE.md` | iOS/Android build setup |
| `docs/TRUSTKEEPER2-BUILD-RECORD.md` | The post-token deal (Changes 93–96) |
| `docs/TRUSTKEEPER2-JOURNEYS.md` | Older journeys (2 Nov), incl. full money table and post-token steps |
| `docs/HANDOFF-broker-desk-access-ajay.md` | Web "Broker" login → Rental Desk gate (Change 97) |
| `AGENTS.md` | Repo rules (branches, staging-first, payments) |
