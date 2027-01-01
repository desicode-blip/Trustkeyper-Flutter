# Admin portal

Status 1 Jan 2027: full dashboard for brokers, tenants and owners (Change 123). On staging. The live version is ready and needs Aman's yes, see Deploy (live).

## What is in it

- **Home**: what needs attention, people who are **still signing up** with the step they stopped at, the size of the business, rent this month, visit money and the next visits.
- **Brokers, Tenants, Owners**: lists with filters, and one page per person: journey step by step, people, rent, money, visits, homes, papers, activity.
- **Homes, Rent, Money, Problems, Commissions**. Rent goes month by month; it is what the broker marked in the app, not a bank check.
- **Account actions**: edit name/phone/email/city, approve or reject a broker, pause or start again, delete.

Address on staging: `https://trustkeyper-tk2-staging.web.app/#admin`. It sits on top of the existing admin
panel: same login (`AdminLoginScreen`), and the old panel opens from "Old app tools". The old admin files are unchanged.

## How it fits together

| Part | Where |
| --- | --- |
| Screens | `apps/flutter_app/lib/src/features/admin/presentation/broker_portal_*.dart`, data in `data/broker_portal*.dart` |
| Address, login gate, old tools | `lib/src/tkweb/tkweb_admin.dart`, loaded only for `#admin` from `lib/main_tk2_web.dart` |
| Callables | `functions/backend/api/admin_portal.py`: `tk2AdminOverview`, `tk2AdminBroker`, `tk2AdminSaveBroker`, `tk2AdminSortProblem`, `tk2AdminFile`, `tk2AdminSaveCommission`, `tk2AdminPerson`, `tk2AdminSaveAccount`, `tk2AdminDeleteAccount`, `tk2AdminSaveTenant` |
| Rules | `functions/backend/domain/admin/`: `portal.py` (access, changes), `rows.py` (numbers), `problems.py` (checks), `holds.py` (switches), `people.py` and `deals.py` (journeys), `rent.py` (months), `signups.py` (unfinished sign-ups), `accounts.py` (edit, pause, delete), `live.py` (real Razorpay records, read only) |
| Reads | `functions/backend/infrastructure/repositories/admin_portal.py` |

The browser never reads TK2 records directly, so **no Firestore rules change is needed**. The two new collections,
`tk2AdminBrokers/{uid}` and `tk2AdminProblems/{id}`, are written by the server only.

## Who can do what

- Open it: `users/{uid}.roles` contains `admin` and `paused` is not true. Log in with email and password, or with Google. If a phone is linked, email and password also need the phone code; Google does not.
- "Send again" and "Check": also needs `tk2FinanceOperators/{uid}` = `{enabled: true, mode: "test"}`, as every finance call does.
- Every change, and every paper opened, is written to `adminAuditLogs`.

"Pause money", "Stop new bookings" and "Bank checked" work for every admin.

## Deploy (staging)

1. All `tk2Admin*` callables in the table above. Since Change 123 the last four are new.
2. Redeploy every function that uses `domain/payments/finance/transfers.py` or `domain/payments/visit_payments.py`.
   Until then the two switches are saved but the old payment code ignores them.
3. Web: `scripts/tk2-build.sh web staging`, then `deploy-web`.
4. Give one account the `admin` role as above. No rules or index change.

## Deploy (live)

Needs Aman's yes each time. It only adds things: no rules, no Razorpay, no change to an existing function or site.

0. Once: create the server account `tk-admin-portal` with Firebase Authentication Admin, Cloud Datastore User, and Storage Object Admin
   on the app's own bucket only. The shared account of the other functions cannot delete logins or open the agents' papers, and stays as it is.
1. Server: package `functions/backend`, `requirements.txt`, `constraints.txt` and `functions/admin_portal_main.py` as `main.py`.
   Deploy only the ten `tk2Admin*` names in the table, by name, to project `trustkeyper`. Never deploy the whole registry there.
2. Web: from `apps/flutter_app`, `flutter build web --release --no-pub --target lib/main_admin_web.dart --output build/admin_live_web`,
   then publish with `firebase.admin.json` to its own Hosting site. Keep `trustkeyper-website` and `trustkeyper-visits` untouched.
3. Add the new address to Firebase Auth > Authorized domains, or Google sign-in is refused.
4. The admin login needs `roles: ["admin"]` on its own `users/{uid}`.

On live, the bookings switch is hidden, because the live booking server does not read it; pausing the account stops bookings. The agent no-show decision is hidden too: `tk2CancelVisit` belongs to the Test payment service and is never published there.

## The two switches

- **Pause money** is read inside the transactions that claim a payout (`dispatch`) and release a held one (`release`).
  Money already on its way to the bank cannot be called back.
- **Stop new bookings** is read inside `VisitPaymentService.begin`. A checkout that had already started can still finish.

## Things to know

- The app saves everyone who signs up in it as an agent. A person who owns a home and never worked as an agent is shown as an owner (`really_owners` in `rows.py`). The saved record is not changed.
- Problems are worked out fresh on every load. Money problems close only when the records agree; they take a note but cannot be ticked away.
- An unknown gateway fee is `null`, never 0. The fee is known only after the visit enters finance.
- Today's payment code does not follow the "no profit, no loss" rule yet: the platform pays the gateway fee on done visits, a no-show
  leaves half with us and a late cancel leaves all. The portal shows these as "TrustKeyper paid the bank fee" and "TrustKeyper kept some visit money".
- Tenants come from the broker's synced list (`tk2Brokers/{uid}/tenants`), tenant forms, visits and deals, joined by the last ten digits of the phone.
- Money is practice money on staging. On the live project the same pages read `tkLiveVisit*`, `tkLiveBeneficiaries` and `tkLiveOnboarding`. They never write there and never call Razorpay.
- Delete uses the same rules as "Delete account" in the app (`domain/accounts/account_deletion.py`): booked visits, unpaid money and running move-ins block it; payments and agreements stay. The admin must give a reason and type DELETE.
- The page refreshes every 5 minutes, because each refresh reads every collection.
- Each load reads the newest records up to a limit per collection. If one is cut, `truncated` says so and checks that rely on absence are skipped.

Tests: `tests/backend/unit/test_admin_portal.py`, `apps/flutter_app/test/admin/`.
