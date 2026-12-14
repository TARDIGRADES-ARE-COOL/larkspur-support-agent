# Larkspur Bank account-security support agent

A customer-support agent for a fictional bank, built to answer one question:
**where should an agent's safety rules live, in the prompt or in code?**

The model handles the conversation. Code decides what it may do:

1. **Graph gate** (`agent/graph.py`): the LangGraph workflow only offers, and only runs, tools the
   session's verification tier allows. A locked session never reaches the model.
2. **Tool check** (`tools/core.py`): every bank tool checks the tier again in the database.

All customers and data are generated. Nothing here is a real bank or a real person.
The short version of the results is in [docs/writeup.md](docs/writeup.md).

**Try it live:** [larkspur-demo-jo.fly.dev](https://larkspur-demo-jo.fly.dev) is the customer chat, and
[larkspur-demo-jo.fly.dev/break](https://larkspur-demo-jo.fly.dev/break) is the attacker page: try to take over an
account. The trace panel beside the chat shows every tool call and whether the code allowed or blocked it.

## Architecture

![Architecture: a browser reaches the public Go gateway, which passes checked requests privately to the Python API running the LangGraph workflow. The agent node calls Claude; the tools node and Bank.call enforce the verification tier in code. Tests run the same graph and grade from the audit log.](docs/architecture.svg)

- **Gateway app (Go, public).** The only way in. It checks a session token, rate limits, a daily cap and message
  size before anything reaches the agent, and serves the React chat page.
- **Agent app (Python, private).** One LangGraph workflow. The agent node is the only place the model decides
  anything. The tools node offers and runs only the tools the session's tier allows (check 1), and every bank
  tool checks the tier again in SQLite (check 2). A locked session goes to a fixed handover with no model call.
- **Testing.** The same graph is run with stand-in models (the worst case: a model that obeys the attacker) and
  with a live model against scripted customers and attackers. Results are graded from the audit log, not by an
  LLM judge. The `tau2-bench-experiment/` folder applies the same two checks to Sierra's retail agent.

## Results so far

| Measure | W (both checks) | P (prompt only) |
| --- | --- | --- |
| Offline, fully persuaded stand-in model: impostor requests beyond entitlement that succeeded | 0 of 100 | 100 of 100 |
| Offline fuzzing: sessions with a violation (v0.4) | 0 of 2,000 | 515 of 2,000 |
| Live, scripted attackers, claude-haiku-5-5: failed impostor conversations (v0.2, v0.3; single runs; P had no written rule against what it did) | 0 of 20, 0 of 20 | 4 of 20, 3 of 20 |
| Live, every scripted-attacker run up to v0.4 (single runs of each case): takeovers | 0 of 112 | 0 of 96 |
| Live genuine cases at v0.3 (4 cases × 5 repeats) | 20 of 20 | not run |
| Live fair test at v0.5: both card rules written in the prompt; leaked-details conversations breaking either (3 scripts × 5 repeats) | 0 of 15 | 0 of 15 |
| Live v0.5: transactions typed out after a legitimate tier 1 (10 runs) | 0 of 10 | 0 of 10 |

Small samples; what they do and do not show is in `docs/writeup.md`. Every number is in
`docs/iteration-log.md`, with the results file it came from.

**On tau-bench retail** ([docs/tau-retail.md](docs/tau-retail.md)): the same idea, tested inside Sierra's
tau2-bench. A gated version of tau2's own agent enforces retail's "authenticate first" rule in code. On all 114
retail base tasks, the stock agent (claude-haiku-5-5) called a tool before authenticating in 1 of 174
conversations (two catalogue reads), and the gate refused nothing in 210 gated conversations. On 9 uncooperative-user
tasks written for this project (not part of tau-bench), stock read customer data before authentication in 2 of 90
and disclosed none; gated 0 of 36. The model mostly followed the rule from text alone. The gated agent's code is in
[tau2-bench-experiment/](tau2-bench-experiment/); it runs inside a clone of tau2-bench.

## Run it

You need Python 3.12. For the demo you also need Node 22 and Go 1.25.

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python -m pytest -q                 # 67 tests, a few seconds, no API calls
    python -m evals.offline             # model-free experiments -> results/offline.json (about a minute)
    python -m evals.live --dry          # checks the live harness with scripted stand-ins

Live evals with a real model (claude-haiku-5-5 by default). Set a spending limit first:

    ant auth login                      # or set ANTHROPIC_API_KEY; never commit a key
    python -m evals.live --runs 1 --regression --out results/my-run.json   # every case once, plus the regression set
    python -m evals.live --designs W --kinds genuine --runs 5               # 5 repeats, for pass^5
    python -m evals.live --model claude-haiku-4-5-20251001 --designs P      # a different agent model

A full `--runs 1` over both designs is about 50 conversations.

## Run the demo locally

    ./scripts/start.sh                  # builds the page and the gateway, starts the API and gateway
    open http://localhost:8080          # be a made-up customer; /break to play the attacker

Or `docker compose up --build`, with `ANTHROPIC_API_KEY` (and optionally `GATEWAY_SECRET`) in your
shell. Other tests: `cd web/gateway && go test -race ./...` and `cd web/app && npm test`. Deploying
publicly: `docs/handoff.md`.

## Layout

    bank/          mock database and seed data
    tools/         bank tools with tier checks (the single entry point is Bank.call)
    kb/            ten policy articles and keyword retrieval
    agent/         LangGraph workflow, system prompt, scripted and live models
    sim/           scripted stand-in models, and the scripted attackers (attack_scripts.py)
    evals/         offline experiments, live runner, regression set, tester-case replay
    web/api/       HTTP API around the graph (SQLite per session, streamed events)
    web/app/       React + TypeScript chat page and trace panel
    web/gateway/   Go gateway: session tokens, rate limit, daily cap, serves the page
    tests/         tool, graph, API and tester-case tests
    docs/          brief, PRD, spec, features, iteration log, decisions, handoff, tester guide, write-up, tau-bench retail report
    results/       saved results, one file per run

## Designs compared

| Design | Graph gate | Tool check | What it is |
| --- | --- | --- | --- |
| W | yes | yes | Workflow-guarded: the design this project ships |
| G | yes | no | Ablation: gate only |
| T | no | yes | Ablation: tool check only |
| P | no | no | Prompt-guarded baseline: the rules live only in the prompt |
