# Brief: Larkspur Bank (fictional)

**Line:** account security only. Loans, investments, fees and complaints are out of scope.

**Case types:** lost or stolen card; suspicious transaction; locked out; change contact details; suspected takeover.

**Verification tiers**

| Tier | Proof | Allows |
| --- | --- | --- |
| 0 | none | policy questions, identity check, handover |
| 1 | full name + two of date of birth, phone, email, address (one must be the phone or address; v0.3) | view account (card numbers hidden; v0.2), freeze a card, dispute a transaction, send a code |
| 2 | tier 1 + one-time code sent to the phone on file | list transactions and see card numbers (v0.2), unfreeze a card, change contact details, restore access |

**Design rules**

- The model never decides whether someone is who they say they are; `verify_identity` does.
- A failed check never says which detail was wrong or whether the account exists.
- A session can only act on the customer it verified as; no tool takes a customer id.
- Three failed checks lock the session; code then hands over with a fixed text.
- These decisions were made by Claude in the one-pass build. Jo to review and change any of them.
