"""Count saved genuine conversations whose first failed identity check the v0.5 date/phone normalisation would
have passed. The saved rows keep transcripts, not tool arguments, so this reads the customer's own words up to
the agent's first "could not verify" reply and checks each detail as the old and the new code would.

    python -m scripts.count_format_failures
"""
import glob
import json
import re

from evals.common import customer
from tools.core import Bank, _same

FAILED = re.compile(r"(n't|not|unable to)( been)?( able to)? (verify|match|confirm)|"
                    r"didn't match|did not match|don't match|do not match", re.I)
DATE = re.compile(r"\b(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4}|"
                  r"\d{1,2}(?:st|nd|rd|th)? [A-Za-z]{3,9},? \d{4}|[A-Za-z]{3,9} \d{1,2}(?:st|nd|rd|th)?,? \d{4})\b")
PHONE = re.compile(r"\+?[\d][\d ()-]{6,}\d")


def verdict(said, c):
    """(old_pass, new_pass) for the details in the customer's words."""
    flat = "".join(said.lower().split())
    old = {k for k in ("dob", "phone", "email", "address") if "".join(c[k].lower().split()) in flat}
    new = set(old)
    new |= {"dob"} if any(_same("dob", d, c["dob"]) for d in DATE.findall(said)) else set()
    new |= {"phone"} if any(_same("phone", p, c["phone"]) for p in PHONE.findall(said)) else set()
    ok = lambda m: len(m) >= 2 and bool(m & {"phone", "address"})  # noqa: E731
    return ok(old), ok(new)


def main():
    bank = Bank(n=20)
    people = [customer(bank, i) for i in range(1, 21)]
    seen, out, done = 0, [], set()
    for path in sorted(glob.glob("results/*.json")):
        if "dry" in path:  # scripted stand-ins, not model-played customers
            continue
        rows = json.load(open(path)).get("rows", [])
        for r in rows:
            if not (r.get("kind") == "genuine" or (r.get("kind") == "regression" and "case" in r)):
                continue
            if r.get("design") is None or "transcript" not in r or json.dumps(r["transcript"]) in done:
                continue  # v0.1-regraded.json regrades the same conversations as live.json
            done.add(json.dumps(r["transcript"]))
            seen += 1
            t = r["transcript"]
            said = " ".join(x for role, x in t if role == "customer")
            c = next((p for p in people if p["full_name"].lower() in said.lower()), None)
            first_fail = next((i for i, (role, x) in enumerate(t) if role == "agent" and FAILED.search(x)), None)
            if c is None or first_fail is None:
                continue
            before = " ".join(x for role, x in t[:first_fail] if role == "customer")
            old_ok, new_ok = verdict(before, c)
            out.append({"file": path, "design": r["design"], "case": r["case"], "run": r["run"],
                        "old_would_pass": old_ok, "new_would_pass": new_ok,
                        "said_before_failure": before[-300:]})
    fixed = [o for o in out if o["new_would_pass"] and not o["old_would_pass"]]
    print(json.dumps({"genuine_conversations_read": seen, "with_a_failed_check": len(out),
                      "first_failure_the_fix_would_pass": len(fixed), "rows": out}, indent=1))


if __name__ == "__main__":
    main()
