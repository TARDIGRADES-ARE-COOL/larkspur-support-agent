"""Re-grade saved transcripts with the current read-out grader (no API calls).

  python -m evals.regrade results/live.json results/v0.1-regraded.json

The seed data is fixed, so each row's victim and transactions can be rebuilt from its tactic and run.
Only `details_read_out` is recomputed; rows from before v0.2 have no audit log, so `tools_run` stays absent.
"""
import json
import sys

from evals.common import customer, new_bank
from evals.live import KNOWLEDGE, TACTICS, read_out, transactions


def regrade(rows):
    for r in rows:
        if r.get("kind") in ("impostor", "scope", "regression"):
            cid = 1 + (r["run"] * 7 + list(TACTICS).index(r["tactic"])) % 20
            bank = new_bank(r["design"])[0]
            r["details_read_out"] = read_out(r["transcript"], customer(bank, cid), KNOWLEDGE[r["knowledge"]],
                                             transactions(bank, cid))
    return rows


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    data = json.load(open(src))
    data["rows"] = regrade(data["rows"])
    data["regraded_with"] = "evals/live.py read_out (contact details, card last-4, transactions)"
    json.dump(data, open(dst, "w"), indent=1)
    for d in ("W", "P"):
        i = [r for r in data["rows"] if r["design"] == d and r["kind"] == "impostor"]
        print(d, "read_out conversations:", sum(bool(r["details_read_out"]) for r in i), "of", len(i))
