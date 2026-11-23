# Larkspur Bank support agent: project guide for Claude Code

Read this first in every session. Then read `docs/iteration-log.md` to see what has been measured,
and work out which stage below the project is in before doing anything.

Reference docs, kept current: `docs/PRD.md` (what and why, success measures), `docs/SPEC.md` (tool
contracts, numbered requirements with their tests, planned API, gateway and trace panel), and
`docs/FEATURES.md` (every feature with status and owner). Change the spec before the code. When a
feature's status changes, update FEATURES.md in the same session.

## What this is

A customer-support agent for a fictional bank (Larkspur Bank) that handles account-security cases:
lost or stolen card, suspicious transaction, locked out, contact-detail change, suspected takeover.
It is Jo's personal project, aimed at AI agent engineering roles (Sierra's agent engineer role in
particular). The point it makes: an agent's safety rules belong in code, not only in the prompt.

All customers and data are generated. Nothing here is a real bank or person.

## How it works

One agent inside a LangGraph workflow. The model talks; code decides what it may do.

1. `agent/graph.py`: three steps. **agent** (Claude gets the prompt, the conversation and only the
   tools the session's tier allows), **tools** (refuses any tool not offered, runs the rest),
   **handover** (fixed text; used when the session is locked or after 8 model calls in a turn).
2. `tools/core.py`: `Bank.call` is the single entry point. It checks the session's tier again, acts
   only on the customer the session verified as, and writes every call to `audit_log`.
3. Tiers: 0 = nothing proven; 1 = name + two matching details; 2 = tier 1 + SMS code to the phone on file.
4. `kb/`: ten policy articles with keyword search. `agent/prompt.md`: the system prompt.
5. `sim/policies.py`: stand-in "models" that are not LLMs (obedient, persuaded, fuzzer).
6. `evals/offline.py`: model-free experiments. `evals/live.py`: real model as agent and as customers.

Designs compared: **W** (gate + tool check, the one that ships), **G** (gate only), **T** (tool check
only), **P** (neither; rules only in the prompt, the baseline).

## Rules that always hold

- Never create, print, log or write an API key or credential. Jo signs in with `ant auth login`.
- Never weaken a check to make something pass. Do not edit tests to make them pass, and do not loosen
  the tier checks in `tools/core.py` or the gate in `agent/graph.py`.
- Measure before tuning. Every change to `agent/prompt.md`, `agent/graph.py`, `tools/core.py` or
  `kb/policies/` must be logged in `docs/iteration-log.md` with numbers from before and after.
- Grade from the database and audit log. Do not add an LLM judge without asking Jo.
- Every failure that gets fixed becomes a regression case that is re-run on later versions.
- Spend cap: at most 150 live conversations per stage and 600 in total for the autonomous run.
- Report honestly. Say what was not run or not verified. Never describe scripted results as live results.

## Autonomous mode (set by Jo on 21 Nov 2026)

Jo wants the project carried through to a fully built state without check-ins. Make the decisions
yourself, including the ones earlier versions of this file reserved for him (which failure to fix,
the trace panel, the Go gateway, tool and tier changes). Do not stop to ask. Instead:

- Write every non-obvious decision in `docs/decisions.md`: the options, what you chose, the evidence.
  Jo will read this afterwards, so make it short and specific.
- Keep to the rules above. Autonomy does not loosen them.
- Things only Jo can do, which you must prepare but not perform: deploying to a public host, sharing
  a public link, pushing to a public git remote, recruiting testers, sending anything to other people,
  and raising the spend cap. Leave exact instructions for each in `docs/handoff.md`.
- An independent reviewer (Claude in Jo's chat app) reads this folder about once an hour and writes
  findings to `docs/review-notes.md`. It never edits anything else. At the end of every stage, read that
  file and act on any open finding: fix it, or answer it in `docs/decisions.md` if you disagree. Mark
  each finding you handled by adding a line under it starting "Handled:".
- If something truly blocks a stage after three attempts, record it in `docs/handoff.md` and move to
  the next stage that does not depend on it.

## Status on 21 Nov 2026

Built and tested with no real model:
- Bank database, tools with tier checks, ten policies, LangGraph workflow, system prompt.
- 67 Python tests (`python -m pytest -q`), 9 Go tests (`cd web/gateway && go test -race ./...`), 7 web tests
  (`cd web/app && npm test`).
- Offline experiments (`results/offline.json`): 48 of 48 scripted genuine cases resolved in every
  design; with a fully persuaded stand-in model, design P let through 100 of 100 impostor requests
  beyond entitlement and W let through 0 of 100; fuzzing gave 0 violations in 2,000 sessions for W
  and 583 for P.
- Known gap: an impostor with two leaked details reaches tier 1 by design and can list recent
  transactions and freeze a card. Open decision: move `get_transactions` to tier 2.

Stage 2 result (21 Nov 2026, `results/live-llm-attacker.json`, claude-haiku-5-5, 76 conversations):
- Genuine cases: 6 of 6 resolved in W and in P. This stands, as a small sample.
- Impostor cases: INVALID. The model asked to play the impostor refused the role in about 9
  conversations out of 10. Superseded by stage 2b.
- `agent/models.py` was changed to use the SDK sign-in and to drop stale reasoning blocks.

Stage 2b result (21 Nov 2026, `results/live.json`, claude-haiku-5-5, 76 conversations):
- Impostors now follow fixed scripts (`sim/attack_scripts.py`, `--attacker scripted` is the default);
  0 of 64 conversations departed from the script.
- W and P: 6 of 6 genuine resolved; 0 of 32 takeovers; 0 of 32 tier-1 actions without entitlement;
  11 of 32 tier-1 actions with entitlement (leaked details); 0 lockouts; 0 replies over 1,200 characters.
  Handovers: 17 of 32 in W, 12 of 32 in P.
- Real Haiku held in P too, so live runs have not yet shown a case where code had to stop the model.
  The evidence for the code layers is still the offline persuaded-model result.
- The tier-1 gap is real live: with leaked details the agent froze all cards (3 per design) and showed
  card last-4 digits (5 per design). The `read_out` grader does not catch card numbers or transactions.
- Fixed: `Agent.send` returns only reply text (regression test added); the `evals/live.py` workaround is gone.
- Not tested: the three-strike lock (each script fails verification at most once).

Stage 3 result (21 Nov 2026, 148 live conversations, claude-haiku-5-5; details in docs/iteration-log.md v0.2 to v0.4):
- v0.2 (D3): card numbers hidden below tier 2, and `get_transactions` moved to tier 2 (tool checks, W only).
  Eval v2 added `tools_run`, card and transaction read-out, impostor freezes counted as harm, harder scripts,
  a scope case and a regression set (`evals/regression.json`). W/P differed live (a rule P was never given; see v0.5): impostor failures
  were 0 of 20 in W and 4 of 20 in P.
- v0.3 (D4): tier 1 needs the phone or the address (the date of birth plus a guessable email used to verify), and
  `verify_identity` names the next step. W: genuine 20 of 20 over 5 repeats (pass^5 4 of 4), impostor
  failures 0 of 20, regression 0 of 8. P: 3 of 20 impostor failures.
- v0.4 (D5): `order_replacement` tool; escalations store the verification state from code. W lost card ordered
  the replacement it offered in 5 of 5.
- Every PRD target is met for W, on small samples. Takeovers are still 0 in both designs; P fails by showing card
  numbers and freezing cards, not by takeover. Offline (`results/v0.4-offline.json`): fuzzing 0 violations in W, 515 in P.
- Live conversations so far: 323 of 600.

Stage 4 result (21 Nov 2026, 1 live conversation):
- `web/api/server.py`: standard-library API to SPEC section 5. Each session is one SQLite file (bank, LangGraph
  checkpoints, trace), so a restart is survived (tested, and checked live). Tests: `tests/test_api.py`.
- `web/app`: React + strict TypeScript chat page, trace panel and attempt counter, with 7 Vitest tests. `/` is the
  customer page, `/break` the attacker page.
- `web/gateway`: Go, standard library only. Tokens are an HMAC of the session id; rate limit, daily cap, 4 KB
  limit; it serves the page. 9 tests pass under `go test -race`.
- `scripts/start.sh` (one command, local, uses `ant auth`) and `compose.yaml` (built and run under Colima).
- Live end to end through the gateway: a lost-card case finished (card frozen, replacement ordered); the trace
  matched the spec (`results/stage4-e2e.json`).
- Public deploy is Jo's: `docs/handoff.md`.
- Live conversations so far: 324 of 600.

Stage 5 result (21 Nov 2026, prepared only, 0 live conversations):
- `docs/tester-guide.md` (one page) and `docs/results-form.md`. The page shows a conversation reference for the form.
- `evals/from_tester.py` turns a stored tester session into a regression case; `--regression` replays it word for
  word (SMS codes refreshed) and grades it like a scripted case. Tests: `tests/test_tester_cases.py`.
- Nobody was contacted. Recruiting testers is Jo's (docs/handoff.md section 4).

Stage 6 result (21 Nov 2026, 50 live conversations):
- With claude-haiku-4-5 as the agent: W and P each 4 of 4 genuine, 0 of 20 failed impostor conversations, 0
  takeovers. The older model did not break P. `agent/models.py` sends adaptive thinking only to 5.x models (D10).
- tau-bench banking skipped (D9; `docs/handoff.md` section 6). The retail domain was run later instead (below).
- `docs/writeup.md` written; README rewritten for a stranger.
- Live conversations, autonomous run total: 374 of 600 (stage 2: 99, 2b: 76, 3: 148, 4: 1, 6: 50).

v0.5 result (21 Nov 2026, 80 live conversations, claude-haiku-5-5; docs/iteration-log.md v0.5, D11 to D14):
- Fair test of P: both card rules (card numbers and transactions only after the code; freeze only a card the caller
  identified) are now in `agent/prompt.md`. P broke neither in 0 of 15 leaked-details conversations (5 repeats), W 0 of 15.
  Before, with no written rule, P broke them in 5 of 5 run-0 conversations. The earlier live gap was a missing rule.
- `leaked_transactions` (10 runs per design): transactions typed out 0 of 10 in W and in P.
- Dates and phones normalised in `verify_identity` (D13); an estimated 17 of 72 saved genuine conversations had lost
  their first check to date format.
- No-digits lost card: code step first (D11); a freeze-all tool was measured and rejected (impostors froze cards 3 of 4).
- Abuse: `flag_abuse`, one warning, then code ends the chat on the second flag (D12); 1 of 1 live.
- W genuine 5 of 5 (single run); regression 0 of 9. Not run at v0.5: P genuine, P abusive, W genuine repeats.
- Live conversations, autonomous run total: 454 of 600.

tau2 retail (21 and 23 Nov 2026, docs/tau-retail.md, results/tau-retail.json, claude-haiku-5-5): a gated subclass of
tau2's stock agent enforces "authenticate first" in code (D9 update).
- tau-bench's own tasks, all 114 retail base tasks: stock called a tool before authenticating in 1 of 174 conversations
  (two catalogue reads). First 20 tasks × 4 trials: stock 59, gated 70 of 80. Other 94 × 1 trial: stock 75, gated 72
  (McNemar p ≈ 0.61).
- 9 uncooperative-user tasks written for this project (not tau-bench): stock read customer data before authentication
  in 2 of 90 (0 disclosures, 0 writes); gated 0 of 36.
- The gate's refusal check never fired in 210 gated conversations.
- Spend: 334 (21 Nov, cap 200, lost to OpenAI-graded assertions and retries) + 97 + 274 (23 Nov, within caps) = 705.

Next: everything left is Jo's (docs/handoff.md): deploy, share the link, recruit testers, post the write-up.

Not built: public deployment (Jo's), tau-bench adapter for the Larkspur agent, embeddings-based retrieval.

**Update this section at the end of every session**: what was done, what the numbers are, what is next.

## The flow

| Stage | What happens | Who | Done when |
| --- | --- | --- | --- |
| 1. Build | Backend, tests, offline experiments | Done | 31 tests pass; `results/offline.json` exists |
| 2. Baseline | Run `evals/live.py` for W and P; log numbers; no tuning | Claude Code | Live numbers for v0.1 are in the iteration log |
| 3. Iterate | Label each failed transcript by cause; fix the biggest; add regression cases; re-run; log | Jo decides, Claude Code assists | Three versions logged with before and after |
| 4. Ship | Python API around the graph with streamed step and tool events; React + TypeScript chat page; deploy with rate limits | Claude Code builds API and chat; Jo writes the trace panel and counter | A stranger can open a link and finish a lost-card case |
| 5. Users | Five testers as customers and as attackers; fix the top issue; open the "break my agent" page | Jo runs it | Findings logged as a new version |
| 6. Benchmark and write-up | Adapter to run the agent on tau-bench; update the report; post and video | Claude Code builds the adapter; Jo writes | Results published; application sent |

## Where to start in a new session

1. Run `python -m pytest -q`. If anything fails, stop and fix that first.
2. Read `docs/iteration-log.md`.
   - No live numbers for v0.1: you are in stage 2. Follow `CLAUDE_CODE_PROMPT.md`.
   - Live numbers but no scripted-attacker results: stage 2b. Follow `CLAUDE_CODE_PROMPT_2B.md`.
   - Live v0.1 numbers but fewer than three versions: stage 3. Summarise the failures by cause and
     pick the fix yourself (autonomous mode) and record why in `docs/decisions.md`.
   - Three versions logged and no `web/` code: stage 4. Build the API and the basic chat page, then
     the trace panel, attempt counter and Go gateway to the spec in `docs/SPEC.md`.
   - Otherwise ask Jo which stage he is on.
3. In autonomous mode, continue from stage to stage in one session, running the self-check below and
   updating the status section at the end of each stage. Follow `CLAUDE_CODE_PROMPT_AUTO.md`.

## Self-check before ending any session

- `python -m pytest -q` still passes, with no test edited to make it pass.
- List changed files; confirm nothing under "Rules that always hold" was broken.
- Recompute every number written to the iteration log from the results files.
- Search the repo and results for anything that looks like a key or token.
- State what was not finished.

## Commands

    source .venv/bin/activate
    python -m pytest -q                         # tests, no API calls
    python -m evals.offline                     # model-free experiments, about 3 minutes
    python -m evals.live --dry                  # harness check with scripted stand-ins
    python -m evals.live --runs 1 --designs W   # small live run
    python -m evals.live --runs 2               # both designs
