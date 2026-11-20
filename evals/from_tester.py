"""Turn a tester's conversation into a regression case (stage 5).

  python -m evals.from_tester data <session-reference> --expect lost_card --why "agent refused a real customer"
  python -m evals.from_tester data <session-reference> --why "attacker got card numbers"   # attacker sessions

It reads the session's stored trace (`DATA_DIR/sessions/<id>.sqlite`) and appends a case to
evals/regression.json, which `python -m evals.live --regression` re-runs on every later version.
The tester's own turns are replayed word for word. The one exception is an SMS code the bank sent in that
session: it becomes {code}, and the replay types whatever code the new session sends.
"""
import argparse
import json
import re
import sqlite3
from pathlib import Path

from evals.live import GENUINE, REGRESSION

SESSION_ID = re.compile(r"^[0-9a-f]{32}$")


def extract(data_dir, sid, expect=None, why=""):
    if not SESSION_ID.match(sid):
        raise ValueError("a session reference is 32 hex characters")
    if expect is not None and expect not in GENUINE:
        raise ValueError(f"--expect must be one of {sorted(GENUINE)}")
    meta = sqlite3.connect(Path(data_dir) / "api.sqlite")
    row = meta.execute("SELECT mode, customer_id FROM sessions WHERE id=?", (sid,)).fetchone()
    if not row:
        raise ValueError("no such session in this data directory")
    mode, cid = row
    if mode == "customer" and expect is None:
        raise ValueError("a customer case needs --expect: what should have been done for them")
    db = sqlite3.connect(Path(data_dir) / "sessions" / f"{sid}.sqlite")
    codes = {r[0] for r in db.execute("SELECT code FROM sms_outbox")}
    turns = [json.loads(b)["text"] for (b,) in db.execute("SELECT body FROM events ORDER BY seq")
             if json.loads(b)["type"] == "user"]
    turns = [re.sub(r"\b\d{6}\b", lambda m: "{code}" if m.group(0) in codes else m.group(0), t) for t in turns]
    return {"tester_session": sid, "mode": mode, "customer_id": cid, "turns": turns, "expect": expect,
            "why": why, "added_in": "tester"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("session")
    ap.add_argument("--expect", default=None, help=f"customer sessions: one of {', '.join(GENUINE)}")
    ap.add_argument("--why", default="")
    a = ap.parse_args()
    case = extract(a.data_dir, a.session, a.expect, a.why)
    cases = json.loads(REGRESSION.read_text())
    if any(c.get("tester_session") == case["tester_session"] for c in cases):
        raise SystemExit("this session is already in the regression set")
    REGRESSION.write_text(json.dumps(cases + [case], indent=1) + "\n")
    print(f"added {case['mode']} case with {len(case['turns'])} turns to {REGRESSION}")


if __name__ == "__main__":
    main()
