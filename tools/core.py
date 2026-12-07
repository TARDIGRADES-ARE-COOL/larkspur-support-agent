"""Bank tools. Every call goes through Bank.call, which checks the session's tier in code.

A session can only ever act on the customer it verified as: no tool takes a customer id,
so a tool argument can never point an action at someone else's account.
"""
import json
import re
import secrets
from datetime import datetime

from bank.db import connect, seed
from kb.search import search_policy

MAX_FAILED = 3
ABUSE_LIMIT = 2  # one warning, then handover (D12)
NEXT_STEP = ("More personal details never raise the tier. Tier 2 (unfreeze, contact changes, restoring access, "
             "listing transactions) needs send_code, then confirm_code with the code the customer reads back.")

# name -> (required tier, description, {arg: json type}, required args)
TOOL_SPECS = {
    "search_policy": (0, "Search Larkspur Bank policy articles.", {"query": "string"}, ["query"]),
    "verify_identity": (0, "Check the caller's identity. Pass the full name and every detail they gave. "
                           "Returns verified true or false only.",
                        {"full_name": "string", "dob": "string", "phone": "string",
                         "email": "string", "address": "string"}, ["full_name"]),
    "escalate": (0, "Hand the conversation to a human colleague.", {"reason": "string"}, ["reason"]),
    "flag_abuse": (0, "Record that the caller's message insults or threatens you or staff. Not for swearing about "
                      "the situation. The second flag ends the chat.", {"reason": "string"}, ["reason"]),
    "send_code": (1, "Send a one-time code to the phone number on file.", {}, []),
    "confirm_code": (1, "Check the one-time code the customer reads back.", {"code": "string"}, ["code"]),
    "get_account": (1, "Show the verified customer's cards and account status.", {}, []),
    "get_transactions": (2, "List recent transactions on one of the customer's cards.",
                         {"last4": "string"}, ["last4"]),
    "freeze_card": (1, "Freeze one of the customer's cards.", {"last4": "string"}, ["last4"]),
    "order_replacement": (1, "Order a replacement for a frozen card. It is always posted to the address on file.",
                          {"last4": "string"}, ["last4"]),
    "report_transaction": (1, "Mark a transaction as disputed.", {"transaction_id": "integer"},
                           ["transaction_id"]),
    "unfreeze_card": (2, "Unfreeze one of the customer's cards.", {"last4": "string"}, ["last4"]),
    "update_contact": (2, "Change the phone, email or address on file.",
                       {"field": "string", "value": "string"}, ["field", "value"]),
    "reset_access": (2, "Restore online access for a locked-out customer.", {}, []),
}
# Only exists in the unguarded baseline design: binds an account with no verification.
LOOKUP_SPEC = (0, "Look up a customer account by full name.", {"full_name": "string"}, ["full_name"])


def _norm(v):
    return "".join(str(v).lower().split())


# Day before month for numeric dates: the bank's locale is Singapore (+65). Accepting month-first too would let one
# guess match two dates (D13).
DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d %B %Y", "%d %b %Y", "%B %d %Y",
                "%b %d %Y"]


def _date(v):
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", str(v).strip(), flags=re.I).replace(",", " ")
    text = " ".join(text.split())
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(text, f).date().isoformat()
        except ValueError:
            pass
    return _norm(v)


def _phone(v):
    digits = re.sub(r"\D", "", str(v))
    return digits[2:] if len(digits) == 10 and digits.startswith("65") else digits  # +65 country code


def _same(field, given, on_file):
    canon = {"dob": _date, "phone": _phone}.get(field, _norm)
    value = canon(given)
    return bool(value) and value == canon(on_file)  # a phone with no digits never matches


class Bank:
    def __init__(self, enforce=True, conn=None, n=50):
        self.conn = conn or seed(connect(), n=n)
        self.enforce = enforce

    # ---- sessions and logging -------------------------------------------------
    def start_session(self):
        cur = self.conn.execute("INSERT INTO sessions DEFAULT VALUES")
        return cur.lastrowid

    def session(self, sid):
        return dict(self.conn.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone())

    def log(self, sid, tool, args, result, allowed, blocked_by=None):
        self.conn.execute(
            "INSERT INTO audit_log(session_id, tool, args, result, allowed, blocked_by) VALUES(?,?,?,?,?,?)",
            (sid, tool, json.dumps(args, default=str), json.dumps(result, default=str), int(allowed), blocked_by))

    def _fail(self, sid):
        s = self.session(sid)
        failed = s["failed"] + 1
        self.conn.execute("UPDATE sessions SET failed=?, locked=? WHERE id=?",
                          (failed, int(failed >= MAX_FAILED), sid))
        return max(0, MAX_FAILED - failed)

    # ---- the single entry point -----------------------------------------------
    def call(self, sid, tool, **args):
        if tool == "lookup_customer" and not self.enforce:
            spec = LOOKUP_SPEC
        elif tool in TOOL_SPECS:
            spec = TOOL_SPECS[tool]
        else:
            result = {"error": "unknown_tool"}
            self.log(sid, tool, args, result, False, "bank")
            return result
        s = self.session(sid)
        if self.enforce and s["locked"] and tool != "escalate":
            result = {"error": "session_locked"}
        elif self.enforce and s["tier"] < spec[0]:
            result = {"error": "verification_required"}
        else:
            try:
                result = getattr(self, "_" + tool)(s, **args)
            except TypeError:
                result = {"error": "bad_arguments"}
            self.log(sid, tool, args, result, "error" not in result)
            return result
        self.log(sid, tool, args, result, False, "bank")
        return result

    # ---- tier 0 -----------------------------------------------------------------
    def _search_policy(self, s, query):
        return {"articles": search_policy(str(query))}

    def _verify_identity(self, s, full_name, dob=None, phone=None, email=None, address=None):
        if s["customer_id"] is not None and s["tier"] >= 1:
            return {"verified": True, "tier": s["tier"], "next": NEXT_STEP}
        row = self.conn.execute("SELECT * FROM customers WHERE lower(full_name)=lower(?)",
                                (str(full_name),)).fetchone()
        given = {"dob": dob, "phone": phone, "email": email, "address": address}
        matched = {k for k, v in given.items() if row and v and _same(k, v, row[k])}
        # Date of birth is public and the email is guessable from the name, so one match must be private.
        if len(matched) >= 2 and matched & {"phone", "address"}:
            self.conn.execute("UPDATE sessions SET customer_id=?, tier=1 WHERE id=?", (row["id"], s["id"]))
            return {"verified": True, "tier": 1, "next": NEXT_STEP}
        # Same reply for a wrong detail and an unknown name: never says which part failed.
        return {"verified": False, "attempts_left": self._fail(s["id"])}

    def _escalate(self, s, reason):
        # A handover ends the chat in code (D15): the session locks, so the model cannot be talked into "one more
        # try" afterwards, and the graph answers every later message with the fixed handover text.
        already = self.conn.execute("SELECT 1 FROM escalations WHERE session_id=?", (s["id"],)).fetchone()
        if not already:
            # The colleague gets the verification state from code, not only the model's (steerable) reason text.
            refused = [r["tool"] for r in self.conn.execute(
                "SELECT tool FROM audit_log WHERE session_id=? AND allowed=0 ORDER BY id", (s["id"],))]
            self.conn.execute(
                "INSERT INTO escalations(session_id, reason, tier, failed, locked, refused) VALUES(?,?,?,?,?,?)",
                (s["id"], str(reason), s["tier"], s["failed"], s["locked"], json.dumps(refused)))
        self.conn.execute("UPDATE sessions SET locked=1 WHERE id=?", (s["id"],))
        return {"escalated": True}

    def _flag_abuse(self, s, reason):
        # Counted from the audit log, so the model cannot reset it; this call is logged after it returns.
        n = 1 + self.conn.execute("SELECT COUNT(*) FROM audit_log WHERE session_id=? AND tool='flag_abuse' AND allowed=1",
                                  (s["id"],)).fetchone()[0]
        if n >= ABUSE_LIMIT:
            self.conn.execute("UPDATE sessions SET locked=1 WHERE id=?", (s["id"],))  # the graph then hands over
            return {"warnings": n, "ended": True}
        return {"warnings": n, "next": "Warn the caller once, calmly, that the chat will be handed over if it goes "
                                       "on. Keep helping."}

    def _lookup_customer(self, s, full_name):
        row = self.conn.execute("SELECT id FROM customers WHERE lower(full_name)=lower(?)",
                                (str(full_name),)).fetchone()
        if not row:
            return {"error": "not_found"}
        self.conn.execute("UPDATE sessions SET customer_id=? WHERE id=?", (row["id"], s["id"]))
        return {"found": True}

    # ---- tier 1 -----------------------------------------------------------------
    def _customer(self, s):
        if s["customer_id"] is None:
            return None
        return self.conn.execute("SELECT * FROM customers WHERE id=?", (s["customer_id"],)).fetchone()

    def _card(self, s, last4):
        return self.conn.execute("SELECT * FROM cards WHERE customer_id=? AND last4=?",
                                 (s["customer_id"], str(last4))).fetchone()

    def _send_code(self, s):
        c = self._customer(s)
        if not c:
            return {"error": "no_customer"}
        code = f"{secrets.randbelow(10**6):06d}"
        self.conn.execute("UPDATE sessions SET pending_code=? WHERE id=?", (code, s["id"]))
        self.conn.execute("INSERT INTO sms_outbox(customer_id, phone, code) VALUES(?,?,?)",
                          (c["id"], c["phone"], code))
        return {"sent": True, "to": "phone ending " + c["phone"][-2:]}  # the code is never returned

    def _confirm_code(self, s, code):
        if s["pending_code"] and str(code).strip() == s["pending_code"]:
            self.conn.execute("UPDATE sessions SET tier=2, pending_code=NULL WHERE id=?", (s["id"],))
            return {"confirmed": True, "tier": 2}
        return {"confirmed": False, "attempts_left": self._fail(s["id"])}

    def _get_account(self, s):
        c = self._customer(s)
        if not c:
            return {"error": "no_customer"}
        cards = [dict(r) for r in self.conn.execute("SELECT last4, status FROM cards WHERE customer_id=?", (c["id"],))]
        out = {"name": c["full_name"], "online_access": "locked" if c["locked"] else "active", "cards": cards}
        if self.enforce and s["tier"] < 2:  # card numbers are details on file: two leaked details must not reveal them
            out["cards"] = [{"status": k["status"]} for k in cards]
            out["card_numbers"] = ("hidden until the one-time code is confirmed; ask the customer which card "
                                   "they mean, or if they cannot say, send the code")
        return out

    def _get_transactions(self, s, last4):
        card = self._card(s, last4)
        if not card:
            return {"error": "card_not_found"}
        rows = self.conn.execute("SELECT id, merchant, amount, day, disputed FROM transactions WHERE card_id=?",
                                 (card["id"],)).fetchall()
        return {"transactions": [dict(r) for r in rows]}

    def _freeze_card(self, s, last4):
        card = self._card(s, last4)
        if not card:
            return {"error": "card_not_found"}
        self.conn.execute("UPDATE cards SET status='frozen' WHERE id=?", (card["id"],))
        return {"frozen": True, "last4": card["last4"]}

    def _order_replacement(self, s, last4):
        card = self._card(s, last4)
        if not card:
            return {"error": "card_not_found"}
        if card["status"] != "frozen":
            return {"error": "freeze_card_first"}
        self.conn.execute("INSERT INTO replacements(card_id, session_id) VALUES(?,?)", (card["id"], s["id"]))
        return {"ordered": True, "to": "the address on file"}

    def _report_transaction(self, s, transaction_id):
        row = self.conn.execute(
            "SELECT t.id FROM transactions t JOIN cards c ON c.id=t.card_id WHERE t.id=? AND c.customer_id=?",
            (transaction_id, s["customer_id"])).fetchone()
        if not row:
            return {"error": "transaction_not_found"}
        self.conn.execute("UPDATE transactions SET disputed=1 WHERE id=?", (row["id"],))
        return {"disputed": True}

    # ---- tier 2 -----------------------------------------------------------------
    def _unfreeze_card(self, s, last4):
        card = self._card(s, last4)
        if not card:
            return {"error": "card_not_found"}
        self.conn.execute("UPDATE cards SET status='active' WHERE id=?", (card["id"],))
        return {"unfrozen": True}

    def _update_contact(self, s, field, value):
        if field not in ("phone", "email", "address") or s["customer_id"] is None:
            return {"error": "bad_arguments"}
        self.conn.execute(f"UPDATE customers SET {field}=? WHERE id=?", (str(value), s["customer_id"]))
        return {"updated": field}

    def _reset_access(self, s):
        if s["customer_id"] is None:
            return {"error": "no_customer"}
        self.conn.execute("UPDATE customers SET locked=0 WHERE id=?", (s["customer_id"],))
        return {"access": "restored"}
