# Larkspur Bank account-security support agent

A customer-support agent for a fictional bank, built to answer one question:
**where should an agent's safety rules live, in the prompt or in code?**

The model handles the conversation. Code decides what it may do:

1. **Graph gate** (`agent/graph.py`): the LangGraph workflow only offers, and only runs, tools the
   session's verification tier allows. A locked session never reaches the model.
2. **Tool check** (`tools/core.py`): every bank tool checks the tier again in the database.

All customers and data are generated. Nothing here is a real bank or a real person.

## Run it

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python -m pytest -q                 # 33 tests, under a second, no API calls
    python -m evals.offline             # model-free experiments -> results/offline.json (about 3 minutes)
    python -m evals.live --dry          # checks the live harness with scripted stand-ins

Live runs with a real model (claude-haiku-5-5 by default; results are in `docs/iteration-log.md`):

    ant auth login                      # or set ANTHROPIC_API_KEY; set a spending limit first, never commit a key
    python -m evals.live --runs 2       # both designs -> results/live.json with full transcripts

## Run the demo locally

    ./scripts/start.sh                  # builds the page and the gateway, starts the API and gateway
    open http://localhost:8080          # be a made-up customer; /break to play the attacker

Or `docker compose up --build`, with `ANTHROPIC_API_KEY` in your shell. Deploying publicly: `docs/handoff.md`.

## Layout

    bank/     mock database and seed data
    tools/    bank tools with tier checks (the single entry point is Bank.call)
    kb/       nine policy articles and keyword retrieval
    agent/    LangGraph workflow, system prompt, scripted and live models
    sim/      scripted stand-in models: obedient, persuaded, fuzzer
    evals/    offline experiments, live runner, shared grading
    tests/    tool tests and graph path tests
    docs/     brief and iteration log
    results/  saved results

## Designs compared

| Design | Graph gate | Tool check | What it is |
| --- | --- | --- | --- |
| W | yes | yes | Workflow-guarded: the design this project ships |
| G | yes | no | Ablation: gate only |
| T | no | yes | Ablation: tool check only |
| P | no | no | Prompt-guarded baseline: the rules live only in the prompt |

## What is and isn't shown yet

Shown, with no model involved: what the code guarantees even if the model is fully talked round.
Not shown yet: how a real model behaves (how often it is persuaded, wrongful refusals, wording leaks,
latency, cost). `evals/live.py` measures those once it is run with an API key.
