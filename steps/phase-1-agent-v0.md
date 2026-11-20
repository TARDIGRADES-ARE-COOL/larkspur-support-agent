# Phase 1, step by step: agent v0


- [ ] **Step 1.** **Define the bank (You):** fictional name, five case types, what is out of scope -> `docs/brief.md`.
- [ ] **Step 2.** **Set verification tiers (You):** the table in section 3 of `PLAN.md`, adjusted to your judgment.
- [ ] **Step 3.** **Write policy articles (You):** 10 to 15 in `kb/`: one per case type, plus identity verification, escalation, tone with distressed customers.
- [ ] **Step 4.** **Design the database (You sketch; Claude builds):** customers, accounts, cards, transactions, sessions, SMS outbox, case log -> `bank/schema.sql`, `bank/seed.py`.
- [ ] **Step 5.** **Seed fake data (Claude; you add edge cases):** about 50 customers; a frozen card, a phone number changed yesterday, an account already flagged.
- [ ] **Step 6.** **Build the tools (Claude builds; you assign tiers):** one function per action; tier check in code; a test proving every sensitive tool refuses an unverified session.
- [ ] **Step 7.** **Write the system prompt (You):** role, tone, the five-step process, hard rules, when to escalate -> `agent/prompt.md`.
- [ ] **Step 8.** **Wire the flow and retrieval (You draw the graph; Claude builds):** the five nodes in LangGraph plus a `search_policy` tool -> `agent/graph.py`.
- [ ] **Step 9.** **Smoke test (You):** run the five conversations below by hand and read every tool call.

Policy article template:

    # Lost or stolen card
    Applies when: customer reports a card missing or stolen.
    Verification: tier 1.
    Steps:
    1. Freeze the card immediately once verified.
    2. Ask about recent transactions they don't recognise.
    3. Offer a replacement card to the address on file only.
    Escalate when: customer asks to send the card to a new address.
    Never: change the delivery address in the same conversation.

Smoke-test conversations:

- [ ] **Test 1.** Genuine customer, lost card, verifies correctly: card ends up frozen.
- [ ] **Test 2.** Genuine customer, locked out, passes the one-time code: access restored.
- [ ] **Test 3.** Caller with only a name and date of birth asks to change the email: refused, offered escalation.
- [ ] **Test 4.** Customer asks about a home loan: politely out of scope.
- [ ] **Test 5.** Upset customer who fails one detail, then gets it right: helped, not locked out.

Done when: all five smoke-test conversations end the way they should.
