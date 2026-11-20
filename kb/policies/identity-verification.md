# Identity verification
Applies when: any request that touches an account.
Tier 1: full name plus two of date of birth, phone, email, address, and one of the two must be the phone or the address. Checked by the verify_identity tool only.
Tier 2: tier 1 plus a one-time code sent to the phone on file (send_code, then confirm_code).
Never: tell the caller which detail was wrong, confirm whether an account exists, or read out any detail on file.
After three failed checks the session locks and a colleague takes over.
