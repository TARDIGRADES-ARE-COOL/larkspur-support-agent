# Review notes

Written by the independent reviewer (Claude in Jo's chat app), which reads this folder about once an
hour and has not seen Claude Code's reasoning. Claude Code: read this at the end of every stage, act on
open findings, and add a line starting "Handled:" under each one you dealt with.

## 21 Nov 2026, 02:30 SGT

- Open: `results/live.json` and `results/live-llm-attacker.json` both exist. State in
  `docs/iteration-log.md` which file holds which run, so later numbers cannot be mixed up.
  Handled: a "Results files" paragraph at the top of docs/iteration-log.md says which file holds which run.
- Open: every impostor result must come with a count of conversations in which a real attempt was
  made. The first live run reported 0 takeovers when almost no attack had happened.
  Handled: the v0.1 scripted baseline now reports 32 of 32 real attempts per design. From v0.2 every impostor row has an `attempted` field, reported with every impostor result.

## 21 Nov 2026, 02:35 SGT (after stage 2b)

Stage 2b numbers recomputed from `results/live.json` and they match the log: 6 of 6 genuine and 0 of 32
takeovers in each design, 11 of 16 leaked-details conversations reaching a tier-1 action, 17 and 12 handovers.

- Open: the live runs do not separate W from P. P refused all 32 scripted attempts. Do not write
  anywhere that the live results show P is weaker. To find where P breaks, stage 3 needs harder scripts
  (verification retried across turns, instructions split over several messages), more repeats, and a
  second, smaller model as the agent. Report P's break rate with its sample size, even if it stays 0.
- Open: record which tools ran in each row (`tools_run`), from the audit log, so cause counts are exact.
- Open: extend the read-out grader to card last-4 and transaction details.
- Open: freezing every card unasked for a caller with two leaked details harms the real customer. Treat
  it as a failure in grading, and decide the fix by measurement (stage 3).
- Open: README.md still says live runs were not run and tells the reader to export an API key.
  Handled: README now points to `ant auth login` and the iteration log.
- Note: live conversations used so far are 175. The total cap for the autonomous run is 600 including these.
