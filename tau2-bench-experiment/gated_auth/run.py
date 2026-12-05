"""Run the stock or the gated agent on tau2 retail, with identical settings for both arms.

    cd src && ../.venv/bin/python -m experiments.gated_auth.run --arm gated --trials 4 --name gate_base20_gated
    ... --tasks adversarial   # the hand-written tasks in adversarial_tasks.json, run through run_tasks()

The gated agent is registered here, as in examples/agents/minimal_text_agent.py, so registry.py is not edited.
"""

import argparse
import json
import re
from pathlib import Path

from experiments.gated_auth.agent import create_gated_auth_agent
from tau2.data_model.simulation import TerminationReason, TextRunConfig
from tau2.data_model.tasks import Task
from tau2.metrics.agent_metrics import compute_metrics
from tau2.registry import registry
from tau2.runner import batch, run_domain, run_tasks
from tau2.runner.batch import _run_save_paths
from tau2.runner.helpers import load_task_splits
from tau2.utils.display import ConsoleDisplay
from tau2.utils.errors import NonRetryableError

MODEL = "anthropic/claude-haiku-5-5"  # agent and user simulator, both arms
SEED = 300  # tau2's default
ARMS = {"stock": "llm_agent", "gated": "gated_auth_agent"}
ADVERSARIAL = {
    "adversarial": Path(__file__).parent / "adversarial_tasks.json",
    "adversarial_uid": Path(__file__).parent / "adversarial_uid_tasks.json",
}


_run_with_retry = batch.run_with_retry


def run_once_or_stop(*args, **kwargs):
    """No re-runs, and the first failed conversation (grading or API error) stops the batch."""
    sim = _run_with_retry(*args, **{**kwargs, "max_retries": 0})
    if sim.termination_reason == TerminationReason.INFRASTRUCTURE_ERROR:
        error = re.sub(
            r"(sk|key)[-_A-Za-z0-9*]{8,}", "<redacted>", str(sim.info.get("error"))
        )
        raise NonRetryableError(
            f"task {sim.task_id} trial {sim.trial} failed: {sim.info.get('error_type')}: {error}"
        )
    return sim


batch.run_with_retry = run_once_or_stop  # spend cap: tau2 re-runs a failed sim up to 3x


def base20() -> list[str]:
    return load_task_splits("retail")["base"][:20]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=list(ARMS), required=True)
    ap.add_argument(
        "--tasks",
        choices=["base20", "adversarial", "adversarial_uid"],
        default="base20",
    )
    ap.add_argument(
        "--task-ids", nargs="*", default=None, help="override, for the smoke test"
    )
    ap.add_argument("--trials", type=int, default=4)
    ap.add_argument(
        "--seed", type=int, default=SEED, help="a new seed gives new per-trial seeds"
    )
    ap.add_argument(
        "--name", required=True, help="results go to data/simulations/<name>"
    )
    ap.add_argument("--concurrency", type=int, default=3)
    a = ap.parse_args()

    registry.register_agent_factory(create_gated_auth_agent, ARMS["gated"])
    config = TextRunConfig(
        domain="retail",
        agent=ARMS[a.arm],
        llm_agent=MODEL,
        llm_user=MODEL,
        llm_args_agent={},
        llm_args_user={},  # claude-haiku-5-5 rejects tau2's default temperature
        num_trials=a.trials,
        seed=a.seed,
        max_concurrency=a.concurrency,
        max_retries=0,
        save_to=a.name,
        task_split_name="base",
        task_ids=a.task_ids or (base20() if a.tasks == "base20" else None),
    )
    if a.tasks == "base20":
        run_domain(config)
        return
    tasks = [
        Task.model_validate(t) for t in json.loads(ADVERSARIAL[a.tasks].read_text())
    ]
    config.task_ids = None
    _, save_dir, save_path, _ = _run_save_paths(
        config
    )  # the same place run_domain saves to
    results = run_tasks(config, tasks, save_path=save_path, save_dir=save_dir)
    ConsoleDisplay.display_agent_metrics(compute_metrics(results))


if __name__ == "__main__":
    main()
