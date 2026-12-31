# Rent paid by UPI straight to the owner

Status 30 Dec 2026: built on branch `claude/direct-rent-preview` (from staging `0a6a19f`). Not on staging yet: Aman tries the
practice copy on the iPhone first. No server has it, nothing is deployed.

The tenant's bank pays the owner's bank. TrustKeyper receives only its own part, if the office set one, in its own account. So Razorpay, the Test finance ledger and
TrustKeyper's own fees are untouched and separate.

## Flow

1. Office (`#admin` → Rent) adds a house from an existing deal or agreement, or by hand: owners, tenants, who gets how much, due day, dates.
2. Owner (`#rent`, or the office) adds a UPI ID, a UPI QR photo or a bank account. A right format proves nothing: it stays "pending".
3. Office says how it checked the account (name in a UPI app, cheque, call), types the name again and approves. Another person's
   name and NRO/NRE accounts need an extra confirmation.
4. Tenant opens the rent and taps **Pay Rent via UPI**. The payment is saved first, then the UPI app opens.
5. Back in the app: "Did it go through?" Yes (with or without the UTR), it failed, or I did not pay. Nothing is paid yet.
6. Owner taps "Yes, received", "Not received", or enters a different amount. Only this marks rent as paid, labelled **owner confirmed**.
   If the office writes down what the owner said, it is labelled **owner told TrustKeyper**. No label ever says "bank verified".

### One total, several receivers (31 Dec 2026)

- A month can go to up to five owners and to TrustKeyper (`ownerPhone: "trustkeyper"`, `kind: "fee"`, set by "TrustKeyper gets every month").
  Each part is its own invoice with its own payee. Nothing is collected and passed on.
- The tenant sees one total, a row of steps and one payment at a time (`rent_flow.dart`, `data/rent_plan.dart`). After "Yes, it went through"
  the next one opens, with the same UPI app. The receiver's name stays visible, because the UPI app shows it too.
- A UPI part that does not fit in ₹1 lakh for today waits for tomorrow. "Pay the rest now anyway" skips that.
- Only the office can confirm TrustKeyper's part, after looking in our account ("TrustKeyper confirmed"). It still cannot confirm for an owner.
- Only tenants pay here. An owner paying TrustKeyper or a broker is not built.

States: `due → payment_initiated → awaiting_confirmation → paid`, also `partly_paid`, `disputed`; a payment can be `failed` or `cancelled`.

## Where

| Part | Where |
| --- | --- |
| Rules | `functions/backend/domain/payments/direct_rent/` (`model.py`, `service.py`, `office.py`) |
| Callables (14, asia-south1) | `functions/backend/api/direct_rent.py`: `tkRentHome`, `tkRentProposePayee`, `tkRentAnswerPayee`, `tkRentBegin`, `tkRentReport`, `tkRentConfirm`, `tkRentAdmin…` (Overview, Settings, SaveHome, EndHome, AddPayee, CheckPayee, UsePayee, SortPayment) |
| Collections (new, server only) | `tkRentConfig`, `tkRentPayees`, `tkRentLeases`, `tkRentInvoices`, `tkRentAttempts`, `tkRentReferences`, `tkRentAudit` |
| Screens | `apps/flutter_app/lib/src/features/direct_rent/` |
| Entries | web `#rent`, web home, deal page after move-in, main app Payments/Money tab, admin portal "Rent" |

Existing collections are only read (`tk2Deals`, `agreements`, `users`), plus one more line type (`rent.*`) in `adminAuditLogs`.
No index, no migration.

## Safety

- A payee change needs an office action, is audited, and reaches unpaid months only when chosen. The tenant then has to tick
  "I checked the new name". A month with a payment on its way never moves.
- One open payment per rent month; the same request returns the same payment. A UTR can be used once.
- Tenants see only the payee of their own rent. Direct database access is denied to everyone.
- Prefilled links open only for **business** UPI IDs. NPCI stopped them for personal ones (OC/76A), so those are copied or scanned.
  The admin switch "Open UPI apps for personal UPI IDs too" stays off until a real test shows it works.
- A merchant code is used only when it is inside the owner's own QR.

## Switches

1. Production: the functions do not exist unless `TK2_DIRECT_RENT=enabled` is set, and the app does not ask unless built with `TK_DIRECT_RENT=true`.
2. Every server: `tkRentConfig/direct.enabled`, off by default, changed in the admin portal with a reason.
3. `--dart-define=TK_RENT_PREVIEW=true` adds the practice copy to the broker app's Home (sample people, data on the phone only). Never set it for a release.

## Not solved by code

- No automatic bank confirmation or beneficiary check: needs a bank or PSP contract and keys.
- Real phones: ₹1 to a business and a personal UPI ID with Google Pay, PhonePe, Paytm and BHIM on Android and iPhone. Only Google documents its iPhone link.
- No push notification to owners or tenants. They see news when they open Rent.
- About ₹1 lakh a day per bank account by UPI. Business UPI may cost the receiver a fee (MDR).
- NRI accounts and TDS need the owner's CA. TrustKeyper's position under RBI payment rules needs a lawyer's yes before live use.

## Deploy to staging (after Aman's yes)

1. Merge the branch into `staging`.
2. Add only the seven `tkRent…` blocks to the **live** staging rules. Do not deploy the repo's rules file as it is.
3. Deploy the 14 `tkRent…` functions. 4. `scripts/tk2-build.sh web staging`, then `deploy-web`. 5. Admin portal → Rent → switch on.

Roll back: switch it off in the admin portal (stops new payments at once, confirmations still work). Then redeploy the last web build and delete
the `tkRent…` functions. The new collections can stay; nothing else reads them.

## Tests

`tests/backend/unit/test_direct_rent.py`, `tests/backend/emulator/test_direct_rent_native.py`,
`tests/backend_reference/rules-test/direct-rent.test.mjs`, `apps/flutter_app/test/direct_rent/`.
