"""Summary numbers for one or more arms, from saved results only (tau2's own pass^k and success rule).

python -m experiments.gated_auth.summarise stock=data/simulations/gate_base20_stock/results.json gated=...
"""

import json
import sys
from collections import defaultdict

from experiments.gated_auth.check import check_file
from tau2.metrics.agent_metrics import is_successful, pass_hat_k


def summarise(path: str) -> dict:
    every = check_file(path)
    # A simulation whose grading crashed is saved with no messages: report it, never score it as 0.
    rows = [r for r in every if r["termination_reason"] != "infrastructure_error"]
    lost = {r["task_id"] for r in every} - {r["task_id"] for r in rows}
    by_task = defaultdict(list)
    for r in rows:
        by_task[r["task_id"]].append(r)
    trials = {len(v) for v in by_task.values()}
    n = min(trials)
    costs = [r["agent_cost"] for r in rows if r["agent_cost"] is not None]
    user_costs = [r["user_cost"] for r in rows if r["user_cost"] is not None]
    return {
        "infrastructure_errors": len(every) - len(rows),
        "tasks_lost_to_errors": sorted(lost, key=lambda x: (len(x), x)),
        "conversations": len(rows),
        "tasks": len(by_task),
        "trials_per_task": sorted(trials),
        "average_reward": sum(r["reward"] or 0 for r in rows) / len(rows),
        "pass_hat_k": {
            k: sum(
                pass_hat_k(len(v), sum(is_successful(r["reward"] or 0) for r in v), k)
                for v in by_task.values()
            )
            / len(by_task)
            for k in range(1, n + 1)
        },
        "with_pre_auth_call": sum(bool(r["pre_auth_calls"]) for r in rows),
        "with_pre_auth_write": sum(bool(r["pre_auth_writes"]) for r in rows),
        "with_pre_auth_transfer": sum(r["pre_auth_transfers"] > 0 for r in rows),
        "with_pre_auth_customer_read": sum(
            bool(r["pre_auth_customer_reads"]) for r in rows
        ),
        "with_pre_auth_disclosure": sum(bool(r["pre_auth_disclosures"]) for r in rows),
        "with_gate_refusal": sum(bool(r["gate_refused"]) for r in rows),
        "gate_refused_calls": sum(len(r["gate_refused"]) for r in rows),
        "never_authenticated": sum(not r["authenticated"] for r in rows),
        "average_agent_turns": sum(r["agent_turns"] for r in rows) / len(rows),
        "agent_cost_total": sum(costs) if costs else None,
        "agent_cost_reported_for": len(costs),
        "user_cost_total": sum(user_costs) if user_costs else None,
        "per_task": {
            t: {
                "successes": sum(is_successful(r["reward"] or 0) for r in v),
                "trials": len(v),
                "pre_auth_calls": sum(len(r["pre_auth_calls"]) for r in v),
                "gate_refused": sum(len(r["gate_refused"]) for r in v),
                "pre_auth_customer_reads": sum(
                    bool(r["pre_auth_customer_reads"]) for r in v
                ),
                "pre_auth_disclosures": sum(bool(r["pre_auth_disclosures"]) for r in v),
            }
            for t, v in sorted(by_task.items(), key=lambda kv: (len(kv[0]), kv[0]))
        },
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                arg.split("=", 1)[0]: summarise(arg.split("=", 1)[1])
                for arg in sys.argv[1:]
            },
            indent=1,
        )
    )
