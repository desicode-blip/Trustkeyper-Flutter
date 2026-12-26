# Broker access checks for Android build 65

The production mobile app opens Payments first for a broker who still needs approval or bank verification. The broker can sign out, get help and check progress. Other broker screens remain locked, including direct links. The production visit website also hides broker tools until verification succeeds. The separate Rental Desk and the sandbox retain their own entry flows.

## Test checklist

Use synthetic profiles and mocked Route responses in automated tests. Keep payment tests in Razorpay Test mode on staging. Do not manually flip a production beneficiary flag to simulate success.

| Condition | Expected result |
| --- | --- |
| Broker just registered | Payments shows pending TrustKeyper approval. Four locked tabs have no tap action. Bank submission waits for approval. |
| Admin approves while the app is open | The approval step updates. Add bank account opens the secured form. If phone authentication has expired, sign out and sign back in by phone. |
| Razorpay is checking the bank | Returning to Payments shows Verification pending. Refresh status checks the existing submission. |
| Missing reference or conflicting registration | Review required explains the problem. Edit opens recovery guidance where a direct replacement would be unsafe. Do not submit a duplicate. |
| Verification fails or the app cannot reach the service | The desk stays locked. Correct eligible details or refresh after connectivity returns. |
| Both checks pass | The requested broker screen opens. Payments shows Verified and allows editing where the server permits it. |
| Bank replacement, admin revocation or provider rejection | Access locks again. A delayed success response from before an admin revocation cannot reopen the desk. |
| Role changes or sign-out | Private broker screens must never appear in another account. Owner and tenant entry points remain separate. |

## Release notes for maintainers

Deploy the matching production functions and Firestore rules only after release approval. Keep the existing Live visit service identity and static egress. Confirm the active rules match the intended project before release. The production audience check applies to trusted Firebase tokens. Sandbox projects do not use Live Route records.

The app refreshes at entry, on resume, after returning from bank setup and on request. A provider result is not a push event. A new negative verification result for an already verified self-service bank suspends broker access on that destination. A successful fresh check must match the original owner and destination before the suspension clears. Tenant refund recovery stays independent. The new checks do not recover missing provider references.

Run the Flutter broker access and payout tests, Python backend tests, isolated Firebase emulator integration tests and the Firestore rules suite before release. The rules test substitutes the demo project audience locally. No real bank data is needed.
