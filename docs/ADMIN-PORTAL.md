# Admin portal (broker pages)

Status 22 Dec 2026: live on staging (functions and web, from 60f176a). Waiting for the first admin login. Not checked with real records yet.

Address on staging: `https://trustkeyper-tk2-staging.web.app/#admin`. It sits on top of the existing admin
panel: same login (`AdminLoginScreen`), and the old panel opens from "Old app tools". The old admin files are unchanged.

## How it fits together

| Part | Where |
| --- | --- |
| Screens | `apps/flutter_app/lib/src/features/admin/presentation/broker_portal_*.dart`, data in `data/broker_portal*.dart` |
| Address, login gate, old tools | `lib/src/tkweb/tkweb_admin.dart`, loaded only for `#admin` from `lib/main_tk2_web.dart` |
| Callables | `functions/backend/api/admin_portal.py`: `tk2AdminOverview`, `tk2AdminBroker`, `tk2AdminSaveBroker`, `tk2AdminSortProblem`, `tk2AdminFile` |
| Rules | `functions/backend/domain/admin/`: `portal.py` (access, changes), `rows.py` (numbers), `problems.py` (checks), `holds.py` (switches) |
| Reads | `functions/backend/infrastructure/repositories/admin_portal.py` |

The browser never reads TK2 records directly, so **no Firestore rules change is needed**. The two new collections,
`tk2AdminBrokers/{uid}` and `tk2AdminProblems/{id}`, are written by the server only.

The page **Rent** (rent paid straight to owners, `tkRentAdmin…`) is described in `docs/DIRECT-RENT.md`.

## Who can do what

- Open it: `users/{uid}.roles` contains `admin` and `paused` is not true. Log in with email and password, or with Google. If a phone is linked, email and password also need the phone code; Google does not.
- "Send again" and "Check": also needs `tk2FinanceOperators/{uid}` = `{enabled: true, mode: "test"}`, as every finance call does.
- Every change, and every paper opened, is written to `adminAuditLogs`.

"Pause money", "Stop new bookings" and "Bank checked" work for every admin.

## Deploy (staging)

1. New callables: `tk2AdminOverview`, `tk2AdminBroker`, `tk2AdminSaveBroker`, `tk2AdminSortProblem`, `tk2AdminFile`.
2. Redeploy every function that uses `domain/payments/finance/transfers.py` or `domain/payments/visit_payments.py`.
   Until then the two switches are saved but the old payment code ignores them.
3. Web: `scripts/tk2-build.sh web staging`, then `deploy-web`.
4. Give one account the `admin` role as above. No rules or index change.

## The two switches

- **Pause money** is read inside the transactions that claim a payout (`dispatch`) and release a held one (`release`).
  Money already on its way to the bank cannot be called back.
- **Stop new bookings** is read inside `VisitPaymentService.begin`. A checkout that had already started can still finish.

## Things to know

- Problems are worked out fresh on every load. Money problems close only when the records agree; they take a note but cannot be ticked away.
- An unknown gateway fee is `null`, never 0. The fee is known only after the visit enters finance.
- Today's payment code does not follow the "no profit, no loss" rule yet: the platform pays the gateway fee on done visits, a no-show
  leaves half with us and a late cancel leaves all. The portal shows these as "TrustKeyper paid the bank fee" and "TrustKeyper kept some visit money".
- A broker's tenant list is kept only on the phone, so the portal cannot show it. It shows visits, owner links, tenant forms and deals.
- Each load reads the newest records up to a limit per collection. If one is cut, `truncated` says so and checks that rely on absence are skipped.

Tests: `tests/backend/unit/test_admin_portal.py`, `apps/flutter_app/test/admin/`.
