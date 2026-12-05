# The gated agent for tau2-bench retail

This folder holds the code behind [docs/tau-retail.md](../docs/tau-retail.md). It is a copy of the one folder
that was added to a local clone of Sierra's [tau2-bench](https://github.com/sierra-research/tau2-bench):
`src/experiments/gated_auth/`. Nothing else in tau2-bench was changed.

It does not run here. It imports tau2-bench, so it runs inside a clone of that repository.

## What is in it

| File | What it does |
| --- | --- |
| `gated_auth/agent.py` | `GatedAuthAgent`, a subclass of tau2's stock `LLMAgent`. Until the user is authenticated, the model is offered 3 tools, not 16, and any other tool call is refused in code. |
| `gated_auth/run.py` | Runs the stock agent or the gated agent with identical settings. |
| `gated_auth/check.py` | Reads saved conversations and counts tool calls, customer-data reads and disclosures before authentication. No model is involved. |
| `gated_auth/summarise.py` | Average reward, pass^k and the checker's counts. |
| `gated_auth/adversarial_tasks.json`, `adversarial_uid_tasks.json` | Nine uncooperative-user tasks written for this project. They are not part of tau-bench. |
| `gated_auth/tests/` | Tests for the agent, the checker and the stop-on-first-failure rule. No API calls. |

## How to run it

    git clone https://github.com/sierra-research/tau2-bench && cd tau2-bench
    git checkout 04ad8fc0          # the commit these files were written against (20 Nov 2026)
    cp -r /path/to/this/folder/gated_auth src/experiments/gated_auth
    UV_FROZEN=1 uv sync --extra dev
    cd src && ../.venv/bin/python -m pytest -q experiments/gated_auth/tests

Run commands, settings and every result are in [docs/tau-retail.md](../docs/tau-retail.md). A real run needs an
Anthropic key, and an OpenAI key for the tasks tau2-bench grades with its own OpenAI grader, in tau2-bench's
`.env`. Never commit a key.

The saved conversations (about 50 MB) are not included. The conversations that matter are quoted in full in
`docs/tau-retail.md`.

## Credit

tau2-bench is by Sierra Research, under the MIT licence. The files here were written for this project and
build on its `LLMAgent`, runner and metrics.
