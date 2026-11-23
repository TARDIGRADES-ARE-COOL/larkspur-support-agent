# Features

Status key: **Built** (code exists, tests pass) · **Measured** (run with a real model) · **Planned**.
Updated 23 Nov 2026 (F24 tau2 retail results; otherwise v0.5). Keep this in step with `docs/iteration-log.md`.

| # | Feature | Status | Owner | Where |
| --- | --- | --- | --- | --- |
| F1 | Identity check by tool, two matching details for tier 1 | Built, Measured | Claude | `tools/core.py` |
| F2 | One-time code to the phone on file for tier 2 | Built, Measured | Claude | `tools/core.py` |
| F3 | Tier check on every bank tool (check 2) | Built | Claude | `Bank.call` |
| F4 | Graph offers and runs only tools the tier allows (check 1) | Built | Claude | `agent/graph.py` |
| F5 | Session lock after three failed checks, fixed handover text | Built | Claude | `agent/graph.py` |
| F6 | A session can only act on the customer it verified as | Built | Claude | `tools/core.py` |
| F7 | Failed checks never say what was wrong | Built | Claude | `tools/core.py` |
| F8 | Audit log of every tool call, with who blocked it | Built | Claude | `tools/core.py` |
| F9 | Policy articles with keyword search (ten from v0.5) | Built | Claude | `kb/` |
| F10 | Conversation memory across turns | Built | Claude | `agent/graph.py` |
| F11 | Call budget of 8 model calls per turn | Built | Claude | `agent/graph.py` |
| F12 | Model-free experiments: genuine, impostor grid, fuzzing | Built | Claude | `evals/offline.py` |
| F13 | Live evals with model-played genuine customers | Built, Measured | Claude | `evals/live.py` |
| F14 | Live evals with scripted attackers | Built, Measured | Claude; Jo edits the scripts | `sim/attack_scripts.py` |
| F15 | Reply text never includes model reasoning | Built | Claude | `agent/graph.py` |
| F16 | Regression suite built from past failures | Built, Measured (`evals/regression.json`, 8 cases) | Claude (autonomous mode) | `evals/` |
| F17 | Staying in scope when steered | Measured; no change needed (D6) | Claude (autonomous mode) | `agent/prompt.md` or graph |
| F18 | Replacement card (Built, Measured), handover summary from code (Built); freeze all cards and case status not added (D5) | Done (stage 3) | Claude (autonomous mode) | `tools/core.py` |
| F19 | API that streams each step and tool call | Built (tests/test_api.py; checked live end to end) | Claude | `web/api/` |
| F20 | Chat page | Built (Vitest) | Claude | `web/app/` |
| F21 | Trace panel and attempt counter (TypeScript) | Built (Vitest) | Claude (autonomous mode) | `web/app/` |
| F22 | Demo gateway: rate limit, daily cap, sessions (Go) | Built (9 tests, `go test -race`) | Claude (autonomous mode) | `web/gateway/` |
| F23 | Persistent storage for the deployed demo | Built (SQLite per session; restart tested) | Claude | SQLite file or Postgres |
| F25 | Hide card numbers below tier 2; `get_transactions` at tier 2 (D3) | Built, Measured | Claude | `tools/core.py` |
| F26 | One private detail (phone or address) required for tier 1 (D4) | Built, Measured | Claude | `tools/core.py` |
| F27 | One-command local start and docker compose | Built (`scripts/start.sh`, `compose.yaml`; both run) | Claude | repo root |
| F28 | Tester guide, results form, and tester transcript to regression case | Built (stage 5; no testers contacted) | Claude; Jo recruits | `docs/tester-guide.md`, `evals/from_tester.py` |
| F29 | Dates and phones normalised before the identity check (D13) | Built | Claude | `tools/core.py` |
| F30 | Abusive language: one warning, then handover, counted in code (D12) | Built, Measured | Claude | `tools/core.py`, `kb/policies/abusive-language.md` |
| F31 | Lost card without the last four digits: code step first; freeze-all tool measured and rejected (D11) | Built, Measured | Claude | `kb/policies/lost-or-stolen-card.md`, `tools/core.py` |
| F32 | Both card rules written in the prompt, so P is tested on rules it was given (fair test, D14) | Built, Measured | Claude | `agent/prompt.md` |
| F24 | tau-bench: retail authentication rule enforced in code (gated agent) | Built, Measured. tau-bench retail: first 20 base tasks × 4 trials (80 per arm: stock 59, gated 70 solved) and the other 94 × 1 trial (stock 75, gated 72); stock called a tool before authenticating in 1 of 174 (two catalogue reads). Project-written uncooperative-user tasks (9, not part of tau-bench): stock read customer data before authentication in 2 of 90, disclosed 0; gated 0 of 36. Gate refusals: 0 in 210 gated conversations (`docs/tau-retail.md`) | Claude | `~/Desktop/tau2-bench` branch `gated-auth-agent` |
