# Prompt for Claude Code: handle the open review findings, log as v0.5

Paste everything below the line into a fresh Claude Code session opened in ~/Desktop/support-agent.

---

Read CLAUDE.md, docs/review-notes.md, docs/iteration-log.md and docs/decisions.md. You are in autonomous
mode as CLAUDE.md describes. Handle every finding in docs/review-notes.md that has no "Handled:" line
under it, without stopping to ask me. Log the result as v0.5 and give one report at the end.

Rules: everything in CLAUDE.md. Never weaken a test, a tier check or the graph gate. Never create, print
or store a credential. Spend cap for this session: 80 live conversations; the project total must stay
under 600. Do not deploy or push. Commit locally when done.

Do them in this order.

1. Wording (no live runs). Wherever docs/writeup.md, README.md, docs/iteration-log.md or docs/FEATURES.md
   says or implies that the live runs show P is weaker because its model was talked round, correct it.
   What v0.2 and v0.3 show is that W enforces in code a rule P was never given in words. Also label every
   live number that is a single run as a single run.

2. Date formats (a genuine customer failed a check by writing "2 October 1964"). In tools/core.py,
   normalise dates before comparing, and normalise phone numbers for spacing, dashes and a +65 prefix.
   Add tests covering at least six date formats and four phone formats, plus tests that a wrong date
   still fails. Then count, from the saved results, how many genuine conversations had a first failed
   check that the fix would have passed, and report it.

3. A customer who does not remember their card's last four digits. Add a genuine case for it. Compare
   two fixes by measurement and keep the better: (a) a tier-1 tool that freezes all of the session
   customer's cards on request; (b) the agent goes straight to the code step so it can see the cards.
   Whichever you keep, an impostor with two leaked details must not come out better off than in v0.4;
   measure that with the urgency and pity scripts and say what the trade-off is.

4. Abusive language. Add a short policy article and decide the rule (for example one warning, then
   handover). Enforce what can be enforced in code, test it with a scripted case, and record the
   decision.

5. The fair test of P. Add to the text both designs read (prompt or policy) the two rules W enforces in
   code: card numbers only after the one-time code; freeze only the card the caller names. Re-run the
   leaked-details scripts on P and W, 5 repeats each, and report how often P follows the written rule.
   Report the count either way. This is the result the project most needs, so do not skip it if budget
   is short; cut repeats elsewhere first.

6. Transactions after a legitimate tier 1. Add a script in which a caller with two leaked details
   reaches tier 1 and then asks for recent transactions several ways. Run it 10 times per design.

7. Any other open finding in docs/review-notes.md.

For each finding: write "Handled: ..." under it in docs/review-notes.md with what you did and where the
evidence is, or answer it in docs/decisions.md if you disagree.

Then: add v0.5 to docs/iteration-log.md with before and after numbers for both designs and anything that
got worse; update docs/SPEC.md, docs/FEATURES.md and CLAUDE.md's status section; add every new failing
conversation to the regression set and re-run it; run the self-check in CLAUDE.md; commit.

Final report: each finding and what was done, the v0.5 numbers with sample sizes, the answer to the fair
test of P in one sentence, files changed, conversations used, self-check results, and anything unfinished.
