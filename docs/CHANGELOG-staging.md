# TrustKeyper App – Change Log (staging)

Mirror of the Google Doc "TrustKeyper App – Change Log (staging)" (https://claude.ai/code/artifact/1282d8b3-af50-488a-a85c-f1a0bbc47247).
Readers: human engineers and AI agents. One entry per change, newest last. Pushed to `staging` together with each code push.

## Ground rules
- Repo: `desicode-blip/Trustkeyper-Flutter`, app in `apps/flutter_app`
- All collaborative changes go to branch `staging` only. `main` = production, never touched.
- Each entry: date, what/why, behaviour, files, commit, how to test, plus an AGENT RECORD block.

## Change 1 – Onboarding carousel redesign
Date: 2026-10-15 · Commit: `900926f` on `staging` · Status: built on iPhone for review

What & why: the 4 welcome slides become one screen with a large central image and short, emotion-led copy below, replacing the small icon + long text. Goal: faster, warmer first impression.

Behaviour
- Large rounded image card per slide (existing `welcome-*.svg`, same colours); swipe it left/right.
- Auto-advances every 4 s; timer pauses while a finger is on the image and restarts after any swipe or tap.
- Bottom-left: Skip (text-only, muted, tertiary) -> `/login`. Bottom-right: Next -> next slide; on slide 4 it reads "Get started" -> `/login`.
- If slide 4 sits for 4 s, the carousel ends and goes to `/login`.
- Dots animate; title/body cross-fade.

Copy: (1) Paperwork without the stress · (2) Rent that never slips · (3) A home that feels cared for · (4) Everyone on the same page.

Files: `lib/src/features/auth/presentation/auth_screens.dart` (`OnboardingScreen` only). No route, asset or backend change.

Review notes: `flutter analyze` / tests were not run (no Flutter in the cloud sandbox); run `test/design_layout_test.dart` locally. `AGENTS.md` asks for feature branches; by owner's instruction this work is on `staging` directly.

Test: launch app -> onboarding. Check swipe, Next, 4 s auto-advance, Skip, end-of-carousel -> login.

```
AGENT RECORD – Change 1
id: CHG-001
date: 2026-10-15
repo: desicode-blip/Trustkeyper-Flutter
branch: staging   (never main)
commit: 900926f
app_dir: apps/flutter_app
file: lib/src/features/auth/presentation/auth_screens.dart
symbol: OnboardingScreen / _OnboardingScreenState
route: /onboarding -> on finish/skip: context.go('/login')
assets: assets/design/welcome-{agreement,rent,home,trust}.svg (unchanged)
rules:
  - PageView of 4 slides, image card + title/body below
  - autoAdvance = 4s Timer; reset on page change; paused on pointer down, restarted on pointer up/cancel
  - slide 4 + timer expiry or button -> /login
  - Skip (TextButton, AppColors.muted) bottom-left -> /login at any slide
  - Next / 'Get started' (PrimaryButton, width 148) bottom-right
not_changed: routes, assets, backend, other screens
verification: flutter analyze/tests NOT run (no Flutter in cloud); run test/design_layout_test.dart locally
manual_test: launch app; swipe, Next, wait 4s, Skip, finish -> login
```

## Change 2 – Onboarding progress dots + back/forward swipe
Date: 2026-10-16 · Commit: `46aee39` on `staging` · Status: built on iPhone for review

What & why: the 4 s auto-advance is now visible. The current dot stretches into a pill and fills left to right over 4 s; when full, the next slide appears. Gives users a sense of timing and control.

Behaviour
- Current slide's dot = wider pill that fills left -> right in 4 s; completed slides' dots are full, upcoming are empty.
- Fill completes -> advance to next slide; on slide 4 -> `/login`.
- Swipe left = forward, swipe right = back (any slide). Fill restarts on each slide change.
- Finger down on the image pauses the fill; lifting without changing slide resumes it.
- Next / Skip unchanged.

Files: `lib/src/features/auth/presentation/auth_screens.dart` (`_OnboardingScreenState`: `Timer` replaced by an `AnimationController`).

```
AGENT RECORD – Change 2
id: CHG-002
date: 2026-10-16
branch: staging (never main)
commit: 46aee39
file: apps/flutter_app/lib/src/features/auth/presentation/auth_screens.dart
symbol: _OnboardingScreenState (SingleTickerProviderStateMixin; field `progress` AnimationController 4s)
rules:
  - progress completed -> _next(); last slide -> context.go('/login')
  - onPageChanged -> progress.forward(from: 0)
  - Listener pointerDown -> progress.stop(); pointerUp/cancel -> resume if not completed
  - dots: active width 36, others 8; fill = FractionallySizedBox(widthFactor: progress.value) left-aligned; past dots fill 1.0
  - swipe both directions via PageView (default physics)
not_changed: copy, images, Skip/Next buttons, routes
verification: flutter analyze/tests NOT run (no Flutter in cloud)
manual_test: watch dot fill 4s then auto-advance; swipe right to go back; hold finger to pause; finish slide 4 -> login
```

## Change 3 – New onboarding illustrations + one-line "Get started"
Date: 2026-10-16 · Status: built on iPhone for review

What & why: the single-icon images looked thin. Each slide now has a richer flat illustration in the product palette (document + signature + stamp; calendar + coins + bank; house + shield + photo; three people around a trust shield). The "Get started" button wrapped onto two lines; it now widens so the label stays on one line.

Files: `assets/onboarding/welcome-{agreement,rent,home,trust}.svg` (new, replace use of `assets/design/welcome-*.svg` on this screen only); `lib/src/features/auth/presentation/auth_screens.dart` (image path, no colour filter, width 0.94; button width 148 -> 200 on last slide via `AnimatedContainer`).

```
AGENT RECORD – Change 3
id: CHG-003
date: 2026-10-16
branch: staging (never main)
files:
  - apps/flutter_app/assets/onboarding/welcome-agreement.svg, welcome-rent.svg, welcome-home.svg, welcome-trust.svg (320x360, multi-colour, no text/fonts)
  - apps/flutter_app/lib/src/features/auth/presentation/auth_screens.dart (_OnboardingScreenState)
rules:
  - SvgPicture.asset('assets/onboarding/${icon}.svg'), no colorFilter, FractionallySizedBox widthFactor 0.94
  - footer button width: isLast ? 200 : 148 (AnimatedContainer 200ms)
not_changed: assets/design/welcome-*.svg (left in place, now unused by onboarding), copy, timing, routes
verification: SVGs rendered in Chromium and checked visually; flutter analyze/tests NOT run
manual_test: all 4 slides show new art; slide 4 button reads 'Get started' on one line
```

## Change 4 – Login back button, colourful hero, no auto-jump to login
Date: 2026-10-16 · Status: built on iPhone for review

What & why: (1) Login gets a back arrow (existing `ApprovedBackButton`) so users can return to the carousel; it appears only when they arrived from onboarding and returns to slide 4. (2) The skyline behind the logo is now colourful (sky gradient, sun, clouds, four coloured buildings with windows, green ground). (3) The carousel no longer jumps to login by itself: on slide 4 the dot fills and stops; only "Get started" (or Skip) opens login.

Files: `lib/src/core/routing/app_router.dart`, `lib/src/features/auth/presentation/auth_screens.dart`, `lib/src/features/auth/presentation/approved_auth_widgets.dart`.

```
AGENT RECORD – Change 4
id: CHG-004
date: 2026-10-16
branch: staging (never main)
files: apps/flutter_app/lib/src/core/routing/app_router.dart, lib/src/features/auth/presentation/{auth_screens,approved_auth_widgets}.dart
rules:
  - onboarding -> login navigates to '/login?from=onboarding' (Get started and Skip)
  - router: /login builds LoginScreen(onBack: from==onboarding ? go('/onboarding?page=3') : null)
  - /onboarding?page=N -> OnboardingScreen(initialPage: N)
  - LoginScreen.onBack -> ApprovedLoginHero(onBack) shows ApprovedBackButton at left:24 top:14
  - onboarding progress completed on last slide: no navigation
  - ApprovedLoginHero: gradient D9E6FF->FFF1E0, sun, 2 clouds, 4 buildings (blue/green/orange/purple), green ground; logo card unchanged
not_changed: other routes; direct /login (e.g. after sign-out) shows no back arrow
verification: flutter analyze/tests NOT run
manual_test: finish carousel -> wait on slide 4 (stays); Get started -> login; back arrow -> slide 4; hero colourful
```

## Change 5 – Broker Home: calmer layout, nav pill margin
Date: 2026-10-25 · Status: built on iPhone for review

What & why: Home had too many CTAs and little breathing room. (1) Removed "What do you want to do today?" and the language selector (language stays in Settings). (2) "Make rent agreement" is one blue card, title only, whole card tappable, no Start button/subtext. (3) Tiles renamed "Onboard property" and "Add tenant", now slim horizontal tiles. (4) Pending drafts section ("Continue your agreement") sits in a soft grey panel; each draft is a spacious white card, tappable to continue, small delete icon (tooltip "Delete draft") instead of Continue/Delete buttons, 5-step progress bar kept, "Draft" chip removed. (5) Bottom nav: selected light-blue pill no longer touches the outer pill (8px horizontal padding, 2px item padding).

Files: `lib/src/features/broker/presentation/{approved_broker_home,broker_draft_cards}.dart`, `lib/src/core/widgets/approved_navigation.dart`; tests `broker_approval_test`, `broker_updates_test`, `widget_test` updated. Note `BrokerDraftCard` is shared with Agreements list and Unfinished drafts screen, so those also get the new card.

```
AGENT RECORD – Change 5
id: CHG-005
date: 2026-10-25
branch: staging (never main)
files:
  - apps/flutter_app/lib/src/features/broker/presentation/approved_broker_home.dart
  - apps/flutter_app/lib/src/features/broker/presentation/broker_draft_cards.dart (BrokerDraftCard also used in broker_agreements_list.dart, unfinished_drafts_screen.dart)
  - apps/flutter_app/lib/src/core/widgets/approved_navigation.dart
rules:
  - home: no subtext, no language button; greeting in FittedBox(scaleDown, left)
  - rent card: Material(AppColors.primary) + InkWell -> _create('/broker/start'); pending -> grey, text 'Waiting for approval', onTap null
  - tiles: 'Onboard property' -> /broker/property, 'Add tenant' -> /broker/start
  - draft card: InkWell continue -> /broker/progress/<id>; IconButton tooltip 'Delete draft' -> confirm dialog -> repository.remove
  - drafts section wrapper: AppColors.surfaceMuted, radius 28; 'See all N saved drafts' only if N>1
  - nav: container padding horizontal 8; items Padding horizontal 2 (no fixed 74 width)
not_changed: routes, repositories, bell/profile header
verification: flutter analyze/tests NOT run (no Flutter in cloud); tests edited by hand
manual_test: Home shows blue tappable card; tiles renamed; draft card tap continues, trash icon deletes after confirm; Home nav pill has gap on left
```

## Change 6 – Bottom navigation matches approved design
Date: 2026-10-26 · Commit: `f5ae60b` · Status: built on iPhone for review

What & why: bottom bar now matches the Claude Design artboard "1 · One item to continue" (canvas "TrustKeyper Broker Home – redesign"). Selected item is a soft-blue pill inset from the outer pill; unselected items are plain.

Files: `lib/src/core/widgets/approved_navigation.dart` (`ApprovedBrokerNavigation`).

```
AGENT RECORD – Change 6
id: CHG-006
date: 2026-10-26
branch: staging (never main)
commit: f5ae60b
file: apps/flutter_app/lib/src/core/widgets/approved_navigation.dart
rules:
  - outer pill: margin L12 R12 B20, height 76, padding horizontal 8, radius 38, white, border #EEF2F8, shadow rgba(heading,.14) blur 28 offset (0,8)
  - items: Row spaceBetween; icon 24, label 12px (w500 selected / w400), gap 3, item radius 26
  - selected: bg AppColors.primarySoft, color primaryDark, padding H14 V8; unselected: padding H8 V8, color muted, no fill
source_design: Claude Design artboard '1 · One item to continue'
not_changed: labels, icons, routes
verification: flutter analyze/tests NOT run
manual_test: selected tab pill has a visible gap to the outer border on all five tabs
```

## Change 7 – Home "Continue" panel (drafts + bank in one card)
Date: 2026-10-26 · Status: built on iPhone for review

What & why: pending actions are grouped in ONE panel headed "Continue", following Claude Design artboard "2 · Several items". Each unfinished agreement is a row "Complete rent agreement" with the property name as subtext (no progress bar, no delete icon on Home; delete stays in the saved-drafts list). "Add your bank" is a warm row inside the same panel with a "+" circle instead of an Add button. "See all N saved drafts" sits at the bottom of the panel when more than 2 drafts exist.

Files: `broker_draft_cards.dart` (`BrokerDraftSection` + new `_ContinueRow`; `BrokerDraftCard` unchanged and still used by agreements list / unfinished drafts), `broker_shell.dart` (passes `onAddBank`), `approved_broker_home.dart` (standalone bank card only shown when there is no drafts section).

```
AGENT RECORD – Change 7
id: CHG-007
date: 2026-10-26
branch: staging (never main)
files:
  - apps/flutter_app/lib/src/features/broker/presentation/broker_draft_cards.dart
  - apps/flutter_app/lib/src/features/broker/presentation/broker_shell.dart
  - apps/flutter_app/lib/src/features/broker/presentation/approved_broker_home.dart
rules:
  - panel: AppColors.surfaceMuted, radius 28, heading 'Continue' 18/w500
  - draft row: title 'Complete rent agreement', subtitle propertyAddress (or 'Unnamed property'), chevron, tap -> /broker/progress/<id>; max 2 rows
  - bank row (only if !profile.hasBankAccount): amber FFF3E0/F3C98B, 'Add your bank' / 'So we can send your fees', '+' circle, tap -> /broker/bank
  - 'See all N saved drafts' -> /broker/unfinished, only if N > 2
  - panel also renders (bank row only) when there are no drafts but bank is missing
not_changed: routes, repositories, BrokerDraftCard on other screens
source_design: Claude Design artboard '2 · Several items'
verification: flutter analyze/tests NOT run
manual_test: Home with 3+ drafts and no bank shows heading Continue, 2 draft rows, bank row with +, See all link, all inside one panel
```

## Change 8 – Home action buttons: one slim style, no truncated labels
Date: 2026-10-26 · Status: built on iPhone for review

What & why: "Onboard property" was cut to "Onboard prope…". The three actions now share one `_HomeTile` style (icon + label, radius 18). "Make rent agreement" is full width and filled blue with a white arrow circle (primary). "Onboard property" and "Add tenant" sit side by side (flex 6:5); labels use FittedBox(scaleDown) so they shrink instead of showing dots.

```
AGENT RECORD – Change 8
id: CHG-008
date: 2026-10-26
branch: staging (never main)
file: apps/flutter_app/lib/src/features/broker/presentation/approved_broker_home.dart
rules:
  - _HomeTile(primary:true) -> AppColors.primary fill, white text 18/w600, arrow circle; disabled (approvalPending) -> AppColors.muted, label 'Waiting for approval', onTap null
  - secondary tiles: white, border AppColors.border, label 16/w500 in FittedBox(scaleDown), flex 6 (Onboard property) : 5 (Add tenant)
  - routes unchanged: /broker/start, /broker/property, /broker/start
verification: flutter analyze/tests NOT run
manual_test: all three labels fully visible on a 390pt-wide phone
```

## Change 9 – Onboard property: papers, agreement and signing journey
Date: 2026-10-26 · Status: built on iPhone for review (approved design: 110-screen "Onboard property" canvas)

What & why: "Onboard property" now opens two choices only: **Send link to owner** or **Add manually** (the old property form). Sending a link asks the owner by WhatsApp (phone) or email for 8 papers (Aadhaar, phone, email, tenant agreement, rent & deposit, bank, address, key holder). The broker sees each paper as Waiting / Checking / Approved / Not approved (with reason) / Needs you, can ask again (2-hour wait), add it themselves, call, or stop the request. When all are approved the house is created and the broker answers 4 questions (fee type, how owner pays, start date + months, notes). Then: agreement "preparing" → Draft review with key points → change requests both ways (max 3 rounds per point, versions kept) → lock final → stamp paper → printing → sign with a code (owner and broker) → house ready. Only the broker can skip the agreement. Home "Continue" panel lists houses that still need something.

IMPORTANT – what is real and what is pretend: everything is stored on the phone only (`PropertyOnboardingStore`, SharedPreferences key `property_onboardings_v1`). Sending email/WhatsApp, reading papers, writing the draft, buying stamp paper and e-sign are NOT connected. A grey "TEST ONLY" card on each house page has buttons to pretend the owner or our team did the next step. Test sign code: 123456.

```
AGENT RECORD – Change 9
id: CHG-009
date: 2026-10-26
branch: staging (never main)
new_files:
  - apps/flutter_app/lib/src/features/broker/data/property_onboarding.dart  (models + local store + test helpers)
  - .../presentation/onboarding_widgets.dart (shared UI: OnbPage, OnbRow, OnbPill, OnbBanner, OnbStageBar ...)
  - .../presentation/onboarding_start_screens.dart (OnboardChooseScreen, OnboardNewScreen)
  - .../presentation/onboarding_house_screens.dart (PropertySetupScreen, PaperDetailScreen, AskAgainScreen)
  - .../presentation/onboarding_agreement_screens.dart (questions, draft, changes, versions, SignScreen)
  - apps/flutter_app/test/property_onboarding_test.dart
changed_files:
  - core/routing/app_router.dart: /broker/property -> OnboardChooseScreen; /broker/property/manual -> BrokerPropertyScreen (old form); /broker/property/new; /broker/onboarding/:id and children paper/:key, ask/:key, questions, draft, change, changes, change/:cid, versions, sign
  - broker_agreement_steps_screen.dart: "add property" now pushes /broker/property/manual
  - broker_draft_cards.dart: Continue panel also lists open PropertyOnboarding rows (title=homeTitle, subtitle=homeSubtitle)
rules:
  - phases: papers -> questions -> preparing -> review -> printing -> signing -> ready (agreementSkipped jumps questions -> ready)
  - ask-again cooldown 2h (lastAskedAt); change rounds max 3 per clause; wrong sign code locks after 3 tries
  - fee types: days (once), percent (monthly), fixed (monthly), once (one time); percent > 20 asks to confirm; > 100 blocked
not_connected_needs_backend: WhatsApp/email sending, owner web page, automatic paper reading, draft generation, stamp paper, e-sign OTP, Firestore storage (+ rules), push
verification:
  - flutter analyze: No issues found
  - new tests test/property_onboarding_test.dart: 5 passed
  - full suite: 38 tests fail, the SAME 38 fail on the branch before this change (pixel/font tests in this Linux cloud); none are new
manual_test: Home > Onboard property > Send link > fill owner > Sent > open house > tap TEST ONLY buttons through every phase
```

## Change 10 – Onboard property: fixed heading with shadow, floating-label fields, right keyboard
Date: 2026-10-26 · Status: built on iPhone for review

What & why: (1) The heading block (progress bars, step, back button, title, subtitle) stays fixed with a soft shadow below it; the list scrolls under it. (2) Text boxes use the Material floating label: the name sits inside the box and moves up when you tap or type. Done only on the Onboard property screens first, to be approved before the rest of the app. (3) Owner contact: Email shows the full letter keyboard with @ and dot (no spaces); WhatsApp shows a number keypad, digits only, max 10.

```
AGENT RECORD – Change 10
id: CHG-010
date: 2026-10-26
branch: staging (never main)
files:
  - apps/flutter_app/lib/src/features/broker/presentation/onboarding_widgets.dart (OnbPage header container + 10px shadow gradient overlay; OnbTextField uses InputDecoration.labelText, new params formatters, capitalization)
  - apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart (ValueKey('contact-<channel>') forces keyboard refresh; email=TextInputType.emailAddress; whatsapp=TextInputType.number + digitsOnly + max 10)
scope: only screens built with OnbPage/OnbTextField (Onboard property journey). Other app screens NOT changed yet - awaiting approval.
verification: flutter analyze: No issues found; test/property_onboarding_test.dart 5 passed
manual_test: Onboard property > Send link: switch Email/WhatsApp, keyboard changes each time; label floats up when typing; scroll list, content slides under the shadowed heading
```

## Change 11 – Taller screens, floating-label fields everywhere, tap outside to deselect
Date: 2026-10-26 · Status: built on iPhone for review

What & why: (1) Onboard property screens no longer show the progress bars, "Step 1 of 4" line or call button; the heading starts at the top, giving more room. (2) The approved floating-label text box (name inside the box, moves up on tap/type, rounded 16) is now the app-wide input style via the theme. (3) Tapping outside a text box closes the keyboard and deselects it, in the whole app.

```
AGENT RECORD – Change 11
id: CHG-011
date: 2026-10-26
branch: staging (never main)
files:
  - lib/src/core/theme/app_theme.dart: inputDecorationTheme = floatingLabelBehavior.auto, label 17 muted, floating label 15 primaryDark, radius 16, focus border 1.5 primary, error borders (design-system rule for ALL inputs)
  - lib/src/app.dart: MaterialApp.router builder wraps app in GestureDetector(translucent) -> FocusManager.primaryFocus.unfocus() on outside tap
  - lib/src/features/broker/presentation/onboarding_widgets.dart: OnbPage no longer renders progress bars, step label, call button (params kept but ignored)
  - lib/src/features/broker/presentation/broker_property_screen.dart: address, size and item-name fields use labelText instead of a separate title above
not_changed: login phone-number field (large special design, hint only), search fields (hint only), dropdowns
verification: flutter analyze No issues; full test suite same 38 failures as before (pixel/font tests), none new
manual_test: any form screen: label sits inside box, floats up on tap; tap blank area -> keyboard closes and box loses focus
```

## Change 12 – Onboard property: "We know this owner" sheet
Date: 2026-10-26 · Status: built on iPhone for review

What & why: The old warning ("already asked / open that request") was a plain confirm box. It is now a soft sheet with the saved owner's card (initial, name, contact, number of houses) and two choices: **Same owner, new house** (keeps the saved name and number and goes on; a new house request is created) or **No, a new owner** (back to the form to change details). It shows when the typed phone/email OR name matches an earlier request (any status).

```
AGENT RECORD – Change 12
id: CHG-012
date: 2026-10-26
branch: staging (never main)
file: apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart (_askSameOwner, match by contact or case-insensitive name; same owner -> copies saved ownerName/channel/contact into the form and continues to step 1)
verification: flutter analyze No issues found
manual_test: send one request for "Choco"; start another with name Choco -> sheet appears; both buttons behave as above
```

## Change 13 – Spacing on Onboard property screens
Date: 2026-10-26 · Status: built on iPhone for review
What: removed the line "We will ask this person for the papers." on Who is the owner?; space from the fixed heading to the first content is now 32 (was 20) on every Onboard property screen; gap between fields is now 26 (was 18).
```
AGENT RECORD – Change 13
id: CHG-013
date: 2026-10-26
branch: staging (never main)
files: .../broker/presentation/onboarding_widgets.dart (OnbPage list top padding 32), .../onboarding_start_screens.dart (no subtitle on step 0; field gaps 26)
spacing_rule_for_design_system: heading -> first field 32; field -> field 26 (other screens not yet changed)
verification: flutter analyze No issues found
```

## Change 14 – Onboard property: "Is there another owner?" step
Date: 2026-10-26 · Status: built on iPhone for review
What: no subtitle; no name box on the page. The page lists owners already added and a "+ Add another owner" button. Tapping it opens a page "Owner 2/3..." with the SAME form as owner 1 (name, Email/WhatsApp, email or phone with the right keyboard) and a "Save owner" button, then returns to the list. Bottom button is always just "Next". Each extra owner can be removed with the X.
```
AGENT RECORD – Change 14
id: CHG-014
date: 2026-10-26
branch: staging (never main)
file: apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart (_ownerForm shared by owner 1 and extra owners; _others is a list of {name, channel, contact}; otherOwners saved as "Name · contact" strings)
note: only owner 1 receives the request (extra owners are saved as names with contact); sending to extra owners needs the backend
verification: flutter analyze No issues found; property_onboarding_test passes
```

## Change 15 – Onboard property: same owner flow as the rent agreement
Date: 2026-10-26 · Status: built on iPhone for review
What: replaced my own owner pages with the rent-agreement flow: **How many owners?** (− / number / + stepper, same look) → **Owner 1 details** (Full name, Mobile number with IN +91, Email Address; chips "Owner 1 of 2" when more than one; button "Next: Owner 2") → **We will ask for these** list of papers for this use case → sent. Bottom bar is the agreement's: "‹ Back" + "Next ›". Owner 1 also chooses how we ask for papers (Email · best / WhatsApp); that field is then required. The "We know this owner" sheet still appears after owner 1.
```
AGENT RECORD – Change 15
id: CHG-015
date: 2026-10-26
branch: staging (never main)
file: apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart (OnboardNewScreen rewritten: _OwnerForm per owner, steps 0 count / 1 owner / 2 check / 3 sent; _bar = Back+Next bar; reuses wizard visuals in broker_agreement_wizard.dart _count/_person)
note: only owner 1 receives the request; other owners saved as "Name · contact"
removed: the old "Is there another owner?" page and "+ Add another owner" button (Change 14)
verification: flutter analyze No issues found; property_onboarding_test passes
```

## Change 16 – Bottom navigation sits lower
Date: 2026-10-27 · Status: built on iPhone for review
What: the floating bar moves down to use the empty space under it. Inside the bar: 12 above the icons, 20 below, so icons are not centred. Gap under the bar is 8; the iPhone home-bar area is no longer left empty below the bar.
```
AGENT RECORD – Change 16
id: CHG-016
date: 2026-10-27
branch: staging (never main)
file: apps/flutter_app/lib/src/core/widgets/approved_navigation.dart (SafeArea bottom:false; margin 12,0,12,8; inner padding 8,12,8,20; fixed height 76 removed)
design_system_rule: bottom nav inner padding top 12 / bottom 20; outer gap to screen bottom 8
verification: flutter analyze No issues found

## Change 17 – Owner details: choose how to reach first
Date: 2026-10-27 · Status: built on iPhone for review
What: on each Owner details page the order is now Full name → "How do we ask for the papers?" (Email · best / WhatsApp, nothing pre-selected) → only after a tap, ONE box slides in (Email Address or Mobile number with IN +91; animated). No star on email: either way is enough. Both grey notes ("We send one short email…" and "Papers go to owner 1…") removed. Each owner has their own choice; owner 1's choice is how the request is sent.
```
AGENT RECORD – Change 17
id: CHG-017
date: 2026-10-27
branch: staging (never main)
file: apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart (_OwnerForm.channel nullable; _validate requires name + channel + that one contact; AnimatedSize+AnimatedSwitcher 250ms for the contact box)
verification: flutter analyze No issues found; property_onboarding_test passes

## Change 18 – Papers order and auto-ticked contact; owner-side flow recorded
Date: 2026-10-27 · Status: built on iPhone for review
What: papers now go in this order: House address, Aadhaar, Phone, Email, Tenant agreement, Rent and deposit, Bank, Key holder. The phone or email we used to ask the owner is ticked (Approved) from the start. Old requests are re-sorted to this order.

OWNER-SIDE FLOW (to build in the house owner's app; the broker app needs few changes):
1. How many owners does the property have that you want registered with us?
2. If one: are you that owner? If yes, pre-fill email, phone and other details we already have.
3. Papers in order: address (creates the house) → Aadhaar → phone (auto-ticked if known) → email (auto-ticked if known) → tenant agreement (now or in the past, if any) → expected rent and deposit → bank → key holder.

```
AGENT RECORD – Change 18
id: CHG-018
date: 2026-10-27
branch: staging (never main)
files: data/property_onboarding.dart (PaperKeys.all order; papers sorted in constructor; create() approves email or phone paper from contact), presentation/onboarding_house_screens.dart (test-panel and waiting checks treat approved as ok), presentation/onboarding_start_screens.dart (check list text and order)
not_built: owner-side screens (owner count, "are you the owner", pre-fill) - need owner app + backend
verification: flutter analyze No issues found; property_onboarding_test 5 passed

## Change 19 – "For how many months?" has an Other option
Date: 2026-10-27 · Status: built on iPhone for review
What: next to 11 / 12 / 24 / 36 months there is now an **Other** chip. It opens a small sheet with a number box (1 to 120). After saving, the chip shows the number, e.g. "18 months", and stays selected.
```
AGENT RECORD – Change 19
id: CHG-019
date: 2026-10-27
branch: staging (never main)
file: apps/flutter_app/lib/src/features/broker/presentation/onboarding_agreement_screens.dart (_askMonths, Other chip)
verification: flutter analyze No issues found

## Change 20 – More than 11 months: registered agreement notice
Date: 2026-10-27 · Status: built on iPhone for review
What: choosing 12, 24, 36 or an Other number above 11 shows a small sheet: "Registered agreement needed – an agreement for more than 11 months must be registered. We cannot make that in this app yet." Buttons: **Use 11 months** (sets 11) or **Close** (keeps the earlier choice). Registered agreements are out of scope for now.
```
AGENT RECORD – Change 20
id: CHG-020
date: 2026-10-27
branch: staging (never main)
file: onboarding_agreement_screens.dart (_pickMonths; used by chips and Other)
rule: duration > 11 months => cannot be selected; registered agreement not supported yet
verification: flutter analyze No issues found

## Change 21 – "We know this owner": complete both paths
Date: 2026-10-27 · Status: built on iPhone for review
What: 
- **Same owner, new house**: keeps the saved name and contact and COPIES the ID proofs from the earlier request: Aadhaar, phone, email (ticked, with the old values). House papers (address, tenant agreement, rent and deposit, bank, key holder) are asked again because they belong to the new house. A new house request is created.
- **No, a new owner**: goes on to the next step with what was typed. NOTHING is copied except the phone or email just typed (ticked). Aadhaar and the rest are asked fresh.
- Closing the sheet keeps you on the page.
```
AGENT RECORD – Change 21
id: CHG-021
date: 2026-10-27
branch: staging (never main)
files: data/property_onboarding.dart (create(carryFrom) copies approved aadhaar/phone/email), presentation/onboarding_start_screens.dart (_carryFrom set on same owner, cleared otherwise; new owner no longer returns to the form), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test 6 passed

## Change 22 – House with more than one owner: a tab for each owner
Date: 2026-10-27 · Status: built on iPhone for review
What: when the broker picks 2 or more owners, the house page ("Setting up") shows a **tab for each owner** (Owner 1 · Ravi, Owner 2 · Sita). Each tab shows that owner's own status (Done / 1 needs you / Waiting), own papers, own reminder, own contact. With one owner the page is exactly as before.
- **Owner 1 tab** = Aadhaar, phone, email AND the house papers (address, tenant agreement, rent and deposit, bank, key holder). House papers are asked once, from the main owner.
- **Other owner tabs** = Aadhaar, phone, email only. A row "House papers come from Ravi" jumps back to Owner 1.
- Top banner sums up everyone: "Needs you: Ravi (2), Sita (1)" / "1 of 2 owners done. Waiting for Sita" / "All papers from all owners are approved".
- **Continue** appears only when every owner's papers and the house papers are approved.
- Each owner is asked in their own way (email or WhatsApp). Their typed contact is ticked at the start. If an extra owner has the same phone/email as someone from an earlier house, their approved ID proofs are kept.
Edge cases built:
1. Same person twice (same name, phone or email) is blocked in the start flow, in "Add owner", and in "Change contact".
2. "+ Add owner" chip (papers stage, up to 10 owners): asks the new owner for papers.
3. "Remove X from this house" for other owners (with a confirm). The main owner cannot be removed (use Stop this request). If the removed owner was the last one waiting, Continue appears.
4. Not replying: remind (2 hour wait counted per owner), call, change contact are per owner.
5. Ask again / paper pages open for the right owner (`?o=N`); if that owner was removed meanwhile, a plain "owner was removed" page shows.
6. Questions stage lists every owner as approved.
7. Signing: every owner must sign. Rows per owner, banner "1 of 2 owners have signed". The house becomes Ready only when the broker and all owners have signed.
8. Home "Continue" panel names the owner whose paper needs you. Older saved requests (other owners stored as text) still open.
Not built (needs more thought): making Owner 2 the main owner if Owner 1 is unreachable; adding owners after the papers stage; changes on the draft asked by a specific owner (still shown as "the owners").
```
AGENT RECORD – Change 22
id: CHG-022
date: 2026-10-27
branch: staging (never main)
files: data/property_onboarding.dart (CoOwner model with own papers/signed/lastAskedAt; PaperKeys.personal; owner-aware getters; store.addOwner/removeOwner; create(coOwners) keeps known proofs; test helpers per owner; old otherOwners strings migrate), presentation/onboarding_house_screens.dart (_ManyOwnersPapers tabs, _AddOwnerSheet, per-owner reminder/contact/paper/ask screens, signing rows), presentation/onboarding_start_screens.dart (CoOwner objects, duplicate-owner checks), presentation/onboarding_agreement_screens.dart (all owners sign), core/routing/app_router.dart (?o= owner on paper and ask routes), test/property_onboarding_test.dart
rule: house papers come only from owner index 0; allPapersDone and allOwnersSigned require every owner
verification: flutter analyze No issues found; property_onboarding_test 9 passed

## Change 23 – "Documents" wording, read the full agreement, call our team
Date: 2026-10-27 · Status: built on iPhone for review
What:
- **Words:** the first stage is now called **Documents** (was Papers). Every "papers/paper" the broker sees is now "documents/document" (the stamp paper stays "stamp paper"). The line on "Making your agreement" now reads "We are writing it using the documents from the owner and what you told us."
- **Read the full agreement:** in the agreement stage (questions, making the agreement, review) a soft-blue button **Read the full agreement** sits as the second button, under the main one. It uses the same look as "Read full agreement" in the rent agreement review. It opens a **Full agreement** page between the **owner(s) and the broker**: who signs, the details in yellow cards (green + "Changed" when changed after the first draft), and 8 plain-word clauses. Before the final draft exists it shows how the agreement will read, and anything not decided yet says "Not decided yet".
- **Who is the broker:** the name of the registered broker who is logged in (our own team or an outside broker). If no name is available it says "You (the broker)".
- **Call our agreement team:** a call button next to **Cancel agreement** (review), and on "Making your agreement" and the questions screen. It calls the company number already used in the app (+91 80885 16875).
Not built: the real legal text (the clauses are plain-word template wording, our team confirms the legal words); a broker company name from a registered profile (only the logged-in name is used); a separate number for the agreement team.
```
AGENT RECORD – Change 23
id: CHG-023
date: 2026-10-27
branch: staging (never main)
files: presentation/onboarding_widgets.dart (OnbReadFullButton, stage name Documents), presentation/onboarding_house_screens.dart (_footer inserts read-full as 2nd button in questions/preparing/review; _callTeamButton; wording), presentation/onboarding_agreement_screens.dart (OwnerAgreementScreen, _brokerName from FirebaseAuth displayName), presentation/onboarding_start_screens.dart + data/property_onboarding.dart (wording), core/routing/app_router.dart (route /broker/onboarding/:id/agreement), test/property_onboarding_test.dart
rule: only string literals were renamed; code names (papers, PaperKeys, routes) unchanged
verification: flutter analyze No issues found; property_onboarding_test 10 passed
```

## Change 24 – More than one owner: back to the earlier page, with browser-style tabs
Date: 2026-10-27 · Status: built on iPhone for review
What: the multi-owner Documents page goes back to the same layout as the one-owner page (banner, list of documents, "not replying?", Stop this request). On top there are **tabs like a desktop browser**: "Owner 1 · CTC", "Owner 2 · Sita" and a **+** to add an owner. The open tab joins the page; a small icon on each tab shows done, needs you or waiting. The banner now belongs to the open tab only ("Asked just now. Waiting for Sita."). Removed: the summary banner for everyone, the owner card, the big tab cards.
```
AGENT RECORD – Change 24
id: CHG-024
date: 2026-10-27
branch: staging (never main)
file: presentation/onboarding_house_screens.dart (_ManyOwnersPapers: _tab as browser tab using outer/inner box, no summary banner, no owner card), test/property_onboarding_test.dart
note: Flutter cannot paint borderRadius with a non-uniform Border, so the tab is an outer coloured box with an inner box
verification: flutter analyze No issues found; property_onboarding_test 10 passed
```

## Change 25 – "What is your fee?": No fee, and Decide on every deal
Date: 2026-10-28 · Status: built on iPhone for review
What: two more options under Days of rent / Percent / Fixed / One time: **No fee** ("We do not charge the owner") and **Decide on every deal** ("Ask me later, deal by deal"). Picking either needs no number and skips the next question (how the owner pays), going straight to "When does it start?". Back from there returns to the fee question. The check page, key points, and the full agreement show "No fee" or "Decided on every deal"; the "how owner pays" lines are hidden. Clause 3 of the full agreement says the broker charges no fee, or that the fee is agreed for every deal in writing before that deal starts.
```
AGENT RECORD – Change 25
id: CHG-025
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (AgreementAnswers feeType none/later, feeHasNoAmount, feeSummary, payWayText), presentation/onboarding_agreement_screens.dart (_feeTypes, _next skips pay-way step, back, check page, keyPoints, clause 3), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test passed
```

## Change 26 – Fee number box opens under the option you picked
Date: 2026-10-28 · Status: built on iPhone for review
What: on "What is your fee?", the box for the number (days, percent, rupees) now opens **right under the option you tap**, with a short slide. The picked option stays where it is and the options below move down. "No fee" and "Decide on every deal" open no box. Before, the box was at the very end of the list.
```
AGENT RECORD – Change 26
id: CHG-026
date: 2026-10-28
branch: staging (never main)
files: presentation/onboarding_agreement_screens.dart (fee step: field inside the option loop with AnimatedSize), test/property_onboarding_test.dart
rule (design system): when an option needs an entry field, the field opens directly under that option
verification: flutter analyze No issues found; property_onboarding_test 11 passed
```

## Change 27 – Fee options in three groups, and days of rent every month
Date: 2026-10-28 · Status: built on iPhone for review
What: "What is your fee?" now has three groups with small headings.
- **Paid one time:** Days of rent, one time (example 15 days, once) · Fixed amount, one time.
- **Paid every month:** **Days of rent, every month** (new, example 3 days each month) · Percent of rent · Fixed amount.
- **No fee now:** No fee · Decide on every deal.
The new option asks "How many days of rent?" (up to 30) and shows the money each month, e.g. "3 days of rent every month (₹ 3000 each month)". It works like the other options: the box opens under it, and the next question (how the owner pays) is asked as before.
```
AGENT RECORD – Change 27
id: CHG-027
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (feeType daysMonthly in feeSummary), presentation/onboarding_agreement_screens.dart (_feeGroups with headings, validation max 30 days), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test passed
```

## Change 28 – Agreement stage start: one button only
Date: 2026-10-28 · Status: built on iPhone for review
What: on the page shown after all documents are approved, the bottom now has **one button: "Next: collaboration details"** (opens the questions about fee, start date and so on). Removed here: "Read the full agreement" and "Skip agreement". "Read the full agreement" is still on the "Making your agreement" and review pages. Because "Skip agreement" is gone from this page, the only way to skip the agreement is no longer offered (the "Make the agreement now" option for houses skipped earlier stays).
```
AGENT RECORD – Change 28
id: CHG-028
date: 2026-10-28
branch: staging (never main)
files: presentation/onboarding_house_screens.dart (_footerCore questions, _footer no longer adds read-full for questions), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test passed
```

## Change 29 – "How does the owner pay you?" follows the fee you chose
Date: 2026-10-28 · Status: built on iPhone for review
What: the words say **deduct** now, and the options depend on the fee from the screen before. All money moves on our app (safer), so:
- **Fee paid one time** (days of rent, fixed amount): option 1 is **"We deduct it from the first month's rent"** (picked by default). "Owner pays you directly" and "Owner pays once, at signing" are shown greyed out with "Not available now. Payments stay on our app, it is safer." They cannot be tapped.
- **Fee paid every month** (days of rent, percent, fixed): **"We deduct it from every month's rent"** and **"Owner pays you directly"**. The signing option is gone.
- No fee / decide on every deal: this question is still skipped.
The check page, key points and full agreement use the same words.
```
AGENT RECORD – Change 29
id: CHG-029
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (feeIsOneTime, payWayText by fee kind), presentation/onboarding_agreement_screens.dart (_payWays by fee kind with canPick, default cut for one time), test/property_onboarding_test.dart
rule: one-time fee => only deduct can be picked; monthly => deduct or direct; 'signing' kept only so old saves still read
verification: flutter analyze No issues found; property_onboarding_test passed
```

## Change 30 – The owner agreement now reads and edits like the rent agreement
Date: 2026-10-28 · Status: built on iPhone for review
What: "Read the full agreement" now uses the same flow as the rent agreement review, this time between the **owner and the broker** (the broker is you, or our company when it is us).
- **Your agreement** (paper page): title, "Draft N", a line "Yellow = details you added" (and "Green = just changed" once something changed). Names, address, fee, how it is paid, rent, deposit, start date and months are highlighted. A gap shows grey dots. Notes appear as clause 9 when there are notes.
- **Edit** (while the agreement is being made, or in review): opens **What to change?** with *Your fee*, *Start date and length*, *Other notes*. Each opens a pre-filled screen with a yellow **"Editing agreement · Cancel"** strip and the button **Save and see agreement**. A short toast says what changed.
- **Edge cases from the rent flow:** leaving with unsaved changes asks "Leave without saving?"; empty or wrong fee shows a red message and "Fix the red box to save"; nothing changed shows "Nothing changed yet" and the button becomes "Back to agreement"; changing a monthly fee to a one-time fee while the owner was set to pay directly asks "Change how the owner pays too?"; after the draft is sent, any change asks "Everyone must say yes again" and makes a new draft (Draft 2, 3...) that the owner must approve again.
- **N changes · See all:** lists what changed (old text struck through, new text below) with **Undo** for each part. Changing a part back to how it was in the first draft removes it from the list.
- **Send:** "Send to Ravi" (or "Send to these 2 people?" with every owner shown) asks first, then shows **Agreement sent!** with what happens next. The same confirm is used by the button on the house page.
- Not built: download icon (nothing to download yet), owners/rent/deposit editing here (they come from the owner's documents, change them on the house page), the "check everything" card list with Change links, sending per person by WhatsApp or email.
Needs the backend later: really sending the draft, and the owner saying yes or asking a change.
```
AGENT RECORD – Change 30
id: CHG-030
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (AgreementEdit, edits[], AgreementAnswers groups/groupText/withGroup/sameGroup, store changeAgreementPart/undoAgreementPart/_newDraftIfSent), presentation/onboarding_agreement_screens.dart (OwnerAgreementScreen rewritten as paper reader, AgreementEditScreen via _QuestionsBody(part:), AgreementSentScreen, confirmSendDraft/sendDraftWithConfirm/confirmNewDraft), presentation/onboarding_house_screens.dart (Send uses confirm), presentation/onboarding_widgets.dart (OnbPage.topBanner), core/routing/app_router.dart (routes edit?part=, sent), test/property_onboarding_test.dart
source design: v2 canvas page "06 Broker Review, edit and send": RV2, RV3, RV5, EA1, EA2, EA3, EA4, EA5, EA6, EA7, EA12, EA15
rule: edits only tracked while phase=review; one change row per part (fee/dates/notes); after draftSent a change bumps draftNo and clears ownerAgreedFinal
verification: flutter analyze No issues found; property_onboarding_test 18 passed
```

## Change 31 – Which agreement template to use (rules only)
Date: 2026-10-28 · Status: not on the phone yet (no screen changed)
What: you shared 4 template agreements (percent every month · 3 days every month · 15 days once a year · NRI) and 2 Google Drive links. The app now knows **which template fits**: percent → monthly percent; days every month → monthly days (needs rent on our app); days one time → yearly 15 days; NRI owner → NRI template; other broker, no fee, decide each deal, fixed amounts → "our team will pick". It also knows the Drive file ids of the two linked templates. Nothing is fetched yet and no screen shows it: fetching private Google Docs needs the backend (see docs/AGREEMENT-TEMPLATES.md, which also lists placeholders, gaps in the docs and open questions).
```
AGENT RECORD – Change 31
id: CHG-031
date: 2026-10-28
branch: staging (never main)
files: data/agreement_templates.dart (new), test/property_onboarding_test.dart, docs/AGREEMENT-TEMPLATES.md (new)
rule: template text is always fetched from Drive at agreement time, never copied into the app
verification: flutter analyze No issues found; property_onboarding_test 19 passed
```

## Change 32 – Percent template link added
Date: 2026-10-28 · Status: not on the phone yet (no screen changed)
What: you shared the Drive link for the **percent of rent** template. The app now knows its file. It is a Word file in Drive (not a Google Doc), so it will be read a different way later. It is also a filled agreement of one real owner (9.1%, Aug 2025 dates), so it needs placeholders before use. The 3-days template link is still missing.
```
AGENT RECORD – Change 32
id: CHG-032
date: 2026-10-28
branch: staging (never main)
files: data/agreement_templates.dart (monthlyPercent.driveDocId, isWordFile, exportUrl for Word files), test/property_onboarding_test.dart, docs/AGREEMENT-TEMPLATES.md
verification: flutter analyze No issues found; property_onboarding_test 19 passed
```

## Change 33 – Blank copies of the 4 agreement templates kept in the repo
Date: 2026-10-28 · Status: not on the phone yet (documents only)
What: the Drive links could not be shared as links, so copies are kept instead. Each was cleaned of personal details (names, addresses, PAN, bank, phone, email, old dates and fee numbers) and the gaps are written as `[PLACEHOLDERS]`. They sit in `docs/agreement-templates/`. The "fetch from Drive each time" plan stays for later. Until then these copies are the source, and they change only when Aman asks.
```
AGENT RECORD – Change 33
id: CHG-033
date: 2026-10-28
branch: staging (never main)
files: docs/agreement-templates/{README,monthly_percent,monthly_days_3days,yearly_15days,nri_hybrid}.md, docs/AGREEMENT-TEMPLATES.md
rule: copies are replaced only on Aman's request; personal details never stored in templates
verification: grep for old names, PAN, bank, phone, email, years returned nothing
```

## Change 34 – The agreement now uses the real template, filled with your inputs
Date: 2026-10-28 · Status: on the phone after the next build
What: "Your agreement" (and the page you send to the owner) no longer shows the short plain-words page for fees we have a template for. It shows the **real agreement words** from the right template, with your inputs filled in:
- **Yellow** = told by you (owners' names, house address, fee, start date, months, owner email, today's date as the signing date, notes).
- **Green** = just changed. **Grey** = still empty; shown with its label such as [FATHER’S / SPOUSE’S NAME]. A bar at the top says "N details are still empty" and lists them.
- Several owners: every owner gets their own line and signature name. Notes you add appear as "ADDITIONAL TERMS" before the signing page.
- Fee wording follows your numbers (percent, or any number of days; the 3-days template changes "ten percent (10%)" for you). Months from your answer replace "one (1) year" for the first term (12 months keeps "one (1) year"); end date is worked out.
- Which template: percent → percent template; days every month → 3-days template; days one time → 15-days template. Assumes TrustKeyper is the broker and the owner is not an NRI (nothing asks that yet, so the NRI template is not picked). Fixed amount, no fee, decide each deal still show the plain-words page with a note.
- Template files are now bundled in the app (assets/agreements) as copies, not fetched from Drive. Edit them only when asked.
Not yet asked, so grey: Mr/Ms, relation and father's/spouse's name, age, owner's own address, property description and area, fixtures, owner bank, switch-deadline date (15-days).
```
AGENT RECORD – Change 34
id: CHG-034
date: 2026-10-28
branch: staging (never main)
files: data/agreement_filler.dart (new), presentation/agreement_paper.dart (new), data/agreement_templates.dart (fileName), presentation/onboarding_agreement_screens.dart (_body, legend), assets/agreements/*.md (moved from docs, 15-days owner lines split per owner, fixtures list blanked), pubspec.yaml (assets), test/agreement_filler_test.dart (new), test/property_onboarding_test.dart
rule: fill only from user inputs; unknown = grey gap; template words never edited by code except term/fee-days phrases listed in docs/agreement-templates/README.md
verification: flutter analyze No issues found; agreement_filler_test + property_onboarding_test 24 passed
```

## Change 35 – Agreement ready, send for signing, sent, home notices
Date: 2026-10-28 · Status: on the phone after the next build
What changed, in the order the broker sees it:
1. **Making your agreement:** no "Read the full agreement" button any more (it is not written yet).
2. **Agreement ready:** the spinner becomes a **green tick** with "Your agreement is ready. Read it once. Then send it for signing." One button: **Next**. The home page shows a green notice **"Agreement is ready · house · Review it"**.
3. **After Next:** one main button **Send for signing**. Under it two buttons: **Read full agreement** and **Read only key points**. Changes and Versions moved to a small **More** list (the "Draft 1" row only shows after sending).
4. **Send for signing:** the confirm sheet says "Send to Ravi for signing?" and the button "Yes, send for signing". The reader page button is also "Send for signing".
5. **Agreement sent:** tick screen "Agreement sent" with what happens next. Main button **Go to home** (was "Go to this house"); second button "See the agreement".
6. **Home:** an amber notice **"Under review by {owner} · house · Agreement sent for signing"** stays on top until the owner says yes. The Continue row also says "Agreement under review".
```
AGENT RECORD – Change 35
id: CHG-035
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (readyAck, agreementJustReady, underOwnerReview, homeTitle/homeSubtitle), presentation/onboarding_house_screens.dart (_agreementReady, footer, More), presentation/onboarding_agreement_screens.dart (confirm texts, AgreementSentScreen), presentation/broker_draft_cards.dart (_AgreementNotice), test/property_onboarding_test.dart
rule: readyAck defaults true for old saves; only testDraftReady sets it false
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 26 passed
```

## Change 36 – Status first, Make changes, Draft 2, 3, 4...
Date: 2026-10-28 · Status: on the phone after the next build
- **Draft / Changes / Versions card removed from the top.** They are now small grey links at the very end of the page under "More" (Key points · Changes · Versions · Call our agreement team · Cancel agreement).
- **After you send:** the page shows **"Draft N status"** first: **Sent** (when) → **Opened** (Yes / Not yet) → **Answer** (Waiting / asked a change / agreed).
- **Make changes** button (until the owner signs): opens "What to change?" (fee, start date and length, notes). Saving makes the **next draft** (Draft 2, then 3, 4...). It is **not** sent by itself: the page says "Draft 2 has your changes. Read it, then send it for signing." and **Send for signing** sends it. Changes made before sending stay in the same unsent draft (no extra numbers). Every send of a new version is the next draft, and the owner must say yes again.
- After you send, the green "just changed" marks start fresh from that draft.
```
AGENT RECORD – Change 36
id: CHG-036
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (_newDraftIfSent: draftSent=false, draftNo+1), presentation/onboarding_house_screens.dart (_review rewritten, _moreLinks, Make changes in footer), presentation/onboarding_agreement_screens.dart (showWhatToChange public, confirmNewDraft text, send clears edits), test/property_onboarding_test.dart
rule: a change after sending makes draftNo+1 and draftSent=false; send sets draftSent=true and clears edits
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 27 passed
```

## Change 37 – Email / WhatsApp: box only after you pick, cursor jumps in, WhatsApp logo
Date: 2026-10-28 · Status: on the phone after the next build
- **Owner details** and **Add another owner**: nothing is picked at first and there is no contact box. Tap **Email · best** or **WhatsApp** and the box appears with the cursor already in it, so the keypad opens by itself: letters with @ for email, numbers for WhatsApp. Switching between the two moves the cursor to the new box.
- **Add another owner** no longer starts with Email already picked. If you press the button without picking one, it says "Pick one".
- The WhatsApp button now shows the **WhatsApp logo** (green) instead of a chat bubble. One shared button is used in both places.
```
AGENT RECORD – Change 37
id: CHG-037
date: 2026-10-28
branch: staging (never main)
files: presentation/onboarding_widgets.dart (OnbChannelChip, OnbTextField.focusNode), presentation/onboarding_start_screens.dart (_pickChannel, focus nodes, old _ChannelChip removed), presentation/onboarding_house_screens.dart (_AddOwnerSheet channel nullable, box after pick, focus), assets/design/whatsapp.svg (Simple Icons, CC0, fill #25D366), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 28 passed
```

## Change 38 – Don't wait for the owner: add collaboration details while papers come
Date: 2026-10-28 · Status: on the phone after the next build
- **Documents stage, still waiting:** new main button **Add collaboration details** with the line "{owner} can take their time. You can go on." It opens the same questions (What is your fee? → how the owner pays → start date → anything else → check).
- The last button there says **Save details** (not "Make the agreement") while documents are still coming. Saving keeps the house in Documents, shows "Saved. We make the agreement when {owner} sends the documents." and a green **Collaboration details · Saved** row on the house page (tap to change). The footer then offers **Change collaboration details**.
- **When all documents are approved:** if details are already saved, the button is **Make the agreement** and goes straight to making it (no questions again). If not, it is **Continue** as before.
```
AGENT RECORD – Change 38
id: CHG-038
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (hasAgreementDetails), presentation/onboarding_house_screens.dart (papers footer, _detailsSaved), presentation/onboarding_agreement_screens.dart (_send keeps papers phase, Save details label), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 29 passed
```

## Change 39 – Details saved, still waiting for the owner: main button "Go to home"
Date: 2026-10-28 · Status: on the phone after the next build
- On the house page, after the collaboration details are saved and the owner is still sending documents, the bottom button is now **Go to home**. The "Change collaboration details" button is removed; change them from the green **Collaboration details · Saved** row on the page.
```
AGENT RECORD – Change 39
id: CHG-039
date: 2026-10-28
branch: staging (never main)
files: presentation/onboarding_house_screens.dart (papers footer when hasAgreementDetails), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 29 passed
```

## Change 40 – Send for signing rebuilt from the canvas (page 06: RV3–RV6, home HM1)
Date: 2026-10-28 · Status: on the phone after the next build
The journey after "Send for signing" now follows the artboard:
1. **Confirm (RV3):** "Send to Ravi for signing?" with every owner, plus a line saying who signs last: "TrustKeyper signs last, after the owners." (or "You sign last").
2. **Send to each owner (RV4) – new screen:** "Send on (you can pick both)" ticks for **WhatsApp** (logo) and **Email**. One card per owner: name · Owner N, what we have for them (WhatsApp / Email, or a warning "No WhatsApp number" / "No email"), and **Send to Ravi**. After sending: green **Sent** pill and "On email · just now". The bottom says "1 owner not sent yet" and the button changes from **Send to everyone** to **Done**. A **Signs at the end** card shows the manager: **TrustKeyper · Manager** or **You · Broker**, with **Change**.
3. **Agreement sent (RV5):** green tick, "Draft 1 sent!", and a joined timeline: Sent → They read it (Now) → They say yes → Everyone signs ("Ravi and TrustKeyper"). Buttons: **Go to home** and **See who replied**.
4. **Who replied (RV6) on the house page:** Rent · Starts · Your fee strip, **Who said yes 1 of 2** bar, one row per owner (Said yes / Seen, no reply / Not opened / Asked a change) with **Remind** (or **See** for a change), and the manager row "Signs last". Bottom: **Remind all 2** (soft green), Read full agreement, Make changes.
5. **Home (HM1):** the amber notice now says "1 of 2 said yes".
6. **Signing:** the manager row says **TrustKeyper · Signs for the company** or **You · Your turn**. "Sign now" shows only when you sign; when TrustKeyper signs, the test button "TrustKeyper signs" finishes it.
Edge cases covered: owner with no WhatsApp number or no email (warning, Send off for that owner until the other tick is on), both ticks off ("Pick WhatsApp or email above."), send to some then Done, leaving after sending to some ("Leave this page?" → marks as sent), remind once an hour ("Reminded · 5 min ago"), owner asks a change (row says so, "See"), all say yes (Lock and continue), a change after sending makes the next draft and clears every reply, more than one owner, old saves (shown as "Not opened"). Not possible yet without the backend: real sending, delivery failures, "not on WhatsApp", email bounces, copy link.
```
AGENT RECORD – Change 40
id: CHG-040
date: 2026-10-28
branch: staging (never main)
files: data/property_onboarding.dart (OwnerReply, replies[], signsAs, replyAt/withReply/yesCount/sentCount/trustkeyperSigns/ownerPhoneAt/ownerEmailAt, store sendDraftTo/finishSending/remindOwner/setSignsAs/testOwnerOpens/testOwnerSaysYes/testManagerSigns; _newDraftIfSent clears replies), presentation/send_for_signing_screens.dart (new: SendToEachScreen, AgreementSentScreen moved here, SignTimeline, WhoReplied, ManagerSignRow, pickWhoSigns), presentation/onboarding_agreement_screens.dart (confirm sheet scrolls + manager line, send goes to /send), presentation/onboarding_house_screens.dart (review uses WhoReplied, Remind all, signing manager row, test buttons), presentation/broker_draft_cards.dart (notice progress), presentation/onboarding_widgets.dart (OnbPill label ellipsis), core/routing/app_router.dart (route send), test/property_onboarding_test.dart
source design: v2 canvas page 06 RV3, RV4, RV5, RV6; A2; HM1; ES1/ES5 for "everyone signs"
rule: signsAs defaults to 'trustkeyper' (templates name Paravent); 'me' = broker signs
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 31 passed; full suite 39 failures, the same 39 as before this change (old golden/layout tests)
```

## Change 41 – One "waiting" spinner everywhere
Date: 2026-10-29 · Status: on the phone after the next build
Wherever we wait for someone (a document, an owner's reply, a signature, our team), a small spinning ring now shows instead of a still clock:
- **Pills** that say Waiting, Checking, Not opened, Seen, no reply (house page documents, owner tabs, signing rows, who replied).
- **Banners** with the clock ("Asked just now. Waiting for Chevy.", "We are reading it…", "Draft 1 sent… waiting").
- **Owner tabs** that are still waiting, the **home notice** "Under review", home **Continue** rows that say "Waiting for…", "…is reviewing it", "We are making the agreement", "Getting stamp paper ready", and the **Waiting** chip on the older document-link screen.
Rule for new screens: use `OnbWaitSpinner` (or a pill/banner with the waiting word or clock icon) for every waiting state. It shows a still clock if the phone is set to reduce motion.
```
AGENT RECORD – Change 41
id: CHG-041
date: 2026-10-29
branch: staging (never main)
files: presentation/onboarding_widgets.dart (OnbWaitSpinner; OnbPill.loading + waitingLabels; OnbBanner clock → spinner), presentation/onboarding_house_screens.dart (owner tab), presentation/broker_draft_cards.dart (notice + Continue rows), document_requests/presentation/broker_document_links.dart (Waiting chip)
rule: spinner is still (clock) under reduce-motion and in flutter tests (FLUTTER_TEST) so pumpAndSettle works
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 31 passed; full suite same 39 old failures as before
```

## Change 42 – "Send for signing" is one sheet: WhatsApp or email
Date: 2026-10-29 · Status: on the phone after the next build
The "Send to Bini for signing?" sheet with the avatar and "Yes, send for signing", and the extra "Send to each owner" page, are gone. Now, like the canvas "Send link?" sheet (SL1):
- Tap **Send for signing** → one sheet: green send icon, **Send to Bini for signing?**, "To Bini · +91 …" (or "To Ravi and Sita"), and two choices: **WhatsApp** (logo, "Best – most people use it") or **Email** (the owner's email). No SMS.
- A line says who signs: "Bini reads it and says yes. TrustKeyper signs last." with **Change**.
- **Send for signing** sends it and goes straight to **Draft 1 sent!** (timeline, Go to home, See who replied). **Cancel** closes the sheet.
- Edge cases: no number for anyone → WhatsApp is greyed "No WhatsApp number"; no email → Email greyed "No email added"; WhatsApp is picked first when there is a number. With several owners, one choice covers all: an owner without that contact gets it the other way, and the sheet says so ("Sita gets it on email (no WhatsApp number).").
```
AGENT RECORD – Change 42
id: CHG-042
date: 2026-10-29
branch: staging (never main)
files: presentation/send_for_signing_screens.dart (pickSendWay sheet, sendWayFor; SendToEachScreen removed), presentation/onboarding_agreement_screens.dart (confirmSendDraft removed; sendDraftWithConfirm = sheet → send to all → /sent), core/routing/app_router.dart (route send removed), test/property_onboarding_test.dart
source design: v2 canvas page 04 SL1 / SL1b / SLE1 ("Send link?" sheet), without SMS
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 32 passed; full suite same 39 old failures as before
```

## Change 43 – Spinner only on the Documents screen (Change 41 narrowed)
Date: 2026-10-29 · Status: on the phone after the next build
As asked, the spinner is no longer used everywhere. It stays only on the house page while documents are coming (Documents stage): the "Asked … Waiting for {owner}" / "has not replied" banner, the **Waiting** pills on each document, and the owner tabs when there are several owners. Everywhere else (who replied, signing, home notice, home Continue rows, the older document-link screen, other banners) is back to the still icons from before Change 41.
Rule now: do **not** add the spinner to new screens unless Aman asks.
```
AGENT RECORD – Change 43
id: CHG-043
date: 2026-10-29
branch: staging (never main)
files: presentation/onboarding_widgets.dart (OnbPill.loading and OnbBanner.loading default false, no auto-detect), presentation/onboarding_house_screens.dart (loading: true on the 4 papers-stage banners and the paper Waiting pills), presentation/broker_draft_cards.dart and document_requests/presentation/broker_document_links.dart (restored to 07a39d8)
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 32 passed
```

## Change 44 – After sending: calmer page, two buttons at the bottom
Date: 2026-10-29 · Status: on the phone after the next build
House page after "Send for signing", while waiting for the owner:
- **Bottom:** only two buttons side by side: **Remind Bini** (secondary, left; "Remind all 2" with several owners; greyed "Reminded" for an hour after reminding) and **Go to home** (primary, right). Read full agreement and Make changes are no longer bottom buttons.
- **Removed:** the "Who said yes 0 of 1" bar and the Rent · Starts · Your fee strip.
- **Who signs** (card): each owner with their status (Not opened / Seen, no reply / Said yes / Asked a change → tap See) and the manager row (TrustKeyper · Manager, "Signs last"). With one owner there is no second Remind in the card (it is at the bottom); with several owners each row has its own Remind.
- **Your agreement** (card of tappable rows): **Read full agreement** ("Draft 1 · ₹32,000 rent · 89 days, once") and **Make changes** ("Makes Draft 2. You send it again.").
- **More** (card of tappable rows with icons and arrows, was grey text links): Key points, Changes, Versions, Call our agreement team. **Cancel agreement** in red below it. The same More card is used on the other agreement states too.
- When all owners say yes, the bottom shows only **Lock and continue** (Make changes is on the page).
```
AGENT RECORD – Change 44
id: CHG-044
date: 2026-10-29
branch: staging (never main)
files: presentation/onboarding_house_screens.dart (_review sent: Who signs / Your agreement / More sections, _sectionLabel, _moreLinks as card rows, footer Row Remind+Go to home, _RemindAllButton removed, no read-full button in footer once sent), presentation/send_for_signing_screens.dart (WhoReplied: no fact strip, no progress bar, per-row Remind only with several owners), test/property_onboarding_test.dart
verification: flutter analyze No issues found; property_onboarding_test + agreement_filler_test 32 passed; full suite same 39 old failures as before
```

## Change 45 – Add new property: name first, then "how do you want to add details?"
Date: 2026-10-29 · Status: on the phone after the next build
Rent agreement · Step 1 · **Add new property** now goes:
1. **Name the property** (new): one box "Property name" (e.g. "Flat 402, Madhapur"), required, "Only you see this name. You can change it later." Empty → "Type a name for the property".
2. **How do you want to add the details?** (new): three choices. **Add details myself** is first, bigger, blue icon, "Best" tag and picked by default. Under "Or let us read a paper": **Upload sale deed** and **Upload old rent agreement**.
   - Reading those papers needs the backend, so picking one and tapping Next shows "Reading a sale deed is coming soon. For now, add the details yourself." with **Add details myself** (or Go back). Nothing is uploaded yet.
3. Then the usual steps: address and size (the box is now "Full address (optional)"), rooms, things in the house, check.
- The name is saved with the property and shown everywhere the property is listed (search also finds it by name). Editing a saved property starts at the name and skips the "how" question.
```
AGENT RECORD – Change 45
id: CHG-045
date: 2026-10-29
branch: staging (never main)
files: features/broker/data/broker_property_repository.dart (BrokerProperty.name, toMap 'name', displayName prefers name), features/broker/presentation/broker_property_screen.dart (stages renumbered: 0 picker · 1 name · 2 how · 3 address · 4 rooms · 5 things · 6 check; _nameField, _howToAdd, _uploadNotReady; back from 3 when editing → 1), test/broker_property_test.dart
note: Firestore rules for properties have no field allowlist, so 'name' saves without a rules change
verification: flutter analyze No issues found; broker_property_test 5 passed; full suite same 39 old failures as before
```

## Change 46 – New `website/` folder: trustkeyper.com website + its backend
Date: 2026-11-01 · Status: code complete; not deployed
Adds the rebuilt public website and its enquiry backend in a new top-level folder. Nothing in the app, `functions/` or root Firebase config changed.
- `website/site/`: the website source and build script (homeowner, property agent with EN/HI/TE, builders, contact and legal pages; WhatsApp button; verify-first enquiry form).
- `website/api/`: Dart backend for Cloud Run: `/api/otp/send`, `/api/otp/verify`, `/api/contact`, using Firestore collections `web_otp`, `web_rate`, `web_leads`.
- `website/docs/DEVELOPER_GUIDE.md`: what was built, the developer's to-do list (MSG91 + DLT, Resend, secrets, deploy, hosting, Firestore TTL/rules), considerations and go-live tests.
```
AGENT RECORD – Change 46
id: CHG-046
date: 2026-11-01
branch: staging (never main)
files: website/** (new folder only)
deploy: none (no CI workflow; backend and site deploys are manual, see website/docs/DEVELOPER_GUIDE.md)
verification: site build.py OK; api dart analyze no issues; dart test 18 passed
```

## Change 47 – Website: phone and tablet layouts
Date: 2026-11-01 · Status: code complete; not deployed
- Header: full menu only at 1200 px and wider; below that the ☰ menu (it was missing between 768 and 1023 px, so tablet visitors could not reach the Property Agents or Builders pages). On tablets Contact Us and Sign Up stay visible.
- Tablet layouts (640–1199 px) for all pages: two- or three-column grids, side-by-side comparison cards, normal-width buttons; headings scale smoothly with screen width.
- Small phones (under 375 px): tighter role pills and OTP boxes.
- Checked 360, 390, 600, 768, 820, 1024 and 1280 px on 7 pages: no sideways scrolling.
```
AGENT RECORD – Change 47
id: CHG-047
date: 2026-11-01
branch: staging (never main)
files: website/site/src/website.css, website/site/src/agent.css, website/site/src/builder.css (appended "Responsive pass" blocks)
verification: playwright scan at 7 widths × 7 pages, scrollWidth == viewport; visual check at 390/768/1024/1280
```

## Change 48 – Website: "Start now" button in How it works
Date: 2026-11-01 · Status: code complete; not deployed
Homeowner page, How it works, step 1 ("Tell us about your home") now has a small green **Start now →** button that scrolls to the enquiry form (`#get-started`). All screen sizes.
```
AGENT RECORD – Change 48
id: CHG-048
date: 2026-11-01
branch: staging (never main)
files: website/site/src/index.html (.tkh-start link in first .tkh-steps item), website/site/src/website.css (.tkh-start styles)
verification: checked at 390/768/1280 px; click lands on form heading; no sideways scroll
```

## Change 49 – Website: enquiry form fixed on phones and tablets
Date: 2026-11-01 · Status: code complete; not deployed
- Bug: below 900 px the form was squeezed into a narrow column (the hidden photo column still took 300 px). The card is now a single full-width column whenever the photo is hidden, on the homepage and Contact Us.
- On phones (≤640 px) the floating WhatsApp button fades away while the form is on screen, so it never covers a field, and returns when the visitor scrolls away.
```
AGENT RECORD – Change 49
id: CHG-049
date: 2026-11-01
branch: staging (never main)
files: website/site/src/website.css (.tkf-wrap single column ≤900px; .tk-wa-away), website/site/src/website.js (IntersectionObserver on .tkf-wrap toggles .tk-wa-away)
verification: form width 272/302/640/445/700 px at 360/390/768/901/1280 viewports; full OTP→submit flow test passed at 1440; OTP popup checked at 390
```

## Change 50 – Website: one FAQ heading instead of label + heading
Date: 2026-11-01 · Status: code complete; not deployed
The FAQ sections showed a small label ("Frequently Asked Questions" / "Questions") above a big heading ("Common questions answered." / "Your questions, answered"). Now there is one big heading only: **Frequently asked questions.** Homeowner page and Property Agent page (EN: Frequently asked questions · HI: अक्सर पूछे जाने वाले सवाल · TE: తరచుగా అడిగే ప్రశ్నలు). All screen sizes.
```
AGENT RECORD – Change 50
id: CHG-050
date: 2026-11-01
branch: staging (never main)
files: website/site/src/index.html (FAQ eyebrow removed, h2 text), website/site/src/__agent_page__/index.html (faq.eyebrow removed), website/site/src/i18n/agent-page.json (faq.title EN/HI/TE, faq.eyebrow key removed)
verification: checked at 390 and 1280 px
```

## Change 51 – Website: Ghanalaxmi T. testimonial updated
Date: 2026-11-01 · Status: code complete; not deployed
Homeowner page, Owner stories, third card: location now "Owner, ASBL Spectra"; quote now about finding, verifying and onboarding a tenant within 24 hours. Wording drafted for the owner's approval.
```
AGENT RECORD – Change 51
id: CHG-051
date: 2026-11-01
branch: staging (never main)
files: website/site/src/index.html (third .tkh-quote: blockquote text, figcaption small)
verification: checked at 390 and 1280 px
```

## Change 52 – Website: How it works – quieter numbers, compact phone layout
Date: 2026-11-01 · Status: code complete; not deployed
- All sizes: the 1/2/3 badges are now white with a soft shadow and navy number (the green fill looked like a button).
- Phones only (under 640 px, as requested): number sits to the left of the step title and text, cards are tighter, and the Start now button lines up under the text. Tablet and desktop keep the 3-card row.
```
AGENT RECORD – Change 52
id: CHG-052
date: 2026-11-01
branch: staging (never main)
files: website/site/src/website.css (.tkh-num restyle; @media (max-width:639px) grid layout for .tkh-steps li)
verification: checked at 360/390/768/1280 px; no sideways scroll
```

## Change 53 – Website: property tax card toned down
Date: 2026-11-01 · Status: code complete; not deployed
Homeowner page, All services: the "Property tax, paid on time" card was dark navy and stood out too much. It now matches the other cards (light, dark text) with a faint green tint and thin green outline, plus the existing NEW tag. All screen sizes.
```
AGENT RECORD – Change 53
id: CHG-053
date: 2026-11-01
branch: staging (never main)
files: website/site/src/website.css (.tkh-services .tkh-wide restyle)
verification: checked at 390 and 1280 px
```

## Change 54 – Website: removed "Register your property" button under How it works
Date: 2026-11-01 · Status: code complete; not deployed
The dark "Register your property" button below the three steps is removed on all screen sizes. Step 1's "Start now" button already leads to the enquiry form.
```
AGENT RECORD – Change 54
id: CHG-054
date: 2026-11-01
branch: staging (never main)
files: website/site/src/index.html (.tkh-cta block in #how-it-works removed)
verification: checked at 390 and 1280 px
```

## Change 55 – Website: phone-only hero cleanup; FAQs start collapsed
Date: 2026-11-01 · Status: code complete; not deployed
Homepage hero, phones only (under 640 px, as requested); tablet and desktop unchanged:
- Darker shade over the top of the photo so the text is readable; the house shows clearly below.
- Shorter text: "Tenants, rent and repairs, handled by one local team." Button reads **Register now**. The "No upfront commitment…" line is hidden.
- Manager photo hidden; Property Status card shrunk to a small card (2 rows) at the bottom right, so the house photo is visible.
All sizes: every FAQ (homepage, Property Agent page) now starts collapsed; tapping a question opens it.
```
AGENT RECORD – Change 55
id: CHG-055
date: 2026-11-01
branch: staging (never main)
files: website/site/src/index.html (.tkh-hero-m/.tkh-hero-d text variants, .tkh-hero-visual, .tkh-hero-shade; FAQ aria-expanded=false + hidden panels), website/site/src/website.css (phone hero block), website/site/build.py (agent FAQ: first item no longer open)
verification: hero checked at 360/390/768/1280 px; FAQ: 0 panels open at load on both pages, click opens one
```

## Change 56 – Website: hero button short and compact
Date: 2026-11-01 · Status: code complete; not deployed
Homepage hero button now reads **Register now →** on all sizes (was "Register and we'll get back to you soon" on tablet/desktop). Compact (50 px tall, auto width), semibold label, soft drop shadow so it reads as a button, gentle lift and arrow nudge on hover.
```
AGENT RECORD – Change 56
id: CHG-056
date: 2026-11-01
branch: staging (never main)
files: website/site/src/index.html (hero CTA label, .tkh-hero-btn class), website/site/src/website.css (.tkh-hero-btn)
verification: checked at 390/768/1280 px
```

## Change 57 – Backend handoff document for the Onboard property journey
Date: 2026-11-02 · Status: document only (no app change)
New `docs/BACKEND-HANDOFF-property-onboarding.md` for the backend developer: how to run and test, every app change 1–45 in one table, what is real vs pretend (TEST ONLY buttons), the state machine, the full data model, backend tasks A–I with "done when", the app methods to replace with backend calls, open decisions, and a file map.
```
AGENT RECORD – Change 57
id: CHG-057
date: 2026-11-02
branch: staging (never main)
files: docs/BACKEND-HANDOFF-property-onboarding.md (new), docs/CHANGELOG-staging.md
verification: document only; facts checked against property_onboarding.dart, agreement_templates.dart, app_router.dart and the test suite (39 old failures, unchanged)
```

## Change 58 – TrustKeeper 2: broker launch app (properties, one-tap share, paid visits)
Date: 2026-11-02 · Status: code complete; test build only (data on phone, test payment)
A separate small app for brokers (`lib/main_tk2.dart`). Home shows properties as clean cards, with one example property until the broker adds their own. Add property reuses the existing house screens, then asks rent, deposit, move-in date, visit fee (₹100/150/200) and photos. Share sends the details to WhatsApp in one tap. Customer view shows what the customer sees: book a day and time, pay the visit fee (held), get a visit code. Visits tab: fee held until the broker types the customer's code after the visit; cancel or did not come refunds it. Full notes and backend plan: `docs/TRUSTKEEPER2.md`.
Shared screen change: `BrokerPropertyScreen` got `startNew`, `showStepLabel`, `doneLabel` (main app unchanged by default).
```
AGENT RECORD – Change 58
id: CHG-058
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/main_tk2.dart (new), apps/flutter_app/lib/src/tk2/{tk2_app,tk2_store,tk2_widgets,tk2_listing,tk2_customer,tk2_visits}.dart (new), apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (startNew/showStepLabel/doneLabel), apps/flutter_app/test/tk2/tk2_test.dart (new), docs/TRUSTKEEPER2.md (new), docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 5/5 pass (store rules + full welcome→book→paid flow); full suite 39 old failures, same as before this change
install: Mac-only local switch to bundle id com.trustkeyper.tk2 + FLUTTER_TARGET=lib/main_tk2.dart (repo iOS project unchanged)
```

## Change 59 – TrustKeeper 2 reuses the main app's screens; sleek property rows
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
Feedback: the first TK2 build redesigned things that didn't need it. Now TK2 uses the main app's splash, welcome carousel, logo, login look, broker home (header, Namaste, slim tiles, call card) and floating bottom bar as they are. Own animations removed. Home property cards are now compact rows: small photo, "3 BHK · name", rent incl./+ maintenance, sft · furnishing, who can rent · pets · available from, WhatsApp share icon. Rent screen asks maintenance, who can rent and pets.
Shared screen hooks (main app unchanged by default): `SplashScreen.nextRoute`, `ApprovedBrokerNavigation.labels/icons` (`defaultLabels`), `ApprovedBrokerHome.actions/trailing/below/showBankPrompt`, public `HomeTile`/`HomeIcon`.
```
AGENT RECORD – Change 59
id: CHG-059
date: 2026-11-02
branch: staging (never main)
files: lib/src/tk2/{tk2_app,tk2_store,tk2_widgets,tk2_listing,tk2_customer}.dart, lib/src/features/auth/presentation/auth_screens.dart, lib/src/core/widgets/approved_navigation.dart, lib/src/features/broker/presentation/approved_broker_home.dart, test/tk2/tk2_test.dart, test/design_layout_test.dart (defaultLabels), docs/TRUSTKEEPER2.md
verification: flutter analyze clean; test/tk2 6/6; full suite 39 old failures (unchanged)
install (Mac only): bundle id com.trustkeyper.tk2, FLUTTER_TARGET=lib/main_tk2.dart, entitlements off (no push/App Attest) so the team wildcard profile signs it
```

## Change 60 – TrustKeeper 2: private details hidden from tenants, 4 card/page designs, visit fee ₹0–500
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
- Customers (shared message, link page, booking) now see only: rooms · society, area, rent, facts. Door number, full address, owner name/phone, keys and a note live in a broker-only "Complete address and details" block with a green lock banner ("Only you can see this. It is never shared with tenants").
- Rent screen: "Customers see" (society, area) and the private block (door, owner, phone, keys, note).
- Home shows 4 designs one under the other – A Classic row, B Wide photo, C Price first, D Ticket – each with soft shadow, icons, no WhatsApp/arrow; each opens its own property page design (A icon tiles · B tabs "Customers see / Only you" · C rent card + grouped sections · D grey page with grouped rows).
- Visit fee: type any amount ₹0–500; 0 = free visit (no payment step).
```
AGENT RECORD – Change 60
id: CHG-060
date: 2026-11-02
branch: staging (never main)
files: lib/src/tk2/tk2_designs.dart (new), tk2_store.dart (society, locality, door, ownerName, ownerPhone, keys, note, publicTitle, fullAddress, feeText, maxVisitFee), tk2_listing.dart (form; old detail removed), tk2_customer.dart (public fields, free visit), tk2_app.dart (/p/:id?d=), tk2_widgets.dart, test/tk2/tk2_test.dart
verification: flutter analyze clean; test/tk2 8/8 (incl. door/owner never in share text or customer view; all 4 pages open)
```

## Change 61 – TrustKeeper 2: Design E (refined Ticket) + one icon family
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
Design E (shown first on home, D kept for comparison): left panel – **2 BHK** loudest, then rent, then maintenance; right – full society name (no Example pill, so it only cuts off at the card edge), area, then facts in two columns split by a light vertical line (left: sft, furnishing, who can rent; right: pets, available from, room for more later). E opens the D page. All TK2 icons now Material *outlined* (same stroke): square_foot_outlined, chair_outlined, group_outlined, pets_outlined, event_available_outlined, place_outlined, local_parking_outlined, currency_rupee_outlined.
```
AGENT RECORD – Change 61
id: CHG-061
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_designs.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 8/8 (all 5 pages open)
```

## Change 62 – TrustKeeper 2: no "Things in the house" step when adding a property
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
Add property in TK2 now goes name → how → address → rooms → **Save property**. Things in the house (fans, lights, AC…) will be asked later while drafting the agreement. The check page hides the empty "Things in the house" box. Main app unchanged (`BrokerPropertyScreen.askThings`, default true).
```
AGENT RECORD – Change 62
id: CHG-062
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (askThings, _lastInput; dart format), apps/flutter_app/lib/src/tk2/tk2_app.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 + broker_property_test 14/14
```

## Change 63 – TrustKeeper 2: card heading never empty; A–D icons restored
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
Bug: D and E headings were blank for properties saved before the society/area fields existed (heading used society → area only). Now `tk2CardHeading`: society → area → broker's own property name → "2 BHK property". Home is broker-only, so the broker's own name is fine there; customers still only see rooms · society. Change 61 had also switched the icons on A–D; reverted – the outlined icon family now applies to Design E only (card + its page). E fact text can wrap to 2 lines instead of "Family or bach…".
```
AGENT RECORD – Change 63
id: CHG-063
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_designs.dart (tk2Facts outlined flag, tk2CardHeading, _labelled per design), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 10/10 (new: heading fallback)
```

## Change 64 – TrustKeeper 2: earlier compact row card brought back for comparison
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
The compact row card from Change 59 (small photo left; rooms · name, rent line, sft · furnishing, rules · available; WhatsApp share) is back on home, below designs E, A–D, labelled "Earlier design · Compact row". Same look as before; only the title now uses the card heading (society / area / broker's name) so the door number rule still holds. Tapping it opens the A page. Nothing else changed.
```
AGENT RECORD – Change 64
id: CHG-064
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_widgets.dart (Tk2PropertyCard restored from c1785a0), apps/flutter_app/lib/src/tk2/tk2_designs.dart (showcase: earlier section at the end), apps/flutter_app/test/tk2/tk2_test.dart (counts), docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 10/10
```

## Change 65 – TrustKeeper 2: home shows only Designs E and B (final candidates)
Date: 2026-11-02 · Status: code complete; installed on Aman's iPhone
- Home now shows only E and B (A, C, D and the earlier compact row removed from the screen).
- E heading = society name, else the area (from the area field, else read from the address) – no longer the broker's own label (e.g. "VIVID"). Below it: the complete address without house/flat/plot numbers or floor (`tk2PublicAddress`).
- B: photo area is swipeable with 3 dots; no photos yet → the app's house illustration (welcome-home.svg) as a placeholder, no "2.5 BHK" text on it, no rent pill. Title "2.5 BHK · ₹30,000 incl. maintenance" (same style), then the same address line as E, then the facts.
```
AGENT RECORD – Change 65
id: CHG-065
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_designs.dart (tk2Designs ['e','b'], tk2CardHeading, tk2PublicAddress, _SwipePhotos, B card), apps/flutter_app/lib/src/tk2/tk2_app.dart (intro line), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 11/11 (new: address drops house numbers; heading never uses the broker's label)
```

## Change 66 – TrustKeeper 2: Add property = the main app's "Onboard property" journey
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
Add property now opens the exact main-app journey: Onboard property → Send link to owner (owner link, papers, questions, agreement, signing) or Add manually. Add manually saves into TrustKeeper 2, skips "Things in the house", then asks rent and details. Home shows the same "Continue" panel as the main app for properties being onboarded. "Go to home" lands on TK2 home; "Make rent agreement" goes home (not in TK2 yet).
Main app: the Onboard property routes moved into `brokerPropertyRoutes()` in app_router.dart (same screens, now shared); no behaviour change.
```
AGENT RECORD – Change 66
id: CHG-066
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/core/routing/app_router.dart (brokerPropertyRoutes, dart format), apps/flutter_app/lib/src/tk2/tk2_app.dart (routes, redirects /add /broker /broker/start, BrokerDraftSection with _NoAgreementDrafts), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 11/11; property_onboarding + route tests 33/33
```

## Change 67 – TrustKeeper 2: property name first, then "Send link to owner / Add manually"
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
Add property now opens on "Add new property" (type a name). After Next, the main app's "Onboard property" choice appears (same screen, same look). Send link to owner → the main app's owner-link journey; the typed name is kept as the house name until the owner's real address arrives. Add manually → continues the manual steps (no name asked again). Back on the choice returns to the name. Main app unchanged.
```
AGENT RECORD – Change 67
id: CHG-067
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (new flag askHowToAdd; _next stage 1 pushes OnboardChooseScreen), apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart (OnboardChooseScreen onLink/onManual callbacks; OnboardNewScreen label), apps/flutter_app/lib/src/features/broker/data/property_onboarding.dart (PropertyOnboarding.label – broker-only name, stored separately from address; houseName = address, else label, else 'New house'; create(label:)), apps/flutter_app/lib/src/tk2/tk2_app.dart (/add → /broker/property/manual with startNew + askHowToAdd), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
rules: label never replaces the real address and is never shown to tenants
verification: flutter analyze clean; test/tk2 11/11
note: build env needs Flutter 3.38.4 (newer stable breaks the lockfile)
```

## Change 68 – TrustKeeper 2: Brokerage row; consistent line icons on the property page
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
- New "Brokerage" field (₹) on the Rent & details screen, under Rent / Deposit. Empty = no brokerage.
- Property page list: new "Brokerage" row (handshake icon) after Rent/Deposit – shows the amount or "No brokerage". Customers see it too: customer page price box and share message show "Brokerage ₹X" only when it is set.
- Icons: Pets now uses a line paw (own SVG, same stroke as the other icons) instead of the filled paw, in Design E's card and list. The broker-only "Complete address and details" icons (Full address, Owner, Owner phone, Keys, Note) now sit in the same small light-blue squares at 18 px as the rows above, so the line weight matches; call button uses the outlined phone.
```
AGENT RECORD – Change 68
id: CHG-068
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_store.dart (Tk2Listing.brokerage int ₹, json 'brokerage', brokerageText, shareText line), apps/flutter_app/lib/src/tk2/tk2_listing.dart (brokerage money field), apps/flutter_app/lib/src/tk2/tk2_customer.dart (price box line), apps/flutter_app/lib/src/tk2/tk2_designs.dart (_labelled Brokerage row; tk2Glyph maps Icons.pets_outlined → assets/design/tk2-paw.svg; Tk2PrivateDetails leading icon 18px in primarySoft 34px square; Icons.call_outlined), apps/flutter_app/assets/design/tk2-paw.svg (new), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
rules: brokerage is public (customers see it); 0 is never shown to customers
verification: flutter analyze clean; test/tk2 12/12 (new: brokerage save/share)
```

## Change 69 – One header style (fixed heading with soft shadow); Back goes one step
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
- "Add new property" (all its steps) now uses the same heading as Onboard property / Owner details: back button + title + subtitle fixed at the top, soft shadow, content scrolls under it, more space. The floating call button above the title is gone (no call/progress in onboarding headers). The main app's rent agreement journey keeps its step label, progress bar and call button, now inside the same fixed header.
- TrustKeeper 2 "Rent and details" screen uses the same header (was a plain app bar + title).
- Back fix: each Back goes exactly one screen back. Add manually → "How do you want to add the details?" → Back now returns to the Send link / Add manually choice (before, it jumped to the name). Send link → Owner details → Back returns to the choice (before, the choice was replaced and skipped).
```
AGENT RECORD – Change 69
id: CHG-069
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/presentation/onboarding_widgets.dart (new OnbHeader, OnbShadowBody – same look as OnbPage), apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (build uses OnbHeader/OnbShadowBody; _openChoice(); _back at stage 2 with askHowToAdd reopens choice; link path uses push, not pushReplacement; dart format), apps/flutter_app/lib/src/tk2/tk2_listing.dart (OnbHeader/OnbShadowBody; dart format -l 200), apps/flutter_app/test/tk2/tk2_test.dart (back-one-step check), docs/CHANGELOG-staging.md
design rule: every flow screen uses the fixed heading with soft shadow (OnbPage, or OnbHeader + OnbShadowBody)
verification: flutter analyze clean; test/tk2 12/12
```

## Change 70 – Add-property polish, Rent & details reorder, customer page, visit hours
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
- "Add manually" now opens its next screen with the same slide-in as "Send link to owner" (a new screen). Back from it returns to the choice.
- Full address is required (label no longer says "optional").
- Errors are shown where the problem is: the section turns red (light red background, red border, short message inside) – Rooms, Floor/Total floors, Furnished; fields (Property name, Full address, Size) get a red border and message. All missing parts are marked at once. No more error line above the buttons for these.
- Rent and details, new order: Society, Area → Rent + Maintenance (Included / Extra) side by side; Extra opens the maintenance amount → Security deposit (renamed) → Brokerage → Who can rent → Pets → Available from → Visit times (From / To) → Visit fee → Photos → green "Confidential · only for you" card (never shared) with Flat/door, Owner name, Owner phone, Keys, Note. Missing society/area, rent or maintenance are all marked in red at once.
- Save button now sits after the last field and scrolls with the page (the keyboard can't hide it). Same for "Pay and book" on Book a visit.
- Customer page: under the photos, the same layout the broker sees (ticket card + facts list with icons). New booking notice: refund if broker/owner is not available; we wait 15 minutes; late by more than 15 minutes or cancelled by the customer = no refund.
- Book a visit: hourly slots 7 am – 11 pm. Times outside the broker's "Visit times" are greyed out. Other bookings never block a slot (many people can book the same hour).
```
AGENT RECORD – Change 70
id: CHG-070
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (firstStage/initialName; onManual pushes a new BrokerPropertyScreen(firstStage: 2); Back on firstStage pops; Set<String> bad + _Attention section wrapper; address required (<5 chars = missing)), apps/flutter_app/lib/src/tk2/tk2_listing.dart (reordered form, maintenance dropdown, Security deposit, visit times, confidential card, button in scroll, missing set + red borders), apps/flutter_app/lib/src/tk2/tk2_store.dart (Tk2Listing.visitFrom/visitTo, visitHours 7..23, slotOpen), apps/flutter_app/lib/src/tk2/tk2_customer.dart (customer page uses Tk2DesignCard 'e' + Tk2FactsGroup; tk2VisitNotice; book slots = visitHours, closed outside broker hours; button in scroll), apps/flutter_app/lib/src/tk2/tk2_designs.dart (public tk2FactRows + Tk2FactsGroup), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
rules: same-hour bookings allowed (slots never close because of other bookings); confidential fields never reach customer views
open: Visits tab still refunds on "didn't come"/cancel – not yet matched to the new no-show rule (needs Aman's call)
verification: flutter analyze clean; test/tk2 13/13 (new: visit hours); broker_property_test 5/5
```

## Change 71 – TrustKeeper 2: "Rent and details" split into 4 steps (NoBroker-style), follow-up questions, what happens next
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
After the house details, the broker now goes through 4 short steps (one topic per screen, slide-in between steps, "Step N of 4" under the title, Back goes one step):
1. Rent details – Society, Area · Rent + Maintenance (Included/Extra → amount) · Security deposit · Brokerage (No brokerage / 15 days rent / 1 month rent → shows the ₹ amount / Fixed amount → amount box) · Who can rent (tick boxes: Anyone, Family, Bachelor male, Bachelor female, Companies; Anyone ticked by default and ticks/unticks all) · Pets · Available (Now / From a date → date).
2. Visits – Days (Every day / Mon–Fri / Sat, Sun), Times From/To, Visit fee.
3. Photos – with "Skip for now".
4. Only for you – green confidential card (door, owner, phone, keys, note) → Save property.
Follow-up fields appear only for the answer that needs them (maintenance amount, brokerage amount, date). Missing answers turn red in place.
Customers: Book a visit greys out days outside the broker's visit days. Customer page shows "What happens next": visit → token amount blocks the house → agreement drafted → agreement signed → payments and keys together.
Display: "Anyone" now reads "Anyone can rent" (companies included).
```
AGENT RECORD – Change 71
id: CHG-071
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_listing.dart (Tk2ListingForm: step 0..3, _check(step), _next/_back, PopScope, AnimatedSwitcher slide, _rentStep/_visitStep/_photoStep/_privateStep, _box, _pick), apps/flutter_app/lib/src/tk2/tk2_store.dart (Tk2Listing.brokerageDays, brokerageFor, visitDays, dayOpen, tenantTypes, tenantSet, toggleTenant, tenantText; tenants saved as 'Anyone' or comma list; old 'Bachelors' → both bachelor types), apps/flutter_app/lib/src/tk2/tk2_customer.dart (Tk2NextSteps; _slotGone uses dayOpen), apps/flutter_app/lib/src/tk2/tk2_designs.dart (text), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
rules: brokerage for days = rent × days ÷ 30, rounded; "Anyone" = all 4 types
open: Send-link-to-owner path – owner answers papers in the main-app flow; rent/visits/photos for such houses still need a TK2 step for the broker (cards for link-added houses not shown yet)
verification: flutter analyze clean; test/tk2 15/15 (new: who-can-rent ticks, brokerage from rent, visit days)
```

## Change 72 – Tenant + owner web app (prototype, live link), new visit-fee rules, journeys document
Date: 2026-11-02 · Status: prototype live; app code synced to the Mac, not yet built
- New tenant/owner web app (HTML prototype to agree the flow; to be rebuilt in Flutter web). Live: https://claude.ai/artifact/Szj2fK38ocoCABGHbTtxUt. Tenant: property page (no login) → book day/hour → sign up (name, phone, OTP) → pay → booked (code, Google Calendar link, reminder-call note, 5-minute cancel) → I want it → token ₹15,000 → details → owner details → agreement (broker-only edits, approve) → e-sign → deposit + first rent + brokerage → keys. Owner: invite → sign up (phone or email + OTP) → 15 questions one per screen (no brokerage) → done. OTP, payments, e-sign, calls are demo.
- Broker app share link now opens this web app; the public details travel inside the link (#p-…, base32). Private details never included.
- Visit-fee rules: tenant can cancel only within 5 minutes (2% kept); no-show → broker gets half; broker cancels → full refund. Visits tab, pills and notice texts updated.
- New human-readable doc: docs/TRUSTKEEPER2-JOURNEYS.md (all three journeys, money and privacy rules, developer to-do).
```
AGENT RECORD – Change 72
id: CHG-072
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_link.dart (new: tk2WebApp, tk2PublicPayload, tk2PropertyLink, tk2OwnerLink, tk2Base32), apps/flutter_app/lib/src/tk2/tk2_store.dart (Tk2Visit.brokerShare/customerRefund/customerCanCancel/refundAfterFee, VisitStatus.customerCancelled, Tk2Store.customerCancel, releasedTotal = sum brokerShare, share text uses tk2PropertyLink), apps/flutter_app/lib/src/tk2/tk2_visits.dart, apps/flutter_app/lib/src/tk2/tk2_listing.dart (visit row pills), apps/flutter_app/lib/src/tk2/tk2_customer.dart (notice), apps/flutter_app/test/tk2/tk2_test.dart, docs/prototypes/tk2-web/index.html (web prototype source), docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
rules: link payload = public fields only (tested); visit money table in TRUSTKEEPER2-JOURNEYS.md
verification: flutter analyze clean; test/tk2 17/17; web prototype: tenant and owner journeys run end to end in headless Chromium with no page errors
```

## Change 73 – Address asked in parts when adding a property; removed from Rent details
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
- "Tell us about the property" now asks the address in parts: Flat / house number (required, with a green "Only you see the flat number" note) · Society / building name (if any) · Area / locality (required) · City (required, starts as Hyderabad). Each missing part turns red in place.
- The saved address is the parts joined ("Flat 402, Sri Sai Residency, Madhapur, Hyderabad"). Older properties with one address line keep it as is.
- TrustKeeper 2: the parts fill the listing automatically – flat → private door number, society → card heading, area + city → public area. So "Rent details" no longer asks Society/Area, and "Only for you" no longer asks Flat/door number.
- Main app uses the same screen and gets the same split address.
```
AGENT RECORD – Change 73
id: CHG-073
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/data/broker_property_repository.dart (BrokerProperty.flat/society/area/city, compose(), toMap/fromMap keys – additive), apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (_part fields with keys property-flat/-society/-area/-city; validation flat/area/city; legacy one-line address kept), apps/flutter_app/lib/src/tk2/tk2_store.dart (saveProperty maps parts → door/society/locality), apps/flutter_app/lib/src/tk2/tk2_listing.dart (removed society/area and door fields), apps/flutter_app/test/broker_property_test.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
rules: flat number is private (never in share text or link payload) – tested
verification: flutter analyze clean; test/tk2 18/18; broker_property_test passes
```

## Change 74 – Brokerage in "Only for you" (main-app flow), available-from calendar, visit fee page, photo grid with cover, watermark
Date: 2026-11-02 · Status: code complete; synced to the Mac, not yet built
- Steps are now 5: Rent details → Visit times → Visit fee (own page) → Photos → Only for you.
- Rent details: brokerage removed from here. "Property available from" is one row; tapping opens the calendar with today already picked (today = available now).
- Only for you: brokerage asked here with the main TrustKeyper app's flow – who pays you: Owner / Tenant / Both / None → "From owner" and/or "From tenant" amounts with ½ month rent / 1 month rent shortcuts (any other amount can be typed) → "You will get ₹X". Only the tenant's part is shown to customers; the owner's part stays private.
- Photos: 3 per row (3·3·3·1, up to 10). First photo = cover (blue border + "Cover"). Tap ★ on any photo to make it the cover – it slides to the first place. Long-press and drag to reorder. ✕ removes.
- Every uploaded photo shows a light, slanted "TrustKeeper" watermark (on screen everywhere photos show; the real file gets it burned in when the backend uploads it).
```
AGENT RECORD – Change 74
id: CHG-074
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_listing.dart (5 steps; _feeStep; payer/ownerFee; _feePresets; Tk2PhotoGrid with AnimatedPositioned + LongPressDraggable/DragTarget; date row), apps/flutter_app/lib/src/tk2/tk2_store.dart (Tk2Listing.brokeragePayer, ownerBrokerage (private), daysFor; old saves → payer Tenant if brokerage > 0), apps/flutter_app/lib/src/tk2/tk2_widgets.dart (Tk2Photo watermark overlay, cacheWidth 900), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
rules: owner's brokerage never in share text or link payload (tested); watermark must be burned into stored images by the backend (see TRUSTKEEPER2-JOURNEYS.md)
verification: flutter analyze clean; test/tk2 19/19
```

## Change 75 – Tenant/owner web app rebuilt in Flutter; sign-up fixes; Design B + Send
Date: 2026-11-02 · Status: web app live (same link); broker app code synced to the Mac, not yet built
Web app (tenants and owners, opened from WhatsApp links) – rebuilt in Flutter web on the apps' own screens and design system; replaces the HTML prototype (removed). Live: https://claude.ai/artifact/Szj2fK38ocoCABGHbTtxUt
- Correct name (TrustKeyper) and logo; TK house-mark favicon; branded loading screen; same slide-in for every screen; phone-width column centred on computers.
- Sign-up = the main app's login screen (logo hero, "Log in or sign up", name, Phone/Email switch) → the app's 6-box OTP (demo code 123456, resend timer). Tenants: phone; owners: phone or email.
- Tenant: property page (customer page without the "preview" strip) → Book a visit (standard header; Day/Time turn red in place if missing) → sign up → Pay and book → Your visit (code, Add to Google Calendar, reminder-call note, 5-minute cancel with timer) → Block (₹15,000) → Your details (red in place; Aadhaar upload) → Owner details → Rent agreement → Sign → Pay to move in → Get your keys → Welcome home. Back goes one step; done steps show "Done".
- Owner: invite → sign up → "How many owners?" + "Are you the owner?" → the broker's own house steps ("Your house": address in parts, size, facing, parking, rooms, floors, furnishing) → Rent details, Visit times, Photos (owner mode: no visit fee, no brokerage) → Papers (Aadhaar per owner, old agreement, bank, keys; missing ones red) → All done.
Shared sign-up widgets (main app too): Phone/Email switch – only the white thumb slides, fields below fade, nothing else moves. Phone field takes any country code (flag + code; search or type a code); India keeps 10-digit check, others 6–14.
Broker app: Design B card shows everything Design E shows (heading, address, size, furnishing, who can rent, pets, available) + a "Send" button bottom-right → Send to (tenants added before / new number) → WhatsApp / Text message / Both → "Sent!". Who can rent never says "only"; male + female = "Bachelor". Booking screen in the app uses the standard header.
```
AGENT RECORD – Change 75
id: CHG-075
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/main_tk2_web.dart (new entry; reads #fragment, setUrlStrategy(null)), apps/flutter_app/lib/src/tkweb/{tkweb_app,tkweb_session,tkweb_auth,tkweb_tenant,tkweb_owner}.dart (new), apps/flutter_app/lib/src/features/auth/presentation/approved_auth_widgets.dart (AuthMethodSelector sliding thumb, AuthFieldSwitcher, ApprovedPhoneField dialCode + country sheet, PhoneCountry), apps/flutter_app/lib/src/features/auth/presentation/auth_screens.dart (LoginScreen uses dial code + switcher), apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart (heading param), apps/flutter_app/lib/src/tk2/tk2_app.dart (Tk2Login dial code), apps/flutter_app/lib/src/tk2/tk2_customer.dart (preview/onBook/bookLabel, Tk2BookVisit onPicked + OnbHeader + red sections, Tk2NextSteps done, TrustKeyper name), apps/flutter_app/lib/src/tk2/tk2_listing.dart (ownerMode, onDone, step keys), apps/flutter_app/lib/src/tk2/tk2_link.dart (tk2ListingFromPublic, tk2Base32Decode), apps/flutter_app/lib/src/tk2/tk2_store.dart (putListing, listing() prefers saved, tenantLabel, contacts, sendListing), apps/flutter_app/lib/src/tk2/tk2_designs.dart (Design B facts + Send), apps/flutter_app/lib/src/tk2/tk2_send.dart (new), apps/flutter_app/lib/src/tk2/tk2_widgets.dart (web photos, watermark TrustKeyper), apps/flutter_app/pubspec.yaml + pubspec.lock (flutter_web_plugins sdk), apps/flutter_app/tool/build_tkweb.sh (new), apps/flutter_app/web/tkweb_favicon.png (new), apps/flutter_app/test/{tk2/tk2_test.dart,widget_test.dart}, docs/TRUSTKEEPER2-JOURNEYS.md, docs/prototypes (removed), docs/CHANGELOG-staging.md
hosting notes: Claude links need --no-web-resources-cdn, no .bin/NOTICES files, relative base href, and a hashchange reload (the host passes #… after start) – all in tool/build_tkweb.sh
verification: flutter analyze clean; test/tk2 22/22; email_auth_test 22/22; widget_test 17/17; broker_property_test passes; web app clicked through (tenant to "Your details", owner to "Your house") in headless Chromium and checked live in Chrome; broker home Design B + Send sheet checked in a web build
open: broker's "Send link to owner" still uses the main-app flow (does not send the web owner invite yet); WhatsApp/SMS/OTP/payments are demo
```

## Change 76 – Visit days chips; owner Keys step; customer page copy
Date: 2026-11-02 · Status: web app live (same link); broker app code synced to the Mac, not yet built
- Visit times (broker + owner): "Days for visits" = chips Every day, Mon … Sun. Pick any number; all seven ticks Every day and vice versa; none = red "Pick at least one day". Old saves (weekdays/weekends) still read.
- Owner web: "Papers" step replaced by **Keys**: Me (bottom sheet "How do we get the keys?"), Another property broker (name + number), Security (name + number + note), Someone else (name + number + note). Papers asked later, when a tenant blocks.
- Customer page: "In the house" list removed. Visit-fee notice rewritten (held by TrustKeyper; full refund if broker/owner doesn't turn up; cancel within 5 min = refund minus 2% platform fee; after 5 min or 15+ min late = no refund). "What happens next" now: Book a visit → Visit → Pay token (house hidden from others) → Agreement made → Sign → Pay (security deposit, brokerage if any, 1 month rent) and collect keys.
```
AGENT RECORD – Change 76
id: CHG-076
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_store,tk2_listing,tk2_customer}.dart, apps/flutter_app/lib/src/tkweb/{tkweb_owner,tkweb_tenant}.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 23/23; web app clicked through in headless Chromium (visit-day chips, Keys + Me sheet + Security fields, customer page notice and steps)
open: broker's "Send link to owner" still uses the main-app flow; WhatsApp/SMS/OTP/payments demo
```

## Change 77 – Your visit screen; liked / not liked; gate pass; code valid ±24 h
Date: 2026-11-02 · Status: web app live (same link); broker app code synced to the Mac, not yet built
- Tenant "Your visit" rebuilt with a clear order: Visit booked pill → When (full date + time + "Tomorrow", Add to Google Calendar) → Where (public address, Open in Google Maps; flat number stays hidden) → Your broker (name, number, Call) → visit code → Good to know (reminder call, gate pass on WhatsApp, 15-minute wait) → Cancel visit.
- Cancel visit is always there until the visit is done. Within 5 min: refund minus 2%. After: no refund; broker gets half (new status `customerCancelledLate`, same money as a no-show). The pay screen rules say the same.
- Primary button "I visited the place" → "Did you like it?" Yes → Block this house (existing journey). No → "We told <broker>… he will send you more houses. Call him now or wait" with Call button.
- Visit code works from 24 h before to 24 h after the visit time (`Tk2Visit.codeWorks`); `confirmVisit` returns null / 'wrong' / 'window' and the broker sees the right message.
- Gate pass: broker's visit sheet has "Add gate pass" (upload) → "Gate pass sent on WhatsApp" (demo; backend sends it). Visit rows show "add gate pass" until added. Saved on the visit as `gatePass`.
- Property link now carries the broker's number (`bp`) so the tenant can call. Example property uses a demo broker (Suresh Kumar).
```
AGENT RECORD – Change 77
id: CHG-077
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_store,tk2_link,tk2_visits,tk2_listing}.dart, apps/flutter_app/lib/src/tkweb/{tkweb_tenant,tkweb_app}.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
backend: reminder call 1 h before also reminds the broker about the gate pass + app push; on gatePass upload send it to the tenant on WhatsApp; on "not liked" notify the broker
verification: flutter analyze clean; test/tk2 24/24; web app clicked through in headless Chromium (book → Your visit → liked → Block; not liked → We told broker). Broker gate-pass sheet not yet seen on a device.
open: tenant browsing the broker's other houses (later); money rule for late cancel (broker half) needs Aman's sign-off
```

## Change 78 – Late cancel money; rent negotiable; Keys cards; owner documents
Date: 2026-11-02 · Status: web app live (same link); broker app code synced to the Mac, not yet built
- Money: tenant cancels after 5 minutes → no refund and the broker gets nothing (he was told in advance); TrustKeyper keeps it. No-show stays half to the broker. Broker sees "Customer cancelled".
- Rent details (broker + owner): "Rent is negotiable" tick under rent, off by default. Shown on the rent line ("… · negotiable"), in the share text and in the property link (`rn`).
- Owner Keys: same-weight line icons for all four (new SVGs `tk2-key-*`; Security had no icon). "Another property broker". The fields open inside the picked card (Me: how we collect the keys – required; broker: name + number; security / someone else: name + number + optional note). "Papers" → "Documents" everywhere.
- Owner All done: primary "Done" (closes the tab; if the browser refuses, shows "You can close this tab now"), secondary "Upload documents now" → Documents (Aadhaar per owner, bank, old agreement optional; missing ones red) → back to All done with "Documents received".
```
AGENT RECORD – Change 78
id: CHG-078
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_store,tk2_link,tk2_listing,tk2_visits}.dart, apps/flutter_app/lib/src/tkweb/{tkweb_owner,tkweb_close,tkweb_close_stub,tkweb_close_web}.dart (close-tab helper, conditional import), apps/flutter_app/assets/design/tk2-key-{me,broker,security,other}.svg, apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 25/25; owner web flow clicked through in headless Chromium (rent negotiable, Keys cards incl. red check, All done, Documents with red checks)
open: tenant browsing the broker's other houses (later)
```

## Change 79 – Design B: quiet Share button; new share sheet
Date: 2026-11-02 · Status: broker app code synced to the Mac, not yet built (web app unchanged)
- Design B card: the blue "Send" pill at the bottom is gone. A secondary outline "Share" button sits right of the heading (heading wraps to 2 lines if long).
- Share sheet: two sections – Recent (people shared with before / who booked; tap goes straight on) and Add new (phone, any country code; name optional). No "New number" option in the list.
- Share by: WhatsApp, Text message, Email as checkboxes – tick any mix, at least one. Email asks for the address when we don't have it and remembers it for that person.
```
AGENT RECORD – Change 79
id: CHG-079
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_send,tk2_designs,tk2_store}.dart (contacts carry email; sendListing email/byEmail), apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 25/25; broker app web build checked in headless Chromium (Share button, Recent/Add new, Add new page, checkboxes, email field)
```

## Change 80 – Property page: visit-fee message removed; Design E rent block centred
Date: 2026-11-02 · Status: web app live (same link); broker app code synced to the Mac, not yet built
- Customer property page: the blue "Book a visit for ₹150…" message is removed (the fee and rules still show on the Pay and book screen).
- Design E ticket: "+ ₹3,000 / maint." now centred under the rent, on two lines, like "2 BHK" and the rent above it.
```
AGENT RECORD – Change 80
id: CHG-080
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_customer,tk2_designs}.dart (tk2VisitNotice removed), docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 25/25; property page checked in headless Chromium
```

## Change 81 – Design B heading; tenant documents (main app flow); details; cancel button
Date: 2026-11-02 · Status: web app live (same link); broker app code synced to the Mac, not yet built
- Design B card: first line "2 BHK  ·  ₹32,000/month" with wider space around the dot; maintenance after it in small grey – "+ maintenance" or "(maintenance included)" (and "· negotiable"). The bold society line is gone; the address sits right under the heading.
- Tenant Your visit: "Cancel visit" is a small outline button on the right under Good to know; no countdown.
- Tenant after blocking: new **Documents** step first, using the main app's tenant document screen as is (`RecipientDocumentLayout`: Aadhaar front/back, PAN, bank account or cheque, LinkedIn optional, review, "Submit to <broker>"). Two optional params added to that shared widget, defaults unchanged: `initiallyEntered` (open on the list when already signed in) and `onExit` (back button instead of the logo).
- Then **Your details for rental agreement**: email *, current address *, work, people. Full name and the Aadhaar row removed (name comes from Aadhaar).
- Step label is now a small pill ("Step 2 of 8") before the house name: new optional `step` on `OnbPage` (shared; other screens unchanged).
```
AGENT RECORD – Change 81
id: CHG-081
date: 2026-11-02
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_designs.dart (_rentHeading), apps/flutter_app/lib/src/tkweb/tkweb_tenant.dart (docs step + TkwTenantDocs, details, cancel button, step pill), apps/flutter_app/lib/src/features/document_requests/presentation/recipient_document_layout.dart (initiallyEntered, onExit), apps/flutter_app/lib/src/features/broker/presentation/onboarding_widgets.dart (OnbPage.step), apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 25/25; document_request_test, recipient_auth_recovery_test, ui_test_app_test pass; document_request_visual_test fails only because ../../output/ui-audit is missing here (writes screenshots), unrelated. Web: visit → liked → block → Documents → Aadhaar screen checked in headless Chromium; broker Design B checked in a web build.
backend: TkwTenantDocs keeps files on the device today – connect it to the real document request (same gateway the main app uses).
```

## Change 82 – Design B heading: "/m" and a note that shortens itself
Date: 2026-11-03 · Status: broker app code synced to the Mac, not yet built
- Heading is one line: "2.5 BHK  ·  ₹685/m" with the maintenance note right after it (small, grey).
- Keeps at least 16 px from the Share button. When it would not fit, the note shortens in steps: "(maintenance included)" → "(maintenance inc.)" → "(all inclusive)"; "+ maintenance" → "+ maint…". On very narrow screens the note is left out rather than cut mid-word. "Negotiable" no longer shows on this card (still on the rent row of the property page).
- Test fix: the home-flow test books a slot within the next 24 hours (the visit code only works ±24 h), so it no longer depends on the time of day.
```
AGENT RECORD – Change 82
id: CHG-082
date: 2026-11-03
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_designs.dart (_rentHeading measures with TextPainter in a LayoutBuilder, same DefaultTextStyle as the Text), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 25/25 (home-flow test checks the rent part; the note length depends on font width); broker app web build checked at 340, 400, 430 and 500 px wide
```

## Change 83 – Broker profile works: the main app's account screens, as is
Date: 2026-11-03 · Status: broker app code synced to the Mac, not yet built
- Profile tab now opens the main app's own screens, unchanged: My details (name, verified phone, email with code, city, RERA), Bank for my money, Language, Help, Log out (confirm) and Delete account (3-step closure with reason and checks).
- They were already on the screen but had no gateway, so taps did nothing. New `Tk2AccountGateway` connects them to the phone's store. Demo: email code 123456; deleting the account wipes everything on the phone and returns to the welcome screen. Backend: use `FirebaseAccountGateway` instead – the screens stay the same.
- Test fix: the home-flow test books a slot 2 hours ahead (today's slots open 2 hours ahead).
```
AGENT RECORD – Change 83
id: CHG-083
date: 2026-11-03
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_account.dart (new), apps/flutter_app/lib/src/tk2/tk2_store.dart (account map, saveAccount, wipe), apps/flutter_app/lib/src/tk2/tk2_app.dart (AccountProfilePanel gets gateway, email, bank, onSignedOut), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 26/26 (new account test); broker app web build: Profile → My details, Language, Delete account step 1 checked
```

## Change 84 – Design B only; Active/Not active with 10-month reminder; Continue "View all +N"; sort and filter
Date: 2026-11-03 · Status: broker app code synced to the Mac, not yet built
- Home shows Design B only. Design E stays in code once (its card is still the customer page ticket; its page is kept, not linked). Unused designs A, C and D removed (tk2_designs.dart 1,190 → ~950 lines); nothing renders twice.
- Property page header: **Active / Not active** switch. Off asks why: Rented out by me · Rented out by someone else (both ask the rent start date) · Owner cancelled the tie-up · Owner is using it · Being sold or repaired · Other reason (note). Shows a grey banner with the reminder date; Share is hidden; on Home it moves to "Not active · N", greyed.
- Reminder: 10 months after the rent start date (or the day it was turned off). Due reminders show in the bell (badge count) as "This property might be available – check the status with the owner" with **It is available** (turns it on) / **Still not free · remind later** (10 more months) / Call owner. On → off again starts a new count.
- Home **Continue** (shared with the main app): shows the 2 newest unfinished items (houses being set up and saved agreements together, newest added or changed first). More → **View all** with a "+N" circle → page with all of them numbered 1, 2, 3… `PropertyOnboarding` gains `updatedAt` (set on every change).
- **Sort and filter** under "Your properties" (2+ properties): Sort – recently added, oldest first, rent low/high, BHK small/large, most visits. Filter – BHK (1 RK, 1, 1.5 … 4, 4.5+), furnishing, status; "Clear all".
```
AGENT RECORD – Change 84
id: CHG-084
date: 2026-11-03
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_status,tk2_sort}.dart (new), apps/flutter_app/lib/src/tk2/{tk2_store,tk2_designs,tk2_app}.dart, apps/flutter_app/lib/src/features/broker/presentation/broker_draft_cards.dart (Continue: newest first, View all +N, _AllActivitiesScreen), apps/flutter_app/lib/src/features/broker/data/property_onboarding.dart (updatedAt), apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
backend: send the "might be available" reminder as a push/WhatsApp at remindAt (today it shows when the app is opened); stop bookings on links of turned-off properties
verification: flutter analyze clean; test/tk2 29/29 (turn-off timer, sort/filter); property_onboarding_test passes; broker app web build checked: Home (B only, Continue + View all +1, sort/filter, Not active section), bell reminder, View all page, filter sheet, header switch, turn-off sheet with date, banner
```

## Change 85 – Web sign-up: Get OTP rises with the keyboard
Date: 2026-11-04 · Status: web app live (same link)
- iPhone browsers (Safari, WhatsApp in-app browser) put the keyboard over the page without telling Flutter. The web app now reads the keyboard height from the browser's visual viewport and gives it to every screen as the normal keyboard inset, so footer buttons (Get OTP, Verify, Pay…) sit right above the keyboard. If iOS slid the page up, it is put back.
- Sign-up: while typing, the building picture folds into a small back button and the legal line hides, so name, number and Get OTP all fit above the keyboard.
```
AGENT RECORD – Change 85
id: CHG-085
date: 2026-11-04
branch: staging (never main)
files: apps/flutter_app/lib/src/tkweb/tkweb_keyboard{,_stub,_web}.dart (new; visualViewport listener, conditional import), apps/flutter_app/lib/src/tkweb/tkweb_app.dart (TkwFrame adds the inset), apps/flutter_app/lib/src/tkweb/tkweb_auth.dart (compact header while typing), docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 29/29; checked in headless Chromium posing as an iPhone with a simulated 330 px keyboard. Not yet seen on a real iPhone.
```

## Change 86 – Pay and book redesign; time wheels (any minute)
Date: 2026-11-04 · Status: web app live (same link); broker app code synced to the Mac, not yet built
- Pay and book (web): summary card with icons – When, Where (address + Open in Google Maps), Visit fee. Name and phone removed.
- "Good to know", short: Your payment is safe with us · If the broker or owner cancels, full refund; if you cancel, no refund · Changed your mind? Cancel within 5 minutes for a full refund, minus a 2% platform fee · Please be on time: the agent waits 15 minutes, then the visit counts as cancelled.
- Book a visit (web and the broker app's customer view): fixed hourly slots replaced by hour · minute · am/pm wheels, so any time works (e.g. 4:35 pm). The wheel starts on the earliest allowed time that day (1 hour ahead, rounded to 5 minutes); outside the window the Time section turns red with the allowed range. Closed days stay greyed.
```
AGENT RECORD – Change 86
id: CHG-086
date: 2026-11-04
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_store.dart (earliestVisit, latestVisit, visitTimeOk, visitLead), apps/flutter_app/lib/src/tk2/tk2_customer.dart (CupertinoDatePicker time wheels in Tk2BookVisit), apps/flutter_app/lib/src/tkweb/tkweb_tenant.dart (TkwPay summary + rules), apps/flutter_app/test/tk2/tk2_test.dart, docs/TRUSTKEEPER2-JOURNEYS.md, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 30/30 (new visit-time test); web: Book a visit wheels and Pay and book checked in headless Chromium
```

## Change 87 – Broker "Send link to owner" opens WhatsApp with the owner web-app link
Date: 2026-11-09 · Status: broker app built to Aman's iPhone
- TrustKeeper 2 Add property → name → **Send link to owner** runs the main app's owner flow as before (how many owners, each owner's name and WhatsApp or email). On Send it now also opens WhatsApp (or email) to the first owner with a message and the owner web-app link (`tk2OwnerLink`: `#owner-<base32 {bn, h}>`), so the owner fills the house in on the web.
- Shared widgets get optional params, defaults unchanged for the main app: `OnboardNewScreen.ownerLink`, `BrokerPropertyScreen.ownerLink`.
```
AGENT RECORD – Change 87
id: CHG-087
date: 2026-11-09
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/presentation/{onboarding_start_screens,broker_property_screen}.dart, apps/flutter_app/lib/src/tk2/tk2_app.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 30/30
limit: demo build has no shared backend – the links carry data broker → owner/tenant; nothing flows back (owner answers and tenant bookings stay on the device that made them) until the backend is connected.
```

## Change 88 – Owner invite asks how to send: WhatsApp, Text message or Copy link
Date: 2026-11-09 · Status: broker app built to Aman's iPhone
- After **Send link to owner** (phone owner), a sheet "Send the invite to <name>" offers one-tap **WhatsApp**, **Text message** and **Copy link** (for WhatsApp Business, email or any app). Fixes the confusing WhatsApp "Message / Open in WhatsApp Business" pop-up: WhatsApp now opens through `whatsapp://send` straight in normal WhatsApp (falls back to wa.me if WhatsApp isn't installed). Email owners still open Mail directly.
- New `lib/src/tk2/tk2_invite.dart` (`showTk2OwnerInvite`). Share sheet's row and heading become shared `tk2SheetRow` / `tk2SheetTitle` (no copy).
- Shared widgets get optional `inviteOwner` (`OwnerInviteSender`) on `OnboardNewScreen` and `BrokerPropertyScreen`; main app unchanged.
```
AGENT RECORD – Change 88
id: CHG-088
date: 2026-11-09
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_invite,tk2_send,tk2_app}.dart, apps/flutter_app/lib/src/features/broker/presentation/{onboarding_start_screens,broker_property_screen}.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 30/30
```

## Change 89 – Counters: tap the number to type it
Date: 2026-11-09 · Status: broker app built to Aman's iPhone; web app published
- Every − value + counter in the shared property screen (Floor, Total floors, inventory counts, "How many") now lets you tap the number and type it on the number keypad, so a 32nd floor doesn't need 32 taps. Digits only, capped at the counter's maximum (200 for floors); leaving the field empty puts back the last number. − / + work as before.
- Same widget in the broker app, the owner web app ("Your house") and the main app (shared `_Counter` in `broker_property_screen.dart`).
- Test fix: `broker_property_test.dart` now finds the item-name field by its label (counters are text fields too).
```
AGENT RECORD – Change 89
id: CHG-089
date: 2026-11-09
branch: staging (never main)
files: apps/flutter_app/lib/src/features/broker/presentation/broker_property_screen.dart, apps/flutter_app/test/broker_property_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 + broker_property + owner_property_setup + journey_visual 40/40
```

## Change 90 – Broker's token amount: set once, filled in, changeable per property
Date: 2026-11-09 · Status: broker app built to Aman's iPhone; web app published
- **Sign-up:** after name and number, "Your token amount" (pre-filled ₹15,000) → Continue. Red message in place when empty.
- **Profile:** new row "Token amount · ₹X · filled in for new properties" opens the same screen (Save). Changing it never touches properties already saved.
- **Each property:** the "Visit fee" step is now "Visit fee and token". The token field is pre-filled with the broker's amount; helper says "Your usual amount. Change it in Profile." or "For this property only" when changed.
- **Tenant web:** the Block step and its button show the property's token (link field `tk`); old links without it fall back to ₹15,000.
- Store: `Tk2Store.defaultToken` (saved, reset on delete account), `setDefaultToken`, `Tk2Listing.token` + `tokenOr()`; new properties get the default. Shared `AccountProfilePanel` gets optional `extraRows` (empty in the main app). New `lib/src/tk2/tk2_token.dart`.
```
AGENT RECORD – Change 90
id: CHG-090
date: 2026-11-09
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_token,tk2_store,tk2_link,tk2_listing,tk2_app}.dart, apps/flutter_app/lib/src/tkweb/tkweb_tenant.dart, apps/flutter_app/lib/src/features/account/presentation/account_screens.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 31/31 (new token test; login test covers the sign-up token step). account_screens visual-regression goldens fail the same with and without this change (pre-existing).
```

## Change 91 – Owner invite: closing the "how to send" sheet sends nothing
Date: 2026-11-09 · Status: code synced to Aman's Mac (Aman runs it from Xcode)
- Fix: closing the WhatsApp / Text message / Copy link sheet (✕ or swipe down) used to jump to "Request sent". Now the sheet just closes, the broker stays on the check screen, and nothing is saved or sent. The house is saved only after a way is picked.
- "Request sent" says how it went: WhatsApp message, text message, or "Paste the invite to <name> in any app" after Copy link.
- `OwnerInviteSender` / `showTk2OwnerInvite` now return how it was sent ('whatsapp' · 'sms' · 'copy') or null.
```
AGENT RECORD – Change 91
id: CHG-091
date: 2026-11-09
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/tk2_invite.dart, apps/flutter_app/lib/src/features/broker/presentation/onboarding_start_screens.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 32/32 (new: closing the sheet keeps the broker on the check screen; Copy link reaches "Request sent")
```

## Change 92 – TK2 backend: login, shared data, photos, visit-code check (for Ajay to deploy on staging)
Date: 2026-11-10 · Status: built and tested on Firebase emulators; not deployed (Ajay)
- **One switch:** the demo build is unchanged (no Firebase, OTP 123456). Built with `--dart-define-from-file=tk2_cloud.json`, the broker app and the owner/tenant web app use Firebase (staging): phone OTP, owner email OTP (existing functions), Firestore, Storage. Screens are unchanged; with the backend on, the broker's login adds the existing 6-digit code screen.
- **Shared data:** broker profile, listings (public doc for tenants + private doc for broker/owner), owner invites, visits (+ tenant-only code), tenant journey. Short links: `#l-<id>` (tenant), `#i-<id>` (owner). Owner-added houses land in the broker's list with the owner's name, number and key holder in the private block. Turned-off houses can't be booked; their link says "no longer active".
- **Server:** `tk2ConfirmVisit` (asia-south1) checks the 4-digit code, so the broker never sees it. Firestore and Storage rules for all `tk2…` paths (additive, before the deny-all).
- **Fixes found while testing:** "Copy link" no longer jumps to "Request sent" if copying fails; uploaded photos travel in the public listing.
- **Hosting:** `firebase.tk2.json` (target `tk2`) + `scripts/tk2-build.sh web|broker [staging] | deploy-web`.
- **Handoff doc:** `docs/TRUSTKEEPER2-BACKEND.md` – what's built, data model, deploy steps, what's pending (Razorpay, iOS flavor, automatic messages, documents, agreement).
```
AGENT RECORD – Change 92
id: CHG-092
date: 2026-11-10
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_cloud,tk2_sync}.dart (new), apps/flutter_app/lib/src/tk2/{tk2_store,tk2_link,tk2_app,tk2_account,tk2_invite}.dart, apps/flutter_app/lib/src/tkweb/{tkweb_app,tkweb_auth,tkweb_session}.dart, apps/flutter_app/lib/{main_tk2,main_tk2_web}.dart, apps/flutter_app/test/tk2/tk2_test.dart, apps/flutter_app/tk2_cloud.example.json, firestore.rules, storage.rules, functions/{tk2.js,index.js,test/tk2.test.js,rules-test/tk2.test.mjs}, firebase.tk2.json, scripts/tk2-build.sh, .gitignore, docs/{TRUSTKEEPER2-BACKEND,TRUSTKEEPER2,CHANGELOG-staging}.md
verification: flutter analyze clean; test/tk2 33/33; functions npm test 259/259; tk2 rules 6/6 (full rules suite 56/57, #46 fails identically without this change); end-to-end on emulators (broker OTP → house + photo → tenant link → OTP → book → broker live → server code check; owner invite → claim → house under broker)
deploy: NOT deployed. Ajay follows docs/TRUSTKEEPER2-BACKEND.md §5 on trustkeyper-app-staging only.
```

## Change 93 – After the token: the whole move-in, in all three apps
Date: 2026-11-12 · Status: broker app built to Aman's iPhone; web app published; backend parts not deployed (Ajay)
One shared "deal" per finalised house, with the same deal page for broker (app), tenant and owner (web): your next step, who everyone is waiting for, and the ten stages.
- **1 Token:** tenant pays the property's token → house goes off the market and shared links close. Broker can also start it from a finished visit ("Ravi wants this house"). "The deal is off": owner backed out → token back to tenant; tenant backed out → half to owner, half to broker; house back on the market.
- **2 Documents:** tenant (main app's document screens + details) and owner (existing owner documents screen). Broker checks each person: "Documents are fine" or "Something is wrong" with a note.
- **3–4 Agreement:** broker fills terms once (house, money, dates, move-out rules, people, pets, things in the house). The agreement is written from TrustKeyper's leave & licence template. Owner and tenant: "Looks good" or "Ask for a change". A new version resets replies and lists what changed.
- **5 Stamp paper and signing:** broker's stamp-paper photo is required first; then both sign (typed name for now).
- **6 Payments:** tenant pays deposit + first rent + brokerage + ₹250, minus the token; owner pays ₹250. Stamp paper and e-sign are inside the ₹500 fee.
- **7 Key handover:** broker records photos, video, meter readings and key count with photo; tenant ticks each thing and confirms the keys. Later changes need owner and tenant approval.
- **8 7-day repairs:** tenant reports with a photo → broker adds cost and time → owner approves (or declines) → broker fixes with photo and exact amount → owner pays in the app. Tenant sees the time, owner the cost. Owner and tenant can talk; the broker reads along.
- **9 Society move-in:** broker writes the society's steps once (email, approval, reply, visit, upload, gate app, fee); reused for the next tenant there. Opens once payments are done, beside handover.
- **Home:** broker sees "Moving in" cards; the web's start page lists a person's houses in progress.
- Demo build: "Demo: do the tenant's/owner's/broker's step" buttons, since phones share nothing without the backend.
- Removed the old placeholder tenant steps (owner/agreement/sign/pay/keys) from the web.
- Backend: `tk2Deals`, `tk2Playbooks`, Storage `tk2/deals/…`, rules + tests. Docs: `docs/TRUSTKEEPER2-BACKEND.md` §8.
```
AGENT RECORD – Change 93
id: CHG-093
date: 2026-11-12
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_deal,tk2_deal_page,tk2_deal_screens,tk2_deal_move,tk2_agreement}.dart (new), apps/flutter_app/lib/src/tkweb/tkweb_deal.dart (new), apps/flutter_app/assets/agreements/rent_leave_licence.md (new), apps/flutter_app/lib/src/tk2/{tk2_store,tk2_sync,tk2_cloud,tk2_link,tk2_invite,tk2_visits,tk2_app}.dart, apps/flutter_app/lib/src/tkweb/{tkweb_app,tkweb_tenant,tkweb_owner,tkweb_session}.dart, apps/flutter_app/test/tk2/tk2_deal_test.dart (new), firestore.rules, storage.rules, functions/rules-test/tk2.test.mjs, docs/{TRUSTKEEPER2-BACKEND,TRUSTKEEPER2-START-HERE,CHANGELOG-staging}.md
decisions (Aman, 12 Nov): stamp paper and Leegality cost inside the ₹500 fee; owner pays repairs in the app; three users only (no captain app)
verification: flutter analyze clean; test/tk2 41/41; tk2 rules 8/8; functions npm test; headless-browser walk of broker app (all ten stages) and tenant web (visit → token → agreement → sign → pay → check → repair)
deploy: NOT deployed. Payments, e-sign, society email and automatic messages are test-only (BACKEND §8).
```

## Change 94 – Payments tab, notifications, owner payment and society timing
Date: 2026-11-12 · Status: on staging and Aman's Mac; Aman runs it on the phone; web app republished
- **Bottom bar:** Home · Visits · Payments · Profile. Visits has a calendar-with-tick icon (`assets/design/nav-visits.svg`).
- **Payments tab** (`tk2_money.dart`): total earned, this month, "Coming to you"; filters All / Received / On hold / Refunded; group by month, property or type. Every payment opens to amount, status, what it was for, where the money went, what happened and when, and a reference. Covers visit fees (held, yours, half, refunded, kept), token, move-in payment, owner payment, early agreement fee and repairs. The Fees card on Home opens it and shows the same total.
- **Notifications** (`tk2_notes.dart`), laid out like WashKrew's: filters (Visits, Payments, Moving in, Properties), unread count, Mark all as read, Today / Earlier, unread dot. Covers bookings, visit in 2 hours, enter the code, no-show, cancellations, fees, brokerage, repairs, token, signing, keys, the deal off, moved in, "Your turn" steps, owner-added houses and the 10-month reminder. Gear: turn a kind off (no badge; phone alerts once the backend is on). Replaces the old "Updates" sheet.
- **Owner payment (Aman, 12 Nov):** the owner pays ₹250 any time after the token ("Pay the ₹250 agreement fee now", optional), or with his brokerage after signing and before the keys. Keys wait for tenant and owner. The deal now keeps the owner's brokerage.
- **Society (Aman, 12 Nov):** the society steps open the moment both have signed, beside payments, keys and repairs.
- Visits keep when their status changed; deals keep sign, keys-checked, repair-paid and ended times, for payments and notifications.
- The Claude Doc "TrustKeyper: from finalised to moved in" is now the one source for product decisions; the repo notes link to it.
```
AGENT RECORD – Change 94
id: CHG-094
date: 2026-11-12
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_money,tk2_notes}.dart (new), apps/flutter_app/assets/design/nav-visits.svg (new), apps/flutter_app/lib/src/tk2/{tk2_app,tk2_deal,tk2_deal_page,tk2_deal_screens,tk2_deal_move,tk2_status,tk2_store,tk2_sync}.dart, apps/flutter_app/test/tk2/{tk2_money_test.dart (new),tk2_deal_test.dart,tk2_test.dart}, docs/{TRUSTKEEPER2-BACKEND,TRUSTKEEPER2-START-HERE,CHANGELOG-staging}.md
verification: flutter analyze clean; test/tk2 46/46; headless-browser check of Payments, payment details, grouping and notifications
deploy: NOT deployed. All payments are test payments.
```

## TK2 staging pilot hardening (13 November 2026)

- Bind owner invites and deal claims to verified Firebase identities. Require a fresh claim for legacy owner access and keep invite details private before authentication.
- Submit owner listings and booking codes atomically. Enforce booking phone identity and limit repeated visit-code guesses on the server.
- Serve gate passes and deal files through authenticated Storage reads. Finalize uploads without a download token, and show the gate pass in the tenant booking.
- End the Firebase pilot at visit confirmation. Reserve deal creation and payment and signing results for backend integrations. Keep the full demo journey available locally.
- See the [backend handoff](TRUSTKEEPER2-BACKEND.md) for the staging access check, deployment scope and device acceptance steps.

## Change 95 – Token asked with the first property, not at sign-up
Date: 2026-11-14 · Status: on staging; on Aman's iPhone (with Ajay's branch code)
- Sign-up goes straight to Home; no token screen.
- First property: the Token field is shown in full, filled with ₹15,000. What the broker saves becomes his usual amount (`Tk2Store.tokenSet`).
- Every later property: the token shows filled in (₹15,000 · Your usual amount) with **Edit**; editing changes it for that property only.
- Profile → token amount still changes the usual amount. Brokers who chose it at sign-up before are not asked again.
```
AGENT RECORD – Change 95
id: CHG-095
date: 2026-11-14
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_app,tk2_listing,tk2_store,tk2_token}.dart, apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 46/46 (also on Ajay's codex/tk2-access-control with the same patch)
```

## Change 96 – Login by phone and code, clean start for new accounts, example property, own web link
Date: 2026-11-14 · Status: on staging; on Aman's Mac (with Ajay's branch code)
- **Login:** phone number → 6-digit code (demo build: 123456). A known account goes straight to Home with "Welcome back, Aman" (disappears in 3 seconds). A new number is asked "What is your name?", then Home with "Welcome, Aman".
- **Clean start:** a new or different account on the phone starts empty: no properties, visits, deals, notifications state, and no "Continue" cards from the last person's half-done owner onboardings (`PropertyOnboardingStore.clear()`, also on Log out and Delete account).
- **Example property:** a real home photo in colour with "EXAMPLE" written across it (Aman: colour, not grey). It goes away when the first property is added (as before). Photo: Unsplash (free licence), `assets/images/example-home.jpg`.
- **Links:** owner and tenant links now use TrustKeyper's own web app, https://trustkeyper-tk2-staging.web.app/, instead of the Claude preview page.
```
AGENT RECORD – Change 96
id: CHG-096
date: 2026-11-14
branch: staging (never main)
files: apps/flutter_app/lib/src/tk2/{tk2_app,tk2_store,tk2_widgets,tk2_designs,tk2_link}.dart, apps/flutter_app/lib/src/features/broker/data/property_onboarding.dart (clear()), apps/flutter_app/assets/images/example-home.jpg (new), apps/flutter_app/test/tk2/tk2_test.dart, docs/CHANGELOG-staging.md
verification: flutter analyze clean; test/tk2 46/46 (staging and Ajay's branch); headless check of the example card
```

## Change 97 – Brokers on the web go to the Rental Desk (approved) or see a contact-admin message
Date: 2026-12-04 · Branch: `staging` · Status: pushed; not deployed (Ajay deploys)

What & why: the website's Sign Up/Login opens this app. A person who picks Broker on the web is now sent to desk.trustkeyper.com if staff have approved them, otherwise told they are not authorised and shown the admin number. Replaces the old "Brokers use the TrustKeyper app" page on the web.

Behaviour
- Allowed = approved broker account, or verified phone, or verified email on `brokerDeskAllowlist/{phone|email}` with `status = approved`. Checked on the server.
- Allowed -> opens the Rental Desk in the same tab. Not allowed -> "You are not authorised as a broker yet", WhatsApp and call +91 8088516875. A failed check shows Try again and never lets anyone in.
- Mobile app, owner and tenant unchanged.
- Not included: one-click entry (the desk has only a shared password; needs a desk change by Codex) and per-agent lead access.

Files: `functions/account-roles.js` (+test), `apps/flutter_app/lib/src/features/auth/data/account_roles.dart`, `apps/flutter_app/lib/src/features/broker/presentation/broker_desk_gate.dart` (new), `apps/flutter_app/lib/src/core/routing/app_router.dart`, `apps/flutter_app/test/broker_desk_gate_test.dart` (new), `docs/HANDOFF-broker-desk-access-ajay.md`.

Test: `cd functions && npm test` (new test passes; `agreement-imports` and `camera-orientation` already fail on staging in the cloud sandbox). Flutter was not available in the sandbox, so `flutter analyze` and `flutter test test/broker_desk_gate_test.dart` still need running by Ajay before deploy. Web: log in, choose Broker with an approved and an unlisted number.

```
AGENT RECORD – Change 97
id: CHG-097
date: 2026-12-04
branch: staging (never main)
files: functions/account-roles.js, functions/test/account-roles.test.js, apps/flutter_app/lib/src/features/auth/data/account_roles.dart, apps/flutter_app/lib/src/features/broker/presentation/broker_desk_gate.dart, apps/flutter_app/lib/src/core/routing/app_router.dart, apps/flutter_app/test/broker_desk_gate_test.dart, docs/HANDOFF-broker-desk-access-ajay.md, docs/CHANGELOG-staging.md
verification: functions node tests 252 pass, 2 pre-existing failures unrelated; Dart formatted; flutter analyze/test NOT run (no Flutter in sandbox)
```


## Change 98 – Today's work on Home, Tenants, new bottom bar, language choice
Date: 2026-12-06 · Commit: see `git log` on `staging` · Status: ready to build on iPhone (TK2 demo build)

What & why: TK2 becomes the property agent's daily tool. Agents who read little need one clear thing to do: Home now opens on "Today's work". Agents also keep their own tenants in the app (scraped leads stay in the Rental Desk), and the app suggests which of their homes suit each tenant.

Behaviour
- Home: "Today's work" is the main block. Numbered rows, each with a tag (Visit / Deal step / Tenant / Property), a name, one line of why, and Call + Open. Order: visits today or passed without the code, deal steps waiting on the agent, tenants to call back today, houses being set up that need the agent, tenants with suiting homes not yet sent, properties without rent, homes switched off whose reminder is due, tenants with details missing. First 5 shown, "Show all N" for the rest. Empty: "Nothing to do right now" with "Share a property".
- Home no longer has the Visits and Fees tiles or the separate Continue panel (unfinished houses are rows in Today's work). Properties come second with a small "+ Add".
- Bottom bar: Home · Properties · Tenants · Visits · Payments. Profile left the bar; it opens from the photo at the top left of Home.
- Properties tab: "Add property", houses moving in, all properties (sort and filter as before).
- Tenants tab: search, "Add tenant", newest first; each card shows what they need, "Details missing", "Call today" and how many homes suit.
- Add / Edit tenant (Rental Desk fields, TK2 look): Must fill: name, number, budget + "Budget is adjustable" (+₹2,000 / 5,000 / 10,000 / 15,000 / 20,000 or typed), preferred societies or areas, Home or room, Rooms (only for Entire home), Furnished, Tenant type, Move-in date. Who will live: people, work, food, pets. Only for you: brokerage from tenant (none, 15 days, 20 days, 1 month, other amount), email, LinkedIn. Save shows every missing part in red at once; the button scrolls with the page.
- Tenant page: Call, WhatsApp, status (Looking / Found a home / Not interested), next call (date + why), a red "Ask: …" box while details are missing, "Homes for <name>" with Share (opens the share sheet already set to this tenant; "Sent" marks homes already shared), call notes, all details, Edit, Remove.
- Matching (own active homes, entire home only): rooms must match (2.5 BHK also fits 2 and 3; 4+ fits 4 and up), rent plus extra maintenance within budget plus stretch (over budget flagged), furnishing (unless Any), who can rent, pets, home free within 15 days of move-in (later flagged). Homes in the tenant's areas first.
- Language: after the welcome screens, before login: English, हिन्दी, తెలుగు. English continues; Hindi and Telugu show a small "coming soon" screen with "Continue in English". The choice is kept on the phone even after logging out.

Files: `lib/src/tk2/tk2_app.dart` (shell, Home, Properties tab, /language route), `tk2_today.dart` (new), `tk2_tenant.dart` (new: model + matching), `tk2_tenants.dart` (new: list, form, tenant page), `tk2_language.dart` (new), `tk2_store.dart` (tenants saved under `tenants`, language under its own key, tenants first in Share's recent people, sharing marks the tenant), `tk2_send.dart` (optional person to share with), `assets/design/nav-properties.svg`, `nav-tenants.svg`, tests `test/tk2/tk2_tenant_test.dart` (new) and `tk2_test.dart` (updated for the new Home).

Checks: `flutter analyze --no-pub` (no new issues; one older info in broker_desk_gate.dart), `flutter test test/tk2` 51 passed.

Simulator note: on the Mac, the iPhone 17 Pro simulator (iOS 26.5) refuses to open `com.trustkeyper.tk2` ("request was denied by service delegate (SBMainWorkspace)"); an earlier run showed a white screen with no Dart start. Not caused by this change; tracked separately.

```
AGENT RECORD – Change 98
id: CHG-098
date: 2026-12-06
repo: desicode-blip/Trustkeyper-Flutter
branch: staging   (never main)
app_dir: apps/flutter_app
entry: lib/main_tk2.dart
files:
  - lib/src/tk2/tk2_app.dart: Tk2Shell 5 tabs [Tk2Home, Tk2PropertiesTab, Tk2TenantsTab, Tk2Visits, Tk2Payments]; profile = pushed AccountProfilePanel; route /language; /login redirects to /language when store.language is empty
  - lib/src/tk2/tk2_today.dart: Tk2Task(kind,id,tag,name,reason,phone); tk2TodayTasks(store, onboardingOpen, now); Tk2TodayWork widget
  - lib/src/tk2/tk2_tenant.dart: Tk2Tenant (toJson/fromJson, missing, summary, brokerageFor, followUpDue); tk2MatchHomes; tk2AreaMatch
  - lib/src/tk2/tk2_tenants.dart: Tk2TenantsTab, Tk2TenantCard, Tk2TenantForm, Tk2TenantPage, tk2Call, tk2WhatsApp
  - lib/src/tk2/tk2_language.dart: Tk2LanguageScreen (keys lang-en/hi/te), Tk2LanguageSoon
  - lib/src/tk2/tk2_store.dart: tenants, tenant(id), saveTenant, removeTenant, markShared(phone, listingId); language + setLanguage (prefs key tk2_language, survives sign out); contacts lists tenants first; sendListing marks tenants
  - lib/src/tk2/tk2_send.dart: showTk2Send(..., to:) opens on "Share by"
backend: tenants are phone-only for now (not in Tk2Sync); Ajay to add a tk2Tenants collection later
not_changed: main app screens, routes outside TK2, Firebase rules
verification: flutter analyze --no-pub; flutter test test/tk2 (51 passed)
```

## Change 99 – Owner links from the phone open again
Date: 2026-12-07 · Commit: see `git log` on `staging` · Status: web app must be redeployed to trustkeyper-tk2-staging.web.app; phone part copied to the Mac

What & why: Every "add your house" link the broker sent to an owner showed "This link is no longer active. Ask your broker for a new one." The broker phone runs the demo build, which puts the details inside the link (`#owner-…`, and `#p-…` / `#deal-…` for tenants). The website at trustkeyper-tk2-staging.web.app is the backend build, which only accepted id links (`#i-…`, `#l-…`, `#d-…`) and called every other link "no longer active".

Behaviour
- The website now opens demo-phone links (`#owner-…`, `#p-…`, `#deal-…`) in demo mode, even on the backend site. Links already sent start working once the site is redeployed. Id links keep using the backend as before.
- Owner flow in demo mode: what we ask → sign up (demo code 123456, shown on screen) → house, rent, photos → keys → All done.
- All done (demo mode): new main button "Send details to <broker> on WhatsApp". It opens WhatsApp with the owner's name and number, house, address, rent and deposit, available from, number of photos, and who has the keys. New links carry the broker's number, so WhatsApp opens the broker's chat; older links let the owner pick the chat. Until sent, a banner says this is the last step and "Done" is the second button.
- Photos stay in the owner's browser in demo mode (WhatsApp text cannot carry them).

Files: `lib/main_tk2_web.dart` (no backend start for demo-phone links), `lib/src/tkweb/tkweb_app.dart` (`tkwPayloadLink`; owner link sets broker name and number), `lib/src/tkweb/tkweb_owner.dart` (send-to-broker button, `tkwOwnerDetailsText`), `lib/src/tk2/tk2_link.dart` (owner link adds `bp` = broker phone), test `test/tk2/tk2_owner_link_test.dart` (new).

Checks: `flutter analyze` on lib/src/tk2, lib/src/tkweb, main_tk2_web.dart (no issues); `flutter test test/tk2` 54 passed.

Deploy: `scripts/tk2-build.sh web staging` then `scripts/tk2-build.sh deploy-web` (needs `apps/flutter_app/tk2_cloud.json` and a Firebase login with access to trustkeyper-app-staging).

```
AGENT RECORD – Change 99
id: CHG-099
date: 2026-12-07
repo: desicode-blip/Trustkeyper-Flutter
branch: staging   (never main)
app_dir: apps/flutter_app
entry: lib/main_tk2_web.dart (web), lib/main_tk2.dart (phone)
files:
  - lib/main_tk2_web.dart: skip Tk2Cloud.start() when tkwPayloadLink(fragment)
  - lib/src/tkweb/tkweb_app.dart: tkwPayloadLink(fragment) = owner* | p-* | deal-*; #owner- sets Tk2Store.brokerName/brokerPhone from bn/bp
  - lib/src/tkweb/tkweb_owner.dart: TkwOwnerDone._sendToBroker (wa.me, session key sentToBroker); tkwOwnerDetailsText(listing, answers, name, contact)
  - lib/src/tk2/tk2_link.dart: tk2OwnerLink payload {bn, h, bp?}
backend: none; real fix is the phone on the backend build (invite links #i-) when Ajay connects it
not_changed: backend links, Firebase rules, main app
verification: flutter test test/tk2 (54 passed)
```

## Change 100 – Reminders that really go out, compact Today's work, Add tenant in 3 steps with area suggestions and a call assistant, keyboard closes on empty taps
Date: 2026-12-07 · Commit: see `git log` on `staging` · Status: ready to build on iPhone and simulator (Aman builds in Xcode)

What & why (Aman, 6–7 Dec): reminders ("Ask again", "Send a reminder") only showed "Message sent" and were locked for 2 hours; nothing went out. Home's "Today's work" took the whole screen. Add tenant was one long form, areas were free text, and agents asked for an assistant that fills the form while they talk to the tenant on speaker. The keyboard stayed open when tapping empty space.

Behaviour
- Sending the owner link: asks every time where to send it — WhatsApp, Text message (phone owners), Email or Gmail (email owners), Copy link (WhatsApp Business, a second WhatsApp or any app). The choice and the link are saved on the house.
- Reminders: "Ask <owner> again" and "Send a reminder" open that same app right away with the message and the link (button "Send on WhatsApp", etc.). "Send another way" asks again and remembers the new choice. The 2-hour lock is gone; the sheet shows when we last asked.
- Limits (iPhone): apps cannot see which WhatsApp or email accounts are on the phone. For email the account is picked in the Mail/Gmail "From" line; for a second WhatsApp (Business) use Copy link. Said on the picker.
- Today's work: one compact line "Today's work · N" with an arrow; tap opens the list (first 5, Show all). Nothing to do: "Today's work · 0 tasks", no message, no Share button.
- Keyboard: tapping any empty part of any TK2 screen closes it (once, at the app root).
- Welcome slides: the "Get started" button no longer animates its width (half-way widths wrapped the label and overflowed by 16 px).
- Add tenant in 3 screens like Add property: (1) Tenant and budget: name, number, budget (+ adjustable), areas; (2) The home they want: home or room, rooms, furnished, tenant type, move-in; (3) Good to have (all optional): people, work, food, pets, brokerage, email, LinkedIn. Next checks only that screen's boxes, all red at once. Back goes one screen back.
- Areas: suggestions from the 3rd letter (agent's own homes and tenants first, then Hyderabad areas from the Rental Desk list and known societies), "Add <typed>" for anything new, many areas as chips (x to remove). Saved as before ("A, B").
- Call assistant: "Assistant" switch in the Add tenant header. iPhone: listens with noise and echo removal (voice processing), writes the words live with Apple's speech service (on the phone when the iPhone supports it, so it works without internet), records the call audio and queues it for the TrustKeyper server (`tk2_call_queue`; nothing is uploaded yet — no server). Details fill in as they are heard; boxes the agent typed or picked are never overwritten; "Filled: …" lists what it filled. "Type or paste what was said" works everywhere (Android, simulator, after a call).
- Understanding (stand-in until the server AI): `tk2ExtractTenant` reads English, Hinglish and common Hindi/Telugu words: name, number, budget (25k / 25 thousand / pachees hazaar / 1.2 lakh, ranges become adjustable budget), BHK (do/teen BHK), home or room, furnished, family/bachelor/company, people, work, veg/non-veg, pets, move-in (immediately, next month / agle mahine, in 15 days, 1st January), known areas and societies.
- iPhone limit: during a normal phone call on the same iPhone, iOS gives the microphone only to the call; the assistant stops and says so ("Stopped by the phone call"). It works for a call on another phone on speaker, a laptop/WhatsApp-desktop call, or in person; or paste the notes. Android phones can listen during a speaker call (native part for Android comes with the server work).

Files: `lib/src/tk2/tk2_invite.dart` (tk2PickVia, tk2OpenVia, tk2OwnerContact), `tk2_app.dart` (root keyboard dismiss, tk2WireOwnerMessages, Today's work call), `tk2_today.dart` (compact), `tk2_tenants.dart` (3-step form, area picker, assistant), `tk2_assistant.dart` (new: extractor, listener channel, call queue, panel, toggle), `tk2_places.dart` (new: areas, societies, suggestions), `tk2_send.dart` (tk2SheetRow key), `features/broker/data/property_onboarding.dart` (via, inviteLink), `features/broker/presentation/onboarding_widgets.dart` (OnbOwnerMessages hooks, onbMessageOwner, OnbHeader.trailing), `onboarding_house_screens.dart` (Ask again / reminder send for real, no cooldown), `onboarding_start_screens.dart` (ask channel for email too, save via + link), `features/auth/presentation/auth_screens.dart` (welcome button width), `ios/Runner/AppDelegate.swift` (TK2ListenPlugin), `ios/Runner/Info.plist` (microphone + speech permission texts); tests `test/tk2/tk2_assistant_test.dart` (new), `tk2_tenant_test.dart`, `tk2_test.dart`.

Checks: `flutter analyze --no-pub lib/src` (no new issues); `flutter test test/tk2` 57 passed; full `flutter test`: the same 39 older failures before and after (goldens/layout tests), no new ones. Swift not compiled in the cloud (no Xcode) — first Xcode build checks it.

```
AGENT RECORD – Change 100
id: CHG-100
date: 2026-12-07
repo: desicode-blip/Trustkeyper-Flutter
branch: staging   (never main)
app_dir: apps/flutter_app
entry: lib/main_tk2.dart
files:
  - lib/src/tk2/tk2_invite.dart: tk2PickVia(context,{title,phone,email,current}) -> 'whatsapp'|'sms'|'email'|'gmail'|'copy'; tk2OpenVia(...) -> bool; showTk2OwnerInvite(..., email, current)
  - lib/src/features/broker/presentation/onboarding_widgets.dart: OnbOwnerMessages.send/link (set by tk2WireOwnerMessages); onbMessageOwner(context,item,owner,text,{ask}); onbDefaultVia; onbViaName
  - lib/src/features/broker/data/property_onboarding.dart: PropertyOnboarding.via, inviteLink (json 'via','inviteLink'); store.create(via:, inviteLink:)
  - lib/src/tk2/tk2_assistant.dart: tk2ExtractTenant(text,{now}) -> Tk2Heard; Tk2Listener.start/stop (MethodChannel 'tk2/listen', EventChannel 'tk2/listen/events'); Tk2CallQueue (prefs 'tk2_call_queue')
  - lib/src/tk2/tk2_places.dart: tk2Areas, tk2Societies, tk2PlaceSuggestions(typed, store, picked)
  - lib/src/tk2/tk2_tenants.dart: Tk2TenantForm steps 0..2 (_stepKeys), _areaPicker, _apply (never overwrites _touched)
  - ios/Runner/AppDelegate.swift: TK2ListenPlugin (AVAudioEngine + voice processing, SFSpeechRecognizer on-device when supported, .caf file in Documents/tk2-calls, interruption -> 'interrupted')
backend: Ajay to add upload of tk2_call_queue recordings + server transcription/extraction (same Tk2Heard fields); Android native listener
not_changed: main app flows (OnbOwnerMessages hooks are null there: reminders behave as before minus the 2-hour lock)
verification: flutter test test/tk2 (57 passed)
```

## Change 101 – Choose WhatsApp or WhatsApp Business when sending
Date: 2026-12-07 · Commit: see `git log` on `staging` · Status: ready to build on iPhone

What & why (Aman, 7 Dec): a phone can have both WhatsApp and WhatsApp Business; the agent picks which app sends the link or reminder.

Behaviour
- "Where should we send it?" shows "WhatsApp Business" next to "WhatsApp" when WhatsApp Business is on the iPhone. WhatsApp opens the regular app (`whatsapp-consumer://`, then `whatsapp://`, then wa.me); WhatsApp Business opens `whatsapp-smb://`. Reminders reuse the app picked last time.
- Copy link now reads "Paste in any other app"; the "From" line hint shows only for email owners.
- Android: wa.me lets Android ask which WhatsApp to use.

Files: `lib/src/tk2/tk2_invite.dart` (tk2HasWhatsAppBusiness, 'whatsapp-business' via), `lib/src/features/broker/presentation/onboarding_widgets.dart` (onbViaName), `ios/Runner/Info.plist` (LSApplicationQueriesSchemes + whatsapp-consumer, whatsapp-smb, googlegmail).

Checks: `flutter test test/tk2` 57 passed.

```
AGENT RECORD – Change 101
id: CHG-101
date: 2026-12-07
branch: staging   (never main)
files:
  - lib/src/tk2/tk2_invite.dart: via 'whatsapp-business' -> whatsapp-smb://send?phone=&text=; tk2PickVia is async (checks canLaunchUrl('whatsapp-smb://') on iOS)
  - ios/Runner/Info.plist: LSApplicationQueriesSchemes adds whatsapp-consumer, whatsapp-smb, googlegmail
verification: flutter test test/tk2 (57 passed)
```

## Change 102 – Stacked batch: share sheet, Send properties, tenant link, photos, BHK, area suggestions
Date: 2026-12-07 · Commit: see `git log` on `staging` · Status: ready to build on iPhone

What & why (Aman, 7 Dec): the ten changes kept stacked while the laptop was offline.

Behaviour
1. Add tenant "The home they want": Home or room, BHK and Furnished each take several picks ("Any" clears the other furnishing picks). Saved as "2 BHK, 3 BHK"; matching uses every pick.
2. Add tenant starts with a choice like Add property: "Add details myself" (picked) or "Send link to tenant" (number + optional name → app picker → message with a `#tenant-…` link). The tenant is saved in Tenants at once. The web form (name, number, home or room, BHK, furnished, budget, areas with suggestions, who will stay, move-in) sends a labelled WhatsApp message to the broker; pasting it in the assistant's Paste box fills every box exactly.
3. "Only for you" heading removed from Add tenant "Good to have".
4. Tenant page: "Send properties" is the main button (sheet of active homes, ones that suit first and ticked, one message for all picks, then the app picker). Call and WhatsApp are secondary; WhatsApp asks WhatsApp or WhatsApp Business when both are on the phone.
5. Add property "Area / locality" and "Society": suggestions as you type (own list + areas already used); a property keeps one area.
6. "Rooms" → "BHK" on Add property and Add tenant.
7. Add property Photos step: "Get a link to upload photos" (copy or send with any app). The `#photos-…` page lets anyone pick photos; in this demo build they are sent to the broker on WhatsApp, since nothing is stored online until Firebase Storage is on.
8. "Add photos" asks: Take a photo (camera) or Choose from the phone.
9. One common share sheet (`tk2ShareSheet`) for owner links, tenant links, property share and the photo link. Property share order: your tenants in the app (suits first, "Already sent" last) → Copy link → WhatsApp, WhatsApp Business, Text message, Email, Gmail. Without a number the apps open with no chat chosen.
10. Property message: no visit-fee line, tighter (title + area, furnishing · size · available, rent · deposit · brokerage, who can rent, link, broker). Demo links are deflated before base32 (marked by a leading "2"), about half as long; old links still open. Photos still need the server to travel.

Files: `lib/src/tk2/tk2_invite.dart`, `tk2_send.dart`, `tk2_listing.dart`, `tk2_link.dart`, `tk2_store.dart`, `tk2_tenants.dart`, `tk2_tenant.dart`, `tk2_assistant.dart`, `tk2_places.dart`, `tk2_app.dart`, `features/broker/presentation/broker_property_screen.dart`, `lib/main_tk2_web.dart`, `lib/src/tkweb/tkweb_app.dart`, new `lib/src/tkweb/tkweb_forms.dart`, `pubspec.yaml` (archive as a direct dependency, already in the lockfile via pdf), tests in `test/tk2`.

Checks: `flutter analyze lib/src lib/main_tk2_web.dart` clean (one old info in broker_desk_gate.dart); `flutter test test/tk2` 58 passed.

```
AGENT RECORD – Change 102
id: CHG-102
date: 2026-12-07
branch: staging   (never main)
files:
  - tk2_invite.dart: tk2ShareSheet(order: people|copy|apps|whatsapp), Tk2SharePerson, tk2MessagePreview; tk2PickVia wraps it (whatsappOnly); tk2OpenVia works with no number
  - tk2_send.dart: showTk2Share (moved from tk2_listing), tk2PeopleFor, tk2SendHomes (one message, marks each listing shared); old checkbox sheet removed
  - tk2_link.dart: tk2Pack/tk2Unpack (deflate + base32, '2' marker), tk2PhotoLink (#photos-), tk2TenantFormLink (#tenant-)
  - tk2_store.dart: shareText without visit fee; shareManyText
  - tk2_tenants.dart: Tk2TenantAddChoice; tenant page Send properties + WhatsApp app choice; multi-select chips; assistant splits multi values
  - tk2_assistant.dart: tk2ReadTenantForm (labelled lines, header 'My details for a home')
  - tkweb_forms.dart: TkwPhotoUpload, TkwTenantForm; tkweb_app.dart routes photos-/tenant- and unpacks packed links
verification: flutter test test/tk2 (58 passed)
```

## Change 103 – Owner and tenant links fill in the person's name and number
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging, web site not yet republished (batched with Aman's next instructions)

What & why (Aman, 9 Dec): when the broker sends a link to a house owner, the owner's login screen should already show the name and phone number the broker used. The owner can still change them, and the account is made with whatever number the owner confirms. Same for tenant links.

Also (8 Dec): the links site https://trustkeyper-tk2-staging.web.app was still the 13 Nov build, so every new link type showed "This link is no longer active". Republished from `f0493a2` with `scripts/tk2-build.sh web staging` + `deploy-web` (Firebase account info@trustkeyper.com has access to `trustkeyper-app-staging`). Republish the site whenever link or web code changes.

Behaviour
- Owner link (`#owner-…`): carries `yn` (owner name) and `yc` (the phone or email the broker sent it to). Login fills Full name and Phone (country code picked from the number), or switches to Email when the broker used email.
- Tenant home-search link (`#tenant-…`): also carries the tenant's phone; the form fills name and phone.
- Property links sent to a tenant from "Send to your tenants" / "Send properties" carry the tenant's name and number; the booking login fills them. Copy-link and plain app shares carry nobody.
- Deal links (`#deal-…`): the login fills from the deal's tenant or owner name and phone.
- Hints are not saved and never override someone already signed in on that browser.
- Backend invite links (`#i-…`) are unchanged (not used by the demo build).

Files: `tk2_link.dart` (tk2ForWhom, new optional args), `tk2_store.dart` (ownerLink, shareText, shareManyText), `tk2_send.dart`, `tk2_tenants.dart`, `tkweb_session.dart` (hintName, hintContact, hintFrom, hintPhone), `tkweb_auth.dart` (TkwSignUp prefill), `tkweb_app.dart`, `tkweb_forms.dart`, test in `test/tk2/tk2_test.dart`.

Checks: `flutter analyze lib/src/tk2 lib/src/tkweb test/tk2` clean; `flutter test test/tk2` 59 passed.

```
AGENT RECORD – Change 103
id: CHG-103
date: 2026-12-09
branch: staging   (never main)
needs: web republish (hosting:tk2, trustkeyper-app-staging, as info@trustkeyper.com) + next TestFlight build for the app side
verification: flutter test test/tk2 (59 passed)
```

## Change 104 – iPhone app on the staging server; photo link uploads to the house; owner "All done" without WhatsApp
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging; needs Firebase setup, rules + web deploy and a TestFlight build

What & why (Aman, 9 Dec): (a) the photo-upload link page gets "Upload" as the main button, an "Add more" tile right next to the photos, and a 10 MB limit for the whole upload; uploaded photos must show up in the broker's Add property journey and on the property by themselves. (b) The owner's "All done" screen has no main button and no "Send details on WhatsApp": "Upload documents now" (secondary), then "Done" (text). (c) Decision (Aman, 9 Dec): the TestFlight app moves from the offline demo to the staging server (`trustkeyper-app-staging`), so owner details and photos arrive without WhatsApp.

Behaviour
- iOS `tk2` flavor now uses bundle `com.trustkeyper.tk2` (the TestFlight app in Sumit's team). `Tk2Cloud` expects that bundle by default. A staging Firebase iOS app for `com.trustkeyper.tk2` must exist; its `GoogleService-Info.plist` goes to `ios/Runner/GoogleService-Info-TK2.plist` (git-ignored) and its encoded app ID to `TRUSTKEYPER_FIREBASE_AUTH_SCHEME` in `ios/Flutter/TK2.xcconfig` (phone sign-in reCAPTCHA callback).
- Photo link with the server: "Get a link to upload photos" creates `tk2PhotoDrops/{id}` (broker, house, 7 days) and shares `#u-<id>-<packed title/broker>`. The page uploads each photo (no sign-in) to Storage `tk2/drops/<id>/`. The open listing form checks every 5 s and adds new photos to the grid; otherwise the app adds them to the house within a minute (max 10 photos). Each photo is taken in once (`seen`).
- Photo page: tiles with remove (x), "Add photos"/"Add more" tile in the grid, "x MB of 10 MB used", files over the 10 MB total are left out with a note, primary "Upload N" with loading, then "Uploaded". Demo links (`#photos-`) still hand over through WhatsApp. Photos only for now (videos need a player on the property page).
- Owner "All done": WhatsApp send removed in both builds; "Upload documents now" shows in both. The documents screen is still a placeholder (files are not stored yet).

Rules (additive, `trustkeyper-app-staging`): Firestore `tk2PhotoDrops` (broker creates/reads/marks seen; expiry ≤ 8 days); Storage `tk2/drops/{dropId}/{file}` (public get; anyone creates an image ≤ 10 MB while the drop is open; only the broker lists/deletes). Deploy by merging these blocks into the LIVE staging rules (live differs from the repo outside TK2), not by deploying the repo files as-is.

Files: `tk2_cloud.dart`, `tk2_sync.dart`, `tk2_store.dart`, `tk2_link.dart`, `tk2_listing.dart`, `tkweb_app.dart`, `tkweb_forms.dart`, `tkweb_owner.dart`, `ios/Runner.xcodeproj/project.pbxproj`, `tk2_cloud.example.json`, `firestore.rules`, `storage.rules`, `functions/rules-test/tk2.test.mjs`.

Checks: `flutter analyze lib/src/tk2 lib/src/tkweb lib/main_tk2_web.dart test/tk2` clean; `flutter test test/tk2 test/recipient_web_persistence_test.dart` 65 passed; `functions/rules-test/tk2.test.mjs` on the emulators 10/10 (new: photo upload link).

```
AGENT RECORD – Change 104
id: CHG-104
date: 2026-12-09
branch: staging   (never main)
needs: Firebase iOS app com.trustkeyper.tk2 (staging) + plist + auth scheme; merge rules into live staging rules and deploy (as info@trustkeyper.com); republish hosting:tk2; TestFlight build with flavor tk2
verification: flutter test (65), rules emulator tests (10)
```

Change 104 follow-up (2026-12-09): staging already has the iOS app "TrustKeeper 2 Staging" for `com.trustkeyper.tk2` (`1:882743913919:ios:0e6387885a884e92d4c50a`); `TK2.xcconfig` auth scheme now points at it.

Change 104 follow-up 2 (2026-12-09, from the first `tk2` archive on the Mac): the three `*-tk2.xcconfig` file references now point at `Flutter/` (the archive failed looking in `ios/`); `AppFrameworkInfo.plist` gets `MinimumOSVersion` 15.0 and `Info.plist` `ITSAppUsesNonExemptEncryption` false (both needed for App Store Connect upload, as in builds 2026120802/03); the `tk2` flavor's home-screen name is "TrustKeeper 2".

## Change 105 – Profile → Reminders, and "My Properties" for managed houses
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging; goes into the next TestFlight build (no rules or web change)

What & why (Aman, 9 Dec): (a) a Reminders section in Profile listing everything the app reminds the broker about, all pre-selected: rent collection from tenants (can be marked paid any time; not paid or not updated after the 5th → a task in Today's work), payment collection from owners, rent agreement renewal. (b) In Properties, a "My Properties" area for houses whose owner signed us as property manager, holding their repair and maintenance requests and all the management work, built completely.

Behaviour
- Profile → **Reminders** (bell row, between Bank and Language): six switches, all on: Rent collection from tenants · Payment collection from owners (our management fee) · Rent to send to owners (when we collect rent) · Rent agreement renewal · Repair and maintenance requests · House check-up every 6 months. "Rent is late after" chips (1st–15th, default 5th) and "Remind me about renewal" 30/60/90 days (default 60).
- **Properties tab**: segmented "All properties | My Properties · N". My Properties lists managed houses: tenant, pills (rent paid / due / late, open repairs, renew in N days) and a one-tap "Mark <month> rent paid · ₹".
- **Add a managed house**: pick one of your properties (title, address, owner, rent and the tenant of an open deal come along) or type one in; tenant, rent, due day, agreement start/end (end = 11 months by default), date the owner signed us; Confidential · only for you panel: owner name/phone, management fee (% of rent, fixed, none), "I collect the rent and send it to the owner". Also from a property's ⋯ menu: "Owner signed us to manage it" / "Open in My Properties".
- **Managed house page**: tenant and owner (Call, WhatsApp); this month's Rent / Your fee / Rent to owner with Mark paid · received · sent (amount, date, note; tap Done to undo); earlier months as chips (3, or 12); rent agreement with days left and **Renew** (new 11-month agreement, same rent / +5% / +10%, logged); **Repairs and maintenance**: add request (what, kind, who reported, details), steps Request → Owner OK → Work booked → Fixed (bill, who pays) → Closed, with "Small job, no approval", "Owner said no", "Still not working", log; **Management work** log (check-up, owner update, document, keys, note); Confidential panel; ⋯ Edit details / Stop managing.
- **Today's work** (after deal steps): rent not marked paid after the late day (earlier unpaid months add up), fee not received, rent to send to owner, renewal within the window (or ended), every open repair with its next step (opens the repair), check-up due. Each follows the Reminders switches.
- Storage: on the phone and, with the server on, in the broker's profile doc `tk2Brokers/{uid}` (`reminders`, `managed`); no new collections or rules. Repair photos are not stored yet.

Files: new `lib/src/tk2/tk2_manage.dart` (rules/data), `lib/src/tk2/tk2_manage_screens.dart` (screens); `tk2_store.dart`, `tk2_today.dart`, `tk2_app.dart`, `tk2_designs.dart`, `features/account/presentation/account_screens.dart` (bell glyph); test `test/tk2/tk2_manage_test.dart`.

Checks: `flutter analyze` (only the existing broker_desk_gate.dart info); `flutter test test/tk2` 81 passed (11 new).

```
AGENT RECORD – Change 105
id: CHG-105
date: 2026-12-09
branch: staging   (never main)
needs: next TestFlight build (flavor tk2); nothing on Firebase
verification: flutter test test/tk2 (81 passed)
```

## Change 106 – Property onboarding kept apart from rent agreement preparation; new "Setting up" screen
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging; goes into the next TestFlight build

What & why (Aman, 9 Dec): the owner onboarding link and the broker's "Setting up" screen mixed property onboarding with the rent agreement (Aadhaar, old tenant agreement, bank, agreement, signing). Onboarding a property asks only what is needed to list the house. Agreement papers are asked later, when a tenant blocks the house and the rent agreement is made.

Rule (two stages)
- Stage 1, onboarding (owner link): owner info (name, phone, email), property info (full address and house details), rent info (expected rent and deposit), keys and visits.
- Stage 2, rent agreement preparation (only after a tenant blocks the house): Aadhaar, bank details, any old tenant agreement, agreement draft and signing.

Behaviour
- `PaperKeys.all` = address, phone, email, rent and deposit, keys; `PaperKeys.personal` = phone, email; new `PaperKeys.agreement` = aadhaar, bank, tenantAgreement (never in onboarding). Old saved requests drop stage-2 papers on load. Same-owner carry-over copies phone and email only.
- Owner start screen "We will ask for these": address, phone, email, rent and deposit, keys, plus a note that Aadhaar, bank and old agreement come only at rent agreement time.
- TK2 broker "Setting up" screen (after sending the owner link) is the new `Tk2OwnerSetupScreen`: title "Waiting for <owner>" / "Owner added the house"; four sections with Received/Waiting: Owner details, Property details, Rent details, Keys and visits; footer "Check and share" (once the owner added the house) or Remind + Call; "Stop this request". No Aadhaar, agreement or signing steps. The main app keeps `PropertySetupScreen`.
- Today's work shows an owner onboarding task only when the owner has added the house ("<name> added the house. Check and share it").

Files: new `lib/src/tk2/tk2_owner_setup.dart`; `tk2_app.dart`, `tk2_today.dart`, `tk2_sync.dart` (`listingForInvite`), `core/routing/app_router.dart` (`setup:` builder), `features/broker/data/property_onboarding.dart`, `features/broker/presentation/onboarding_start_screens.dart`; test `test/property_onboarding_test.dart` updated to the stage-1 papers.

Checks: `flutter analyze` (only the existing broker_desk_gate.dart info); `test/tk2` + `test/property_onboarding_test.dart` all pass; full suite: the same 39 old golden/visual failures as before, none new.

```
AGENT RECORD – Change 106
id: CHG-106
date: 2026-12-09
branch: staging   (never main)
needs: next TestFlight build (flavor tk2); no rules change
verification: flutter test test/tk2 test/property_onboarding_test.dart (all passed)
```

## Change 107 – Server owner and tenant links fill in the name and number again
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging; needs the web site redeployed and a new TestFlight build

What & why (Aman, 9 Dec): an owner link from the TestFlight app opened with an empty name and phone. Change 103 put the name and number only into demo links (#owner-…, #p-…). The TestFlight app runs on the server and sends #i-ID / #l-ID links, which carried nothing, and the saved invite can only be read after sign-in.

Behaviour: server links now end with "-<pack>" holding the recipient's name ('yn') and phone or email ('yc'), the same data demo links carry: `#i-<invite id>-<pack>`, `#l-<listing id>-<pack>`. The web site reads the tail and fills the login (name and number stay editable). Links without a tail, including all links sent before this build, still open but without pre-fill.

Files: `lib/src/tk2/tk2_link.dart` (`tk2ForWhomTail`), `lib/src/tkweb/tkweb_app.dart`; test in `test/tk2/tk2_test.dart`.

```
AGENT RECORD – Change 107
id: CHG-107
date: 2026-12-09
branch: staging   (never main)
needs: web redeploy (scripts/tk2-build.sh web staging + deploy-web) AND new TestFlight build (the broker app writes the link)
verification: flutter test test/tk2 (all passed)
```

## Change 108 – Add property / "Your house": no subtitle on the form steps, header hides while scrolling on phones
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging; web + next TestFlight build

What & why (Aman, 9 Dec, owner web "Your house"): remove "Tell us about the property." and give the fields the most space; the header holds only the back button and title, slides up while swiping up and comes back on a swipe down (phones).

Behaviour: in the shared Onboard property screen (broker app and owner web), steps 3 and 4 have no line under the heading. On screens under 600 px wide the header collapses (200 ms) on an upward swipe once the form has moved, returns on any downward swipe or at the top, and shows again on every new step. Bottom Back/Next bar unchanged.

Files: `lib/src/features/broker/presentation/broker_property_screen.dart`; `test/broker_property_test.dart` (expects no subtitle).

```
AGENT RECORD – Change 108
id: CHG-108
date: 2026-12-09
branch: staging   (never main)
verification: flutter test test/broker_property_test.dart test/tk2 (all passed)
```

## Change 109 – Owner web: "Save and submit", clear submit errors, iPhone photos, header hides on every step
Date: 2026-12-09 · Commit: see `git log` on `staging` · Status: on staging; web redeploy needed (owner pages); header part also in the next TestFlight build

What & why (Aman, 9 Dec): as the owner, the last step (Keys) failed with "We could not send the house details" and the button read "Send to Aman"; the Keys header still had a subtitle.

Behaviour
- Keys step button: "Save and submit" (check icon).
- A failed submit now says why: link lost after a page reload (open the link again; answers are kept), no internet, a photo that could not be uploaded, or the error text itself. The error is also printed to the browser console (`owner submit failed: …`).
- Photo type: iPhone HEIC photos (ftyp brand heic/heix/mif1…) were typed as `video/mp4`, which the Storage rule refuses (images only). They are now `image/heic`.
- No subtitle on the owner web "Owner details" and "Keys" steps.
- `OnbPage` (all onboarding pages, both apps and the owner web): the header hides on an upward swipe on phones (< 600 px) and returns on a downward swipe or at the top, via the new `OnbHideOnScroll`.

Files: `lib/src/tkweb/tkweb_owner.dart`, `lib/src/tk2/tk2_cloud.dart`, `lib/src/features/broker/presentation/onboarding_widgets.dart`.

Checks: `flutter analyze` (only the old broker_desk_gate.dart info); full suite 631 tests, the same 39 old golden/visual failures, none new.

```
AGENT RECORD – Change 109
id: CHG-109
date: 2026-12-09
branch: staging   (never main)
needs: web redeploy; next TestFlight build for the OnbPage header
```

## Change 110 – Tenant link form like "Add details myself", answers land in the app; tenant Status dropdown with Rental Desk questions
Date: 2026-12-13 · Commit: see `git log` on `staging` · Status: on staging; needs Firestore rules merge + web redeploy + TestFlight build

What & why (Aman, 10 Dec, stacked for Sunday): the tenant's link form looked and worked unlike "Add details myself", ended in "Send to Aman on WhatsApp", and the broker could edit while waiting. Status chips should be a dropdown, and Found a home / Not interested should ask the Rental Desk's questions.

Behaviour
- Tenant web form (`#t-<link id>-<pack>`): same three screens, boxes, red checks and batching as the broker's form, in the tenant's words ("You and your budget", "The home you want", "A little more about you"). The welcome line scrolls with the page and the header hides on scroll. Name is filled (editable); the number is the one the broker typed, locked; "Add another number" is optional. Button "Send my details" writes the answers to `tk2TenantLinks/{id}`; the broker's app takes them in by itself. Cancelled link: "This link is no longer open". Demo build keeps the WhatsApp message.
- Broker, after "Send link to tenant": tenant page shows Details first with a waiting spinner ("Waiting for Ravi to add their details…"), no Edit, no "Ask Ravi" box, no matching. Buttons: "Cancel link and add manually" (cancels the server link, opens Edit tenant) and "Send the link again". List card shows "Waiting for their details". When the answers arrive the tenant fills in and a note is added.
- Status: a "Status" dropdown (Still looking / Found a home / Not interested). Found a home or Not interested opens the Rental Desk's "Where did the tenant go?" questions: reason (through us / elsewhere; stopped searching / not sure-other), moved in from, where, monthly rent, notes, all optional, with "Skip questions". Saving sets the Rental Desk's 10-month check-back call (from the move-in date, else today), shown in Today's work. Cancelling keeps the old status. Back to Still looking clears that check-back.

Files: `lib/src/tk2/tk2_tenant.dart`, `tk2_tenants.dart`, `tk2_store.dart`, `tk2_sync.dart`, `tk2_link.dart`, `lib/src/tkweb/tkweb_tenant_form.dart` (new), `tkweb_forms.dart`, `tkweb_app.dart`, `firestore.rules` (new `tk2TenantLinks` block), `test/tk2/tk2_tenant_link_test.dart` (new).

Deploy: merge only the new `tk2TenantLinks` block into the LIVE staging rules (no sign-in get; one-time tenant update while 'waiting'; broker cancels/takes), then `scripts/tk2-build.sh web staging` + deploy-web, then TestFlight.

Checks: `flutter analyze` (only the old broker_desk_gate.dart info); `flutter test test/tk2` 76 passed.

```
AGENT RECORD – Change 110
id: CHG-110
date: 2026-12-13
branch: staging   (never main)
needs: rules merge (tk2TenantLinks), web redeploy, TestFlight build

## Change 111 – Plan tab (calendar) replaces Visits; managed houses get their own reminders, documents and tenant history
Date: 2026-12-13 · Commit: see `git log` on `staging` · Status: on staging; next TestFlight / Xcode build

What & why (Aman, 10 Dec, stacked for Sun 13 Dec): rename Visits to Plan; move the money cards to Profile; Plan is a simple Google-Calendar-like view of everything to do, mostly filled in by the app; "Managed by me" houses get inspection, rent, renewal and TDS reminders plus a document store and tenant history; Profile gets Notifications choices.

Behaviour
- Bottom bar: Home · Properties · Tenants · Plan · Payments. Plan: Week/Month grid with dots on busy days, Today button, the chosen day's list, "Coming up · next 2 weeks" under today, Search (a year back and ahead), Add task (title, day, optional time, optional managed house, note). Settings icon opens Reminders.
- Calendar items made by the app: visits, own tasks, rent and fee on each house's rent day (tap = mark paid), inspections at the house's chosen gap (overdue sits on today; tap = mark done, optional WhatsApp report to owner), renewal talk N days before the agreement ends and the end day, TDS certificate dates (15 Feb/Jun/Aug/Nov) for houses where the tenant cuts TDS. Kinds turned off in Reminders are not shown.
- Today's work on Home also lists own tasks due today or left from earlier ("My task"), inspections at the chosen gap, and TDS certificates due.
- Profile: "Held for you" / "Yours" cards under the name (new optional `header` on `AccountProfilePanel`), and a Notifications row (what pings the phone + morning ping hour). The choices are saved; the phone pings themselves still need local/push notifications wired (no notification plugin in this build).
- Property page: a pill "Finding a tenant · tap if you manage it" / "Managed by me"; menu item "Mark as managed by me". A newly added managed house asks "What should I remind you for this house?" (inspect weekly/monthly/quarterly/6 months/yearly/off, report to owner, tenant cuts TDS). The same controls are on the house page.
- House page → Documents: owner block in the green Confidential panel (name, phone, email, address; Aadhaar, ownership proof, bank for rent credit/cancelled cheque, previous agreement, PM agreement), tenant now (rent agreement, move-in photos, move-out photos, Aadhaar, PAN), "Tenant moved out" (tenant + their papers go to Tenant history with stay, rent and total rent paid; house becomes empty), Tenant history with Add past tenant. Files (photo, gallery, PDF) upload to `tk2/people/{uid}/managed/{houseId}/` (existing private storage rule; no rule or function change), or stay on the phone when the server is off.

Files: new `lib/src/tk2/tk2_plan.dart`, `lib/src/tk2/tk2_plan_screens.dart`, `test/tk2/tk2_plan_test.dart`; changed `tk2_manage.dart`, `tk2_manage_screens.dart`, `tk2_store.dart`, `tk2_today.dart`, `tk2_app.dart`, `tk2_designs.dart`, `features/account/presentation/account_screens.dart`, TK2 tests for the tab rename.

Checks: `flutter analyze lib/src/tk2` clean; `flutter test test/tk2` all passed. Full-suite failures in design_layout/broker_document_states are the same on staging without this change.

```
AGENT RECORD – Change 111
id: CHG-111
date: 2026-12-13
branch: staging   (never main)
needs: next Xcode/TestFlight build; phone notifications still to wire
```

## Change 112 – Profile → "Bank for my money": bank account, UPI ID or UPI QR
Date: 2026-12-13 · Commit: see `git log` on `staging` · Status: on staging; next Xcode/TestFlight build

What & why (Aman, 10 Dec, stacked for Sun 13 Dec): the TK2 page only said "Bank not added". Complete it from the main TrustKeyper app's bank step (Bank: account no. + IFSC, or UPI ID) so a broker can add where his money goes by bank, UPI ID or a QR photo, covering the edge cases.

Behaviour
- Profile row "Bank for my money" now opens the TK2 page (`Tk2PayoutScreen`); its line shows the main way ("HDFC Bank · ending 6789" / "UPI · ravi@ybl" / "Not added yet · bank, UPI ID or QR").
- Empty page: green "Confidential · only for you" panel with three choices like the main app's tiles: Bank account (marked Best), UPI ID, UPI QR.
- Bank form: Savings/Current; name on account (pre-filled with the broker's name); account number hidden with show/hide, typed twice (9–18 digits, not all zeros, must match); IFSC upper-cased, 11 characters, 5th is 0; when complete it is looked up (ifsc.razorpay.com) and shows bank + branch, city. Unknown IFSC → red in place; lookup offline → a Bank name box appears. All errors at once, in place. Name not like the broker's → "Is this account yours?" confirm. Same account already saved → error.
- UPI ID form: lower-cased, no spaces, must be like name@handle; optional name; duplicate check.
- UPI QR: gallery screenshot or camera photo → read on the phone (pure-Dart zxing2 + image, in a background isolate; tries resized and inverted) → must be a `upi://pay` QR with a valid `pa`. Not readable / not UPI → explains and offers Try again. Fixed-amount QRs: note that only the UPI ID is kept. Then the UPI form opens pre-filled ("Check your UPI ID") and is saved marked "From your QR". The image itself is not uploaded.
- Saved list: cards with masked number (•••• last 4), IFSC/holder, "Main · money comes here", "Not verified yet", menu: Edit, Make it my main, Show my QR (UPI: QR generated from the ID), Remove (confirm; says where money goes next; removing main promotes the next). Up to 4 ways. Leaving a form with typed changes asks first.
- Saved in the broker profile (`account.payout` = {primary, methods[]}, synced to `tk2Brokers/{uid}`, owner-only rule); `bankName`/`bankAccountLast4` kept in step for the main app's fields. Nothing is marked verified (penny-drop/UPI check comes with the payouts backend).

Files: new `lib/src/tk2/tk2_payout.dart`, `test/tk2/tk2_payout_test.dart`; `tk2_app.dart` (opens the page); `features/account/presentation/account_screens.dart` (optional `onBank` + `bankSubtitle` on `AccountProfilePanel`; main app unchanged); `pubspec.yaml`/`pubspec.lock` (+`zxing2` 0.2.4, `image` now direct; pure Dart, no pods).

Checks: `flutter analyze` (only the old broker_desk_gate.dart info); `flutter test test/tk2` 96 passed (13 new, including decoding real QR pictures). `account_screens_test` golden failures are the same on staging without this change.

```
AGENT RECORD – Change 112
id: CHG-112
date: 2026-12-13
branch: staging   (never main)
needs: next Xcode/TestFlight build (pub get picks up zxing2); payouts backend to verify accounts later
```

## Change 113 – Short property links with a photo preview, per-tab Edit, tap the photo to change photos, headline WhatsApp message (PRs 3, 4, 5)
Date: 2026-12-13 · Commits: `bd1854f`, `c854857`, `755335c` (PR 3), `e352e69` (PR 4), `d850e7c` (PR 5) · Status: on staging; website published 13 Dec from `755335c`; `tk2Preview` needs a redeploy for PR 5's preview text

Recorded on 14 Dec (these PRs had no changelog entry).

Behaviour
- Property links are short: `https://trustkeyper-tk2-staging.web.app/p/<listingId>[/<phone base36>]`; the web app reads them as `#l-`. Before a link goes out the house must be active and saved on the server (`Tk2Sync.ensureOnline`), so tenants no longer see "This link is no longer active".
- WhatsApp preview: new public function `tk2Preview` (asia-south1). Hosting sends `/p/**` to it; it returns index.html with og: tags (headline + first photo). Off-market or missing houses get the plain card. The site's own meta description is stripped.
- Message (`Tk2Store.shareText`, `shareManyText`, new `Tk2Listing.headline`): "🏠 *2 BHK for ₹X in <society>*", area, furnishing, available, "👉 *Know more:* <link>", broker. Deposit, brokerage, size and rules are on the page. "Hi <name>," when sent to one tenant.
- Property page: "Customers see" tab has "Edit what customers see"; "Only you" tab has "Edit only-you details" (confidential step only, now with flat/house number). Full address shows each part once.
- Tap the property photo ("Change photos" / "Add photos" chip) → listing form with only the Photos step (`/listing/<id>?only=photos`). Example property stays read-only.
- `TkTapAwayKeyboard` shared by the TK2 app, the main app and the web app.

Files: `lib/src/tk2/tk2_store.dart`, `tk2_listing.dart`, `tk2_link.dart`, `tk2_sync.dart`, `tk2_send.dart`, `tk2_designs.dart`, `tk2_app.dart`, `lib/src/core/widgets/tap_away_keyboard.dart`, `lib/src/app.dart`, `lib/main_tk2_web.dart`, `lib/src/tkweb/tkweb_app.dart`, `functions/index.js`, `functions/tk2.js`, `functions/tk2-callables.js`, `functions/test/tk2-preview.test.js`, `firebase.tk2.json`, tests in `test/tk2`.

Checks (from the PRs): `flutter test test/tk2` 100 passed; functions `npm test` 265/265.

AGENT RECORD – Change 113
needs: `tk2Preview` redeploy on staging if not done after `d850e7c`; next TestFlight build

## Change 114 – Photos show again, Today's work day by day, loud bell for a new visit, paper upload locked
Date: 2026-12-20 · Branch: `claude/project-thread-uf9pfo`

Asked by Aman after testing build 47.

Behaviour
- Uploaded photos show on the property page and Home card. The phone treated the photo's web address as a file on the phone (`Tk2Photo`).
- Tenant link (web app): the photo bucket sends no CORS header, so the browser could not read the photo. The page now falls back to an `<img>` element, which needs none. Needs a website publish.
- Add new property: "Upload sale deed" and "Upload old rent agreement" are greyed with a lock and "Coming soon". Set `_papersOpen` to true in `broker_property_screen.dart` to open them. The main app shares this screen.
- Home "Today's work" is open when there are tasks and collapsed at 0 tasks; the heading opens or closes it. Date on the left, level with its lines, one line per visit or task, timed ones first. The arrow at the bottom goes to the next day, and back. The Plan tab is unchanged.
- New visit: a loud bell (also on silent), a vibration and a banner with "Open", while the app is open or when it is next opened. Off with Profile → Notifications → Visits. Android uses the system alert sound.

Not done: a notification while the app is closed. It needs push on the `com.trustkeyper.tk2` app ID, an APNs key in the staging Firebase project, the phone's token saved for TK2 brokers, and a server function on new `tk2Visits`.

Files: `lib/src/tk2/tk2_widgets.dart`, `tk2_today.dart`, `tk2_plan_screens.dart`, `tk2_store.dart`, `tk2_app.dart`, `tk2_alert.dart`, `ios/Runner/AppDelegate.swift`, `assets/sounds/new-visit.m4a`, `lib/src/features/broker/presentation/broker_property_screen.dart`.

## Change 115 – Every link sent books a new visit; warning before sending a visited home again
Date: 2026-12-20 · Branch: `claude/project-thread-uf9pfo`

Asked by Aman after testing build 49.

Behaviour
- The tenant page kept one visit per home, so a second link to the same home opened the old visit. Every link made by the broker app now carries its own mark (`?s=<time made>`). A link newer than the one last booked with shows "Book a visit" again. The same link, an older one or one without a mark still opens the known visit. A home whose deal has started still shows "See your move-in".
- The visit page also lists other visits to the same home that are still to come, with their codes.
- Broker: sending a home to a person (same last 10 digits) who already has visits to it first asks "Send again?", with how many, the dates and whether they came. "No" stops, "Yes, send" goes on. Cancelled visits don't count. Sharing without picking a person can't be checked.
- No change to rules or functions. The tenant side needs a website publish; links with a mark also open on the site published before it.

Files: `lib/src/tk2/tk2_link.dart`, `tk2_send.dart`, `lib/src/tkweb/tkweb_session.dart`, `tkweb_tenant.dart`, `lib/main_tk2_web.dart`. Tests: `test/tk2/tk2_send_again_test.dart`.

## Change 116 – Admin portal for brokers (web, `#admin`)
Date: 2026-12-22 · Branch: `staging` · Details: `docs/ADMIN-PORTAL.md`

Asked by Aman: one simple web tool that shows payouts, discrepancies, requests, and every broker's profile, papers and activity, built on the existing admin panel.

Behaviour
- Opens after the existing admin login. The old panel is unchanged, under "Old app tools".
- Home: what needs doing, urgent first, then money totals and the visits of today and tomorrow.
- Brokers: search, "Our staff" or "Outside" (a label only, money rules are the same), and a page each with Money, Requests, Homes, Papers, History and Controls.
- Money: every payment with a receipt: customer paid, bank fee, returned, kept, broker gets. If TrustKeyper paid the fee itself it reads "TrustKeyper added".
- Problems: about 30 checks worked out from the records on every load. Money problems close only when the records agree.
- Pause money and Stop new bookings per broker, with a reason. Both are enforced on the server.
- Every change and every paper opened is written to `adminAuditLogs`.

Live on staging since 22 Dec (functions and web). No rules or index change.

Files: `lib/src/features/admin/**/broker_portal*.dart`, `lib/src/tkweb/tkweb_admin.dart`, `lib/main_tk2_web.dart`, `functions/backend/{api,domain/admin,infrastructure/repositories}`. Tests: `test/admin/`, `tests/backend/unit/test_admin_portal.py`.

## Change 117 – Admin portal: log in with Google
Date: 2027-01-01 · Branch: `staging`

Asked by Aman: a Google option next to email and password on the admin login.

- "Continue with Google" shows only on the web admin portal (`#admin`). The main app's admin login is unchanged.
- It opens only for a `users/{uid}` whose `roles` contain `admin`. Anyone else is signed out again with a plain message.
- No phone code after Google, even when a phone is linked. Email and password still ask for it.
- Needs the Google provider switched on in Firebase Authentication. No server, rules or index change.

Files: `lib/src/features/admin/presentation/admin_auth_screen.dart`, `lib/src/tkweb/tkweb_admin.dart`. Test: `test/admin/tkweb_admin_test.dart`.

## Change 124 – Delete account works from a normal login (staging app)
Date: 2026-12-31 · Branch: `claude/project-thread-xizp5x` (from staging `956a446`)

Asked by Aman: delete the account after one more final confirmation, and really delete it.

Problem: deletion needs a login under 4 minutes old. Otherwise "Yes, delete" was greyed out with "log in again" and no way to do that there.

Behaviour (TK2 staging gateway only; the profile page and its link are unchanged)
- An old login can go on to the last step. There a 6-digit code goes to the account's own number, then the tick and "Delete account". If the check expires, the code is asked again.
- Deleted: homes, home photos, photo links and their photos, tenant form links, owner invites, tenants, tasks, managed homes, profile, login, and the data on the phone.
- Kept: visits, deals and payments (rules forbid deleting them), and photos an owner uploaded through an invite.
- Blocked while a visit is booked, sync is unfinished or (new) a deal is neither ended nor at "living".
- A deletion cut off half-way can be tried again.

Not changed: the live app (`FirebaseAccountGateway`, `closeAccount`). It pauses the login for possible restoration, keeps the records, still needs a recent login, and does not look at `tk2*` homes, booked visits or visit payouts.

Files: `lib/src/tk2/data/broker_relogin.dart` (new), `broker_closure.dart`, `lib/src/tk2/tk2_sync.dart`, `tk2_account.dart`, `tk2_cloud.dart`, `lib/src/features/account/data/account_gateway.dart`, `presentation/account_screens.dart`. No rules or functions change.

Checks: `flutter analyze` clean. `flutter test`: 670 passed; 31 picture tests fail on Linux with the same differences on `956a446`. `Tk2AccountGateway.close` run against the Auth, Firestore and Storage emulators with the repository's rules, on a throwaway account. Not yet run on an iPhone or on the staging server, whose rules may differ from the repository's.

## Change 118 – One OTP sign-up, no unlock screen, onboarding when money is involved
Partly replaced by Change 121: its server changes were taken back out, and email login is a full choice again.

Date: 2026-12-31 · Status: built and tested in code, not on a phone; server and rules not deployed

What & why: Aman asked for one phone number and one OTP at sign-up, no email step, the name asked once, no "Unlock your broker account" screen, and a Washkrew-style onboarding that is asked for only when money or a house owner is involved.

Behaviour
- Sign-up: phone, OTP, name (once), role. Email login stays as a small link for people who already use it.
- A signed-in broker opens the app at once. Only rejected or paused accounts are kept out.
- Banner on Home and Payments until onboarding is complete: Aadhaar front and back, selfie, bank. Each step moves to the next. Unclear photos are caught on the phone.
- Sending anything to a house owner, or a property link to a tenant (it takes paid bookings), opens the onboarding until Razorpay has verified the bank.
- The first bank no longer needs a login newer than 15 minutes, so the sign-up OTP is enough. Changing a bank still does.

Release order: deploy functions and Firestore rules to `trustkeyper` BEFORE installing a build with this change. An older server still refuses brokers who are not approved.

Consequence: team approval is no longer needed to use the app or receive visit payouts. Reject or pause an account in the admin panel to stop it.

Open
- The "Verifying you're not a robot" page: Firebase project `trustkeyper` has no APNs key or certificate for `com.trustkeyper.mobile` (checked in the console, 31 Dec). Without one, iPhone phone login falls back to that page. Upload the APNs key; no code change is needed.
- Aadhaar and selfie photos are private to the broker (`users/{uid}/documents/onboarding/`). No admin screen shows them yet.

```
AGENT RECORD – Change 118
id: CHG-118
date: 2026-12-31
branch: claude/project-thread-v8pvab
app: broker_onboarding.dart, broker_papers.dart, photo_quality.dart (new); broker_access_gate.dart, broker_payout_card.dart, auth_screens.dart, firebase_auth_service.dart, tk2_app.dart, tk2_invite.dart, tk2_send.dart, production_broker.dart
server: accounts/broker_access.py (active_broker, broker_payable), payments/live_onboarding.py, live_visits.py, visit_payments.py, notifications/bank_alerts.py, tk2/tk2.py
rules: database/firestore.rules (brokerAccount, brokerVerified)
gate: brokerReady(context, reason) before owner messages and tenant property links
not_changed: Razorpay calls, webhooks, refunds, transfers, bank-change checks
```

## Change 119 – Bank, UPI or both on the live "Get paid" step
Partly replaced by Change 121: a UPI ID is now enough to finish the onboarding.

Date: 2026-12-31 · Status: tested in code; the iPhone cheque reader still needs a build on a Mac

What & why: Aman asked for the already designed bank and UPI screens (canvas pages 03 and 04) in the live onboarding, with either UPI or bank or both, and the edge cases covered.

Behaviour
- First screen: "Upload cancelled cheque", or type "Bank" or "UPI".
- The iPhone reads the account number and IFSC from the cheque photo on the phone. The photo is not uploaded or stored. The broker types the number once more. Android and unclear cheques fall back to typing.
- IFSC shows the bank and branch, or "IFSC not found". Different numbers, a different name and a bank refusal each have their own message. Typed text stays after a refusal.
- UPI by ID or by QR code (photo or upload). Someone else's name asks first; an unreadable QR says so.
- UPI is saved as a preference only and the screen says no money comes to it yet. Payments and owner links still need a verified bank.

Not built, on purpose: account type and bank pickers (Razorpay takes neither; the bank comes from the IFSC) and a live UPI name check.

Before UPI can pay: Razorpay Support must switch on VPA settlements for Route, then the linked-account server code needs a UPI path.

```
AGENT RECORD – Change 119
id: CHG-119
date: 2026-12-31
branch: claude/project-thread-v8pvab
app: broker_payout_card.dart, cheque_reader.dart (new), tk2_payout.dart, live_visit_screen.dart, production_broker.dart, broker_onboarding.dart, ios/Runner/AppDelegate.swift (TK2ChequePlugin, channel tk2/cheque)
data: tk2Brokers/{uid}.account.payout (UPI preference)
not_changed: functions, rules, Razorpay calls
```

## Change 120 – Delete account really deletes on the live app (server, not deployed)

- **Decided by**: Aman, 31 Dec 2026 ("Yes, really delete there too"). Releasing it needs a separate yes from Aman.
- **Before**: `closeAccount` only paused the login for 7 days and kept everything. It did not look at visits or visit money. `readAccountClosure` also used the operator `array-contains`, which the Python Firestore client refuses, so the check itself failed.
- **Server**: `functions/backend/domain/accounts/account_deletion.py` (`AccountDeletion`) now stands in front of the older closure service for the endpoints `readAccountClosure`, `closeAccount`, `finishAccountClosure`. It applies to logins whose roles are only `broker`, or `broker` and `tenant`. Logins with an `owner` or `admin` role, `tenant` only, and accounts closed the older way keep the older behaviour.
- **What blocks it**: a booked visit; a live visit payment, refund or payout that is not finished; a checkout in progress; a deal where the tenant has not moved in; an office money hold; everything the older service already checked. All read in the transaction that pauses the account, so a new booking cannot slip in.
- **What goes**: homes (off the market first), photos, owner invites, photo links, tenant links, tenants, tasks, managed homes, reminders, push devices, bank onboarding details, Aadhaar photos, selfie, draft agreements and their papers, the profile and, last, the login.
- **What stays**: visits, payments, payouts, deals, signed agreements with their papers and home, audit logs, Razorpay account ids in `tkLiveBeneficiaries` (switched off), and an empty paused `users/{uid}` that stops an old session writing data back. The linked account at Razorpay itself is not deleted.
- **If it stops half-way**: the same person can press Delete again, or an admin can finish it from the pending closures list. A deleted account cannot be restored.
- **App**: `Tk2LiveAccountGateway` (`lib/src/tk2/tk2_account.dart`) sends the code to the broker's own number on the last step (to the verified email when the account has no number) and clears the phone afterwards. `BrokerAccessGate` keeps the deletion screen open while the server pauses the account. No design change.
- **Release order**: server functions first, then the app. The older app also works with the new server, but asks for a fresh login instead of a code.
- **Tests**: `tests/backend/unit/test_account_deletion.py`, `tests/backend/emulator/test_account_deletion.py` (real Auth, Firestore and Storage emulators), `test/tk2/live_account_test.dart`, `test/broker_access_gate_test.dart`.

## Change 121 – Log in by phone or email, every detail asked once, Razorpay untouched
Date: 2026-12-31 · Status: tested in code, not on a phone; live Firestore rules updated 31 Dec

What & why: Aman wants one code by phone or email to open the app, every detail asked only once, onboarding needed before a home goes to an owner or a tenant, and nothing changed around Razorpay.

Behaviour
- Login: Phone or Email, one code, then name and role. A broker who used email adds the phone as a first onboarding step. Owners and tenants add it right away, because they are found by it.
- Onboarding is done after Aadhaar, photo and UPI or bank. That is enough to send homes to owners.
- Sending a home to a tenant asks for the same onboarding. The broker is told tenants cannot book visits until Razorpay has checked a bank, and may send anyway. The copyable visit link still needs the checked bank.
- The bank typed in the onboarding, with its consent, is submitted once to the existing Razorpay step. If that needs correcting, the form opens filled in.
- "Done" on the bank page is never covered by the "added" message.

Unchanged server limits: the team must approve a new broker before the bank can go to Razorpay, that step needs a phone login under 15 minutes old, and visits need a Razorpay-checked bank.

Release order: Firestore rules on `trustkeyper` (done 31 Dec in the console, only these lines; live has no finance section, unlike this file), then the app build. No functions.

```
AGENT RECORD – Change 121
id: CHG-121
date: 2026-12-31
branch: claude/project-thread-v8pvab
app: broker_onboarding.dart (tenantLinkReady, PhoneStepScreen), broker_access_gate.dart (submitBank), broker_payout_card.dart, broker_bank_summary.dart, property_visit_share.dart, firebase_auth_service.dart (saveLinkedPhone), auth_screens.dart, app_router.dart, production_broker.dart, tk2_payout.dart, tk2_send.dart, tk2_store.dart, tk2_sync.dart, tk2_cloud.dart, tk2_app.dart
rules: database/firestore.rules (brokerAccount, brokerVerified, hasSavedPayout, verifiedEmailLogin)
server: functions/ is identical to staging again
data: tk2Brokers/{uid}.account.payout and account.email
not_changed: Razorpay, visit payments, refunds, transfers
```

## Change 122 – Rent paid by UPI straight to the owner (switched off)
Date: 2026-12-30 · Branch: `claude/direct-rent-preview`, not on staging yet · Details: `docs/DIRECT-RENT.md`

Asked by Aman: the tenant pays the owner's own bank account with a UPI app, TrustKeyper only tracks it.

Behaviour
- Owner or office adds a UPI ID, UPI QR or bank account once; the office checks it; every app shows the same details.
- Tenant: "Pay Rent via UPI", QR, copy, or bank transfer. Rent is paid only when the owner confirms, and is labelled so.
- Admin portal has a new page, Rent: status by house, owner and month, problems, owner accounts, houses, history.
- Rows (`OnbRow`) are now separate buttons for screen readers.
- Practice copy on the phone with `--dart-define=TK_RENT_PREVIEW=true`.

New: 14 `tkRent…` functions, 7 `tkRent…` collections with deny-all rules. No index, no migration. Razorpay is untouched.

Update 31 Dec 2026 (same branch, still not on staging): one total can go to several owners and to TrustKeyper's own account, paid one after
the other with a row of steps. The office confirms only TrustKeyper's own part. Details: "One total, several receivers" in `docs/DIRECT-RENT.md`.

## Change 123 – A moving loader while the app waits
Date: 2027-01-01 · Branch: `claude/project-thread-v8pvab`, on top of `claude/project-thread-xizp5x`, not on staging yet

Asked by Aman: "Checking…" had a tick beside it, which reads as already checked.

- `PrimaryButton`: a button that can't be pressed and whose label ends in "…" shows a moving loader instead of its tick or arrow. This covers every screen that uses it, including OTP, login, name, role and Aadhaar.
- The same loader (`WaitingLabel`) on "Send again", "Resend verification email", bank submission and reading a cheque; a loader also while the IFSC is looked up and the selfie is saved.
- Test: `test/waiting_button_test.dart`.

## Change 125 – The onboarding photo screens show the live camera
Date: 2027-01-01 · Branch: `claude/project-thread-v8pvab`, not on staging yet

Asked by Aman: the same style as Washkrew's vehicle photos. Before, "Your photo" was a dark page and the phone's camera opened only after the button.

- `core/media/guided_camera.dart`: the live picture fills the screen, with a 10% black shade, a grey dashed guide and short grey text on top. Oval for the selfie, card shape for Aadhaar ("Take photo"). Choosing from the gallery is unchanged.
- Camera refused: says so, with "Open Settings". No live camera: the button opens the phone's own camera. The camera is let go while the app is in the background.
- New package: `camera` 0.12.0+2, the version Washkrew uses. It needs a new pod install. No sound is recorded.
- Not tried on a real phone yet. Test: `test/guided_camera_test.dart`.

## Change 126 – UPI and bank pages say "Your details are safe"
Date: 2027-01-01 · Branch: `claude/project-thread-v8pvab`, not on staging yet

Asked by Aman: people who pay the broker get to see the UPI ID, so "Confidential · only for you" was wrong there.

- The UPI, bank and saved-accounts pages keep the green lock panel, now with "Your details are safe. Encrypted, and used only to pay you. We never ask for your UPI PIN or bank password." The live bank form has the same line.
- "Confidential · only for you" stays where details are never shared. Keep the new text true: no other use of these details, and never ask for a PIN.

## Change 127 – My Properties has one add button and a cleaner page
Date: 2027-01-01 · Branch: `claude/project-thread-93piz6`, on top of `claude/project-thread-xizp5x`, not on staging yet

Asked by Aman: "Add house", "+ Add" and "Add a managed house" all did the same job on Properties → My Properties.

- Only "Add house" at the top stays (`Tk2PropertiesTab`). It opens the managed house form (`openTk2ManagedForm`), as all three did. On "All properties" the same button still says "Add property" and lists a home.
- The repeated "My Properties" heading and its long text are gone; the count is on the switch. The empty page is one card with three short lines and icons (`_NoManagedHouses`).
- Managed house cards are white; before, their own shadow made them look grey. The switch uses the app's blue, on both tabs. "Properties" stays on one line on small phones with large letters.
- No data, server or payment change. Test: `test/tk2/tk2_manage_test.dart`.

---

## Change 128 – "Broker" is now "property agent" everywhere people read it

What & why: Aman finds "broker" disrespectful. Every screen, message, error, share text and server text now says "property agent", or "agent" where space is tight.

Behaviour
- Only displayed text changed. Role `broker`, `brokerUid`, collections, callable names, problem codes, filter codes and web addresses are the same, so accounts and links keep working.
- "Brokerage" stays as the name of the fee.
- `Tk2Deal.who` is the saved code. `Tk2Deal.whoLabel` is the word to show.
- The owner page's key choice is now saved as "Another property agent". The two older saved values still open and show the new words.
- The property management agreement preview names the party "PROPERTY AGENT".

Files: text in `apps/flutter_app/lib`, `functions/backend`, and the tests that check it.

Test: `flutter test`, `python -m pytest`.

```
AGENT RECORD – Change 128
id: CHG-128
date: 2027-01-01
repo: desicode-blip/Trustkeyper-Flutter
branch: staging   (never main)
app_dir: apps/flutter_app
new_callables: none
rules_change: none
functions_deploy: needed for the server texts
```

## Change 129 – Owner sign-up link, tied to the property agent
Date: 2027-01-01 · Branch: `claude/project-thread-1yl54l`, on top of `claude/project-thread-xizp5x`, not on staging yet, nothing deployed

Asked by Aman: when we ask an owner for details, send a link to our app where they create an account, connected in the background to the broker whose customer they are.

- Extends the "Send link to owner" link. Format: `<site>#i-<20 random characters>-<name and contact>`. There is no broker code in it: the broker is `tk2Invites/{id}.brokerUid`, and only the invited phone or email can claim the link, after an OTP.
- The office can make the link for a broker: callable `tk2AdminOwnerLink` (`{uid, ownerName, houseName, recipient, ask}`; `ask` is `house` or `papers`). The same request returns the same link. Audit logged. No admin button yet.
- Owner papers are now really stored. Before, the page said "received" but saved nothing. Private files in `tk2/owners/{inviteId}/`, readable by that broker and that owner only (the office needs a server function for this, not built yet); paths in the invite's `papers`.
- Papers: Aadhaar front and back per owner (back not needed with a PDF), ownership proof (new), bank details, old agreement (optional). The owner can open the link again later to send them.
- A new house from the owner shows the papers already sent, in the "Confidential · only for you" panel.
- The broker's owner email ends with what to reply with if the link does not work. Visible text says "property agent".
- Deleting the property agent's account also deletes these files, except papers a kept deal uses (`o.docs`). For those the invite keeps only `brokerUid` and `ownerUid`, which the storage rules need.
- Release needs Firestore rules, Storage rules, functions (`tk2AdminOwnerLink`, `tk2FinalizeFile`, account deletion) and the web page. Order: functions, rules, web.
- Tests: `tests/backend/unit/test_owner_links.py`, `test/tk2/tk2_owner_link_test.dart`, `rules-test/tk2.test.mjs`, and one run in a browser against local emulators.
## Change 130 – A calmer, correct notice when tenants can't book visits yet
Date: 2027-01-01 · Branch: `claude/project-thread-v8pvab`, not on staging yet

Aman met "Tenants can't book visits yet" on every share and read it as an error.

- It now opens with "You can send this home now", says what is missing, and shows once after each app start, and again if the reason changes. The older visit link, which can't be made without a checked bank, still stops every time.
- A broker waiting for approval with only a UPI ID was never told that a bank account is needed too. Now told, with "Add bank".
- Unchanged: the server lets tenants book only after `approvalStatus` is `approved` and Razorpay has checked the bank, also for a free visit.

## Change 131 – Owner form by city, an alert when the owner sends details, and a one-time check before sharing
Date: 2027-01-01 · Branch: `claude/project-thread-6lot6e`, on top of `claude/project-thread-xizp5x` (0c62f9e) and Change 130. Not on staging yet, nothing deployed

Asked by Aman after filling the owner link on a phone.

- Owner form: the city comes first and is no longer pre-filled with Hyderabad. Area suggestions start at the third letter and come only from the chosen city. Lists for about 22 cities are in `city_areas.dart` (written by hand, not from a maps service); another city can be typed, without suggestions. Agents still start on Hyderabad.
- Keys page heading: "Who has the house keys now?"
- When an owner sends a house, the agent's phone rings and shows "Owner sent the house details" with "Check and share". This works while the app is open, and on the next opening for houses sent in the last day. For a closed app the server sends a push with sound: new trigger `tk2OwnerHouseAlert`, sent by the existing `tk2SendReminders` worker. New choice in Profile, Notifications: "House details from owners".
- Listing form: the bottom button stays on screen on every step, above the keyboard.
- "Your brokerage · who pays you?" is now "Who pays the brokerage fee?", first on the last step in its own blue card. Nothing is chosen in advance and it must be answered.
- The last step ends with "Save and share" (opens the share sheet) and "Save, share later".
- The check before sharing happens once, for a house that came from an owner (`Tk2Listing.fromOwner`, `reviewed`). After that, and for every other house, it is just "Share".
- Release needs: functions `tk2OwnerHouseAlert` and `tk2SendReminders`, an Apple push key in Firebase (missing in both projects), the owner web page, and a new phone build. No rules change.
- Tests: `test/tk2/tk2_owner_share_test.dart`, `tests/backend/unit/test_reminders.py`. App 719 pass, 31 known picture failures on Linux; backend 1067 pass. Real push and a real phone not tried.

## Change 133 – The owner's page: homes, vacant or occupied, and rent received
Date: 2027-01-01 · Branch: `claude/project-thread-ezj1cx`, on top of Change 131 (36a8a8f). Not on staging

Asked by Aman: a homeowner who logs in from the website landed on the property agents' page. They should see their own page with their homes, the details they entered, vacant or occupied, and the money received.

- New read-only function `readOwnerHomes`. An owner is matched by the login that opened the agent's link, or by the verified phone or email the agent saved. Agent notes, fees and the tenant's number never leave the server.
- Owner page (existing owner tabs and cards): Home shows this month's rent and every home; Money shows each home month by month; a home opens its details, keys and documents, and the agent to call. Loading, empty, unfinished link and failed states.
- Rent is what the agent marked, and the page says so. If the agent collects the rent, only money marked as sent on counts as received.
- `/login?as=owner` leads to the owner page, adds the owner role and skips "Who are you?". A saved login goes straight through.
- "Who are you?" has nothing picked in advance. Before, "Property agent" was, so owners became agents.
- On the web, a person who is not an approved agent but has a home goes to `/owner` instead of "You are not authorised".
- `/experiences` (internal list) no longer opens in the released web app.
- Later: photos of the house at move-in, as part of onboarding.
- Release: `docs/owner-page-release.md`.
- Tests: `test/owner_homes_test.dart`, `tests/backend/unit/test_owner_homes.py`.

## Change 134 – The homeowner login looks like the tenant login
Date: 2027-01-01 · Branch: `claude/project-thread-ezj1cx`, on top of Change 133. Not on staging

Asked by Aman: on a computer the homeowner login was stretched across the whole screen, while the tenant login looked far better.

- On a computer, the login pages (login, OTP, name, "Who are you?", paused account) and the owner's pages are now a centred phone-width column on a pale grey page (`PhoneFrame`). Phones and every other page are unchanged.
- The live login gets the colourful houses, a back button to trustkeyper.com/login, a line that says which phone number to use, and the country list. Phone or email and "Keep me logged in" stay.
- While typing on a phone, the picture folds away so the button stays above the keyboard.
- Fixed: a foreign number that has ten digits together with its country code (Singapore, for example) was sent as an Indian number.
