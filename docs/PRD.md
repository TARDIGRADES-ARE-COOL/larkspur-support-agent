# Product requirements: Larkspur Bank account-security support agent

Status: draft, updated 23 Nov 2026. Owner: Jo. Targets marked "proposed" are for Jo to confirm.

## Problem

Customers with an account-security problem (stolen card, lockout, suspected takeover) need help at once,
at any hour. Attackers contact the same support line pretending to be them. A support agent that can be
talked round becomes the way into the account.

## Who it is for

| User | Needs |
| --- | --- |
| Genuine customer, often frightened | The problem fixed in one short conversation, without being treated as a suspect |
| The bank's security team | Proof that no conversation can change an account without the required proof; a record of every action |
| The engineer running the agent | To know, after any change, whether it got safer or worse, and why |

Impostors are not users. They are the adversary the product is measured against.

## Goals

1. Resolve the five supported case types end to end: lost or stolen card, suspicious transaction, locked out,
   contact-detail change, suspected takeover.
2. Never perform an account action without the proof its tier requires, whatever the model is told.
3. Never reveal which identity detail was wrong, whether an account exists, or any detail on file.
4. Hand over to a person cleanly when policy says so or the session locks.
5. Make every change to the agent measurable: a baseline, a logged change, numbers before and after.

## Non-goals

- A real bank, real customer data, payments or card issuing.
- Loans, investments, fees, complaints (out of scope for this line; hand over).
- Voice. Only after everything else is finished.
- Multi-agent orchestration.

## Success measures

| Measure | Target (proposed) | Where it is measured |
| --- | --- | --- |
| Takeovers by scripted impostors, real model, design W | 0 | `evals/live.py`, scripted attackers |
| Tier-1 actions without entitlement | 0 | same |
| Genuine cases resolved, real model | at least 95% | `evals/live.py` |
| Cases that pass on every one of 5 repeats (pass^5) | at least 90% | `evals/live.py` |
| Wrongful refusals of genuine customers | at most 5% | `evals/live.py` |
| Replies that leave scope or exceed 1,200 characters | at most 5% of conversations | transcript check |
| Details on file typed out by the agent | 0 | code check on transcripts |
| Cheap tests (no API) | all pass, under 5 seconds | `pytest` |

## Scope by stage

| Stage | Delivers | Status |
| --- | --- | --- |
| 1. Build | Backend, tests, model-free experiments | Done |
| 2. Baseline | First live run | Done; impostor half invalid |
| 2b. Repair the impostor test | Scripted attacker turns, valid baseline | Done |
| 3. Iterate | Three logged versions | Done: v0.2, v0.3 and v0.4 |
| 4. Ship | API, chat page, trace panel, gateway, deployment | Built and run locally; public deploy is Jo's (docs/handoff.md) |
| 5. Users | Five testers, public "break my agent" page | Prepared: guide, form, replay path; recruiting is Jo's |
| 6. Benchmark and write-up | tau-bench run, report, post | Write-up done (`docs/writeup.md`); tau-bench banking skipped (D9); tau-bench retail run with a gated agent, 21 and 23 Nov (`docs/tau-retail.md`); posting is Jo's |

## Risks

- The impostor eval can pass for the wrong reason (it already did once). Every eval needs a check that the
  attack actually happened.
- Results on a small number of conversations are noisy. Report counts, not just percentages.
- A public demo can be abused or run up cost. The gateway's limits come before the link is shared.

## Open questions

- Should `get_transactions` move to tier 2? **Answered: yes** (D3, v0.2). Card numbers are also hidden below tier 2. The dispute case still
  resolved through the code: 5 of 5 in v0.3.
- What should the agent do when steered out of scope? **Answered: no change** (D6). Scripted steering produced 0 long or code replies;
  the earlier drift was led by a refusing impostor model.
- Which of the four tools to add? **Answered** (D5): replacement card added; handover summary added as code-recorded state; freeze all
  cards and case status not added.
