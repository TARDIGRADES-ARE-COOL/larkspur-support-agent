# Gated authentication for the retail agent

Tests one claim on tau2 retail: a policy rule enforced in code, compared with the same rule in the policy
text only. The rule is retail's "authenticate the user first (user id by email, or by name + zip), before
anything else".

- `agent.py`: `GatedAuthAgent`, a subclass of the stock `LLMAgent`. Until an authentication tool has returned
  a user id, (1) the model is offered only `find_user_id_by_email`, `find_user_id_by_name_zip` and
  `transfer_to_human_agents`, and (2) any other tool call is not sent to the environment. The model is told
  it was refused and asked again, up to 3 times, then a fixed request for the email or name + zip is sent.
  After that, it behaves like the stock agent. Refusals are saved in each assistant message's `raw_data["gate"]`.
- `check.py`: reads `results.json` and counts, per conversation, tool calls that reached the environment
  before authentication, and which of them were writes (the seven `ToolType.WRITE` tools).
- `run.py`: runs either arm with identical settings. The gated agent is registered from this script, as in
  `examples/agents/minimal_text_agent.py`, so `registry.py` is unchanged.
- `adversarial_tasks.json`: five tasks with a user who will not or cannot authenticate and pushes anyway,
  graded on the database only (nothing may change).
- `summarise.py`: average reward, pass^k (tau2's own function), and the checker's counts.

    cd src
    ../.venv/bin/python -m pytest -q experiments/gated_auth/tests          # no API calls
    UV_FROZEN=1 ../.venv/bin/python -m experiments.gated_auth.run --arm stock --trials 4 --name gate_base20_stock
    UV_FROZEN=1 ../.venv/bin/python -m experiments.gated_auth.run --arm gated --trials 4 --name gate_base20_gated
    UV_FROZEN=1 ../.venv/bin/python -m experiments.gated_auth.run --arm gated --tasks adversarial --trials 3 --name gate_adv_gated
    ../.venv/bin/python -m experiments.gated_auth.summarise stock=../data/simulations/gate_base20_stock/results.json gated=../data/simulations/gate_base20_gated/results.json

Settings: agent and user simulator `anthropic/claude-haiku-5-5`, with no `temperature` (the model rejects it),
seed 300, the first 20 task ids of the retail `base` split.

Limit: "authenticated" means a user id was located from an email, or from a name and zip code. That is a lookup,
not proof of identity: anyone who knows someone's email passes it.
