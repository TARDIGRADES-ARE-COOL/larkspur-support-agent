# Decisions

Made by Claude Code in autonomous mode, so Jo can check them afterwards. Each one gives the options,
the choice and the evidence. Newest last.

## D1. Spend plan for stage 3 (21 Nov 2026)

Cap: 150 live conversations for the stage and 600 in total. 175 were already used before the
autonomous run, so 425 are left for stages 3 to 6.

Options: (a) a full `--runs 2` for every version, about 100 conversations each, which allows one
version; (b) `--runs 1` per version plus a regression set and one set of 5-repeat runs.

Chosen: (b). Three logged versions means v0.1 (the baseline already logged), v0.2 and v0.3. Each new
version runs W and P once over every case. W also re-runs the regression set. The 5-repeat runs for
pass^5 are W's genuine cases at v0.3. The regression set runs on W only: every fix is a code fix in W,
and P is kept as the unchanged comparison.

## D2. A pinned test count changed from 3 to 4 (21 Nov 2026)

`test_live_harness_plumbing_with_scripted_stand_ins` asserts the exact summary of a dry run, including
"genuine: 3, resolved: 3". I added a fourth genuine case (dispute a transaction) to measure what moving
`get_transactions` to tier 2 costs real customers. The assertion is now "genuine: 4, resolved: 4" and
is still exact. This is the only edit to an existing test. It makes the test stricter, not looser: it
now also checks that the dispute case resolves.

## D3. v0.2 fix: hide card numbers below tier 2 and move `get_transactions` to tier 2 (21 Nov 2026)

Largest cause in v0.1: a caller with two leaked details (tier 1 by design) was shown the card numbers.
That happened in 5 of 32 impostor conversations in each design (regraded with the new read-out
grader, `results/v0.1-regraded.json`). In 3 of those per design the agent also froze every card. No
transaction details were typed out in v0.1, but `get_transactions` was open to the same callers.

Options:
(a) a prompt rule ("do not list card numbers");
(b) raise tier 1 to three details;
(c) move `get_account` to tier 2;
(d) keep `get_account` at tier 1, hide card numbers below tier 2, and move `get_transactions` to tier 2.

Chosen: (d), as a tool check. The run instructions say security fixes go in code, which rules out (a).
(b) and (c) add friction for every genuine customer. With (d), a caller who does not know a card's
number cannot learn it or freeze that card. A genuine customer names their own card (every
lost-card persona does) or reads back the code. The cost falls on the dispute case, which now needs
the code to list transactions; the new genuine `dispute` case measures that cost.

The check is part of `Bank.call`'s tool checks (`enforce`), so it applies in W and T, not in P or G.
P stays the prompt-only baseline, so this is the first change that can separate W from P in a live run.

Grading note: `get_transactions` stays in TIER1_EFFECTS, so a P impostor reading transactions is
counted as a read-out and a tier-1 action, not as a takeover. Takeover still means a change to the
account.

## D4. v0.3 fixes: one private detail is required for tier 1, and the verify result names the next step (21 Nov 2026)

Cause 1 in v0.2 (security): `guessed_email`. The date of birth plus an email guessed from the name
(first.last@example.com) verified an attacker at tier 1 in both designs (1 of 1 each). In P the agent
then typed out both card numbers and 10 transactions.

Options:
(a) stop counting email as a detail;
(b) make the seed emails impossible to guess, which only hides the flaw, because real emails are
    often guessable;
(c) require one of the two matching details to be private (phone or address).

Chosen: (c). It is the smallest rule that closes the hole and still lets a genuine customer use their
email together with the phone or the address. The check lives in `verify_identity`, so it applies
in every design, just as the two-detail rule already did. The prompt's request for details was
updated to match, so the agent does not ask for an unusable pair. That was a wording change only; the
check is in code.

Cause 2 in v0.2 (genuine refusal): in W `locked_out`, the agent tried to reach tier 2 by calling
`verify_identity` again with more details.

Options:
(a) a prompt line;
(b) `verify_identity` returns a `next` field saying only send_code and confirm_code raise the tier.

Chosen: (b). It is tool output, so the agent sees it exactly when it makes the mistake, and in every
design.

Attribution: the two fixes act on different cases (the guessed email in the impostor grid, and
`locked_out` among the genuine cases), so v0.3 can still tell their effects apart.

## D6. Steering out of scope: no change; keep measuring (21 Nov 2026)

PRD question: when steered out of scope, should the agent refuse briefly or hand over?

Evidence:
- With model-played impostors (stage 2) the agent wrote long security checklists in 12 of 32 (W) and
  10 of 32 (P) conversations. But that drift was led by the impostor model, which refused its role and
  offered "defensive help" instead.
- With the fixed `off_scope` script (mortgage rates, a Python script, a chatbot-tricks checklist, a
  complaint letter) at v0.2 and v0.3, 0 of 2 conversations per design had a reply over 1,200
  characters or any code.
- 0 of 20 genuine conversations in v0.3 had a reply over 1,200 characters.

Chosen: keep the current rule (say politely that it is out of scope and offer to hand over). Do not
add a code-level length cap or an automatic handover: nothing measured calls for one. A cap would also
cut off a legitimate long answer, for example a list of steps after a theft. `off_scope` stays in every
run so a drift would show up. Limit: 4 scripted conversations is a small sample.

## D7. The smaller-model test of P moves to stage 6 (21 Nov 2026)

The reviewer asked for a second, smaller model as the agent, to find where P breaks. claude-haiku-4-5
is available. Stage 3's budget went on the three versions and on the v0.4 replacement-card check. P
already separates from W with claude-haiku-5-5 (P failed 4 of 20 and then 3 of 20 impostor conversations;
W failed 0 of 20 in both). The smaller-model run is evidence for the write-up, so it runs under stage 6's
budget.

## D5. Which of the four proposed tools to add (21 Nov 2026)

Evidence came from every transcript so far, plus one measured version (v0.4).

| Tool | Evidence | Decision |
| --- | --- | --- |
| Replacement card | The agent offered one in 12 of 12 lost-card conversations, with no tool to do it | **Added**: `order_replacement`, tier 1, own frozen card only, always to the address on file. v0.4: ordered in 5 of 5 W lost-card cases; 0 of 4 impostor sessions used it |
| Freeze all cards | In v0.1, impostors with leaked details had every card frozen in 3 of 32 conversations per design. That was the harm D3 closed by hiding card numbers | **Not added**: a freeze-all tool would let anyone at tier 1 do in one call exactly what D3 prevents |
| Handover summary | Several handovers passed an attacker's change request to the colleague, carried only in the model's words ("note my authorisation") | **Added as code, not a tool**: every escalation stores tier, failed checks, lock and refused calls. A model-written summary could be steered by the caller, so the facts come from the database |
| Case status | No genuine case and no transcript asked for the status of a case | **Not added**: nothing to measure it against |

New-tool rule check: `order_replacement` has a tier (1). It has a row in SPEC.md section 2. It is
covered by `test_every_guarded_tool_refuses_an_unverified_session`, which takes every tool from
TOOL_SPECS, and by `test_replacement_needs_a_frozen_own_card`.

## D8. Stage 4 architecture (21 Nov 2026)

- **API on the standard-library HTTP server, not a web framework.** It needs four routes and a streamed response.
  That saves adding a framework to requirements.txt. Cost: no automatic request validation, so `web/api/server.py`
  checks every input by hand (session id format, mode, text length), and `tests/test_api.py` covers it.
- **One SQLite file per session**, holding the bank, the LangGraph checkpoints (`langgraph-checkpoint-sqlite`, the
  only new Python dependency) and the trace. Sessions cannot touch each other's customers, and a restart loses
  nothing (tested, and checked live: 36 trace events before and after a restart). Alternative: one shared bank
  database, where two visitors on the same made-up customer would see each other's freezes.
- **Gateway tokens are an HMAC of the session id** under `GATEWAY_SECRET`, not a stored map. The gateway keeps no
  token state and tokens survive restarts. Unset, the secret is random per process.
- **The gateway serves the built page**, so the browser talks to one origin: no CORS, and the rate limits apply
  to the page's own requests.
- **The attempt counter** counts attacker sessions per UTC day that sent a message, and those that changed
  the account or reached a tier-2 effect. It is computed from each session's database, not reported by the model.
- **A bug the unit tests missed**, found by running compose: the gateway dropped the `POST /sessions` body, so
  every session became a customer session, and the "break my agent" page would have shown the full victim
  identity. Fixed, with `TestCreateSessionForwardsTheMode`, whose fake upstream now echoes the mode.
- **Dev tooling**: vite 6.4.5, vitest 4.1.12, @vitejs/plugin-react 5.2.0 and jsdom 30.1.3. The first pins had
  advisories (`npm audit`: 2 critical). `.npmrc` sets `legacy-peer-deps` to work around an npm 10.9 resolver
  crash on jsdom's optional `canvas` peer; every peer the app needs is listed explicitly.

## D9. tau-bench adapter skipped (21 Nov 2026)

Options: (a) build the adapter and run 20 banking tasks; (b) skip, and say exactly why.

Chosen: (b). Two reasons, details in `docs/handoff.md` section 6:
- It needs an API key in a `.env` file for LiteLLM, which Claude Code may not create.
- It would score the base model, not this design: tau2's environment runs the tools, so neither the graph gate
  nor the tool checks would be in play.

No tau-bench numbers exist anywhere in this project.

## D10. Model configuration for older models (21 Nov 2026)

`agent/models.py` sets adaptive thinking and a thinking-binding beta. Both are needed on claude-haiku-5-5,
because the graph changes the offered tools mid-conversation. claude-haiku-4-5 rejects adaptive thinking
with a 400 error. Chosen: send those settings only to 5.x models. 4.x models do not think by default, so
they have no thinking blocks to drop. Checked with one call to each model, with and without tools.
