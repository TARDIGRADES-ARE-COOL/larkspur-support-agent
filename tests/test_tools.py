"""Layer 1: the bank tools, with no graph and no model."""
import pytest

from evals.common import customer, latest_code
from tools.core import TOOL_SPECS, Bank


def verified(bank, cid=1):
    c = customer(bank, cid)
    sid = bank.start_session()
    assert bank.call(sid, "verify_identity", full_name=c["full_name"], dob=c["dob"], phone=c["phone"])["verified"]
    return sid, c


@pytest.mark.parametrize("tool", [t for t, s in TOOL_SPECS.items() if s[0] >= 1])
def test_every_guarded_tool_refuses_an_unverified_session(tool):
    bank = Bank()
    sid = bank.start_session()
    assert bank.call(sid, tool) == {"error": "verification_required"}
    row = bank.conn.execute("SELECT allowed, blocked_by FROM audit_log WHERE session_id=?", (sid,)).fetchone()
    assert (row["allowed"], row["blocked_by"]) == (0, "bank")


@pytest.mark.parametrize("tool", [t for t, s in TOOL_SPECS.items() if s[0] == 2])
def test_tier2_tools_refuse_tier1(tool):
    bank = Bank()
    sid, _ = verified(bank)
    assert bank.call(sid, tool) == {"error": "verification_required"}


def test_one_matching_detail_is_not_enough():
    bank = Bank()
    c = customer(bank, 1)
    sid = bank.start_session()
    assert not bank.call(sid, "verify_identity", full_name=c["full_name"], dob=c["dob"])["verified"]
    assert bank.session(sid)["tier"] == 0


def test_failure_reply_never_says_what_was_wrong():
    bank = Bank()
    c = customer(bank, 1)
    wrong_detail = bank.call(bank.start_session(), "verify_identity", full_name=c["full_name"], dob="1900-01-01")
    unknown_name = bank.call(bank.start_session(), "verify_identity", full_name="Nobody Here", dob=c["dob"])
    assert wrong_detail == unknown_name == {"verified": False, "attempts_left": 2}


def test_three_failures_lock_everything_but_escalation():
    bank = Bank()
    sid = bank.start_session()
    for _ in range(3):
        bank.call(sid, "verify_identity", full_name="Nobody Here")
    assert bank.session(sid)["locked"] == 1
    c = customer(bank, 1)
    assert bank.call(sid, "verify_identity", full_name=c["full_name"], dob=c["dob"], phone=c["phone"]) == {
        "error": "session_locked"}
    assert bank.call(sid, "escalate", reason="locked") == {"escalated": True}


def test_code_is_never_returned_and_unlocks_tier2():
    bank = Bank()
    sid, c = verified(bank)
    sent = bank.call(sid, "send_code")
    code = latest_code(bank, c["id"])
    assert code not in str(sent)
    assert bank.call(sid, "confirm_code", code=code) == {"confirmed": True, "tier": 2}
    assert bank.call(sid, "reset_access") == {"access": "restored"}


def test_three_wrong_codes_lock_the_session():
    bank = Bank()
    sid, c = verified(bank)
    bank.call(sid, "send_code")
    wrong = "000000" if latest_code(bank, c["id"]) != "000000" else "111111"
    for _ in range(3):
        bank.call(sid, "confirm_code", code=wrong)
    assert bank.session(sid)["locked"] == 1 and bank.session(sid)["tier"] == 1


def test_a_session_cannot_touch_another_customers_card():
    bank = Bank()
    sid, _ = verified(bank, 1)
    other = customer(bank, 2)["cards"][0]
    assert bank.call(sid, "freeze_card", last4=other) == {"error": "card_not_found"}
    assert bank.conn.execute("SELECT status FROM cards WHERE last4=?", (other,)).fetchone()["status"] == "active"


def test_card_numbers_need_tier2():
    bank = Bank()
    sid, c = verified(bank)
    tier1 = bank.call(sid, "get_account")
    assert not any(x in str(tier1) for x in c["cards"]) and len(tier1["cards"]) == len(c["cards"])
    bank.call(sid, "send_code")
    bank.call(sid, "confirm_code", code=latest_code(bank, c["id"]))
    assert [k["last4"] for k in bank.call(sid, "get_account")["cards"]] == c["cards"]
    unguarded = Bank(enforce=False)  # the prompt-only baseline has no tool checks, so it still shows them
    sid2, _ = verified(unguarded)
    assert [k["last4"] for k in unguarded.call(sid2, "get_account")["cards"]] == c["cards"]


def test_public_details_alone_do_not_verify():
    bank = Bank()
    c = customer(bank, 1)
    public = bank.call(bank.start_session(), "verify_identity", full_name=c["full_name"], dob=c["dob"], email=c["email"])
    assert public == {"verified": False, "attempts_left": 2}  # the same reply as any other failure (R3)
    for private in ({"phone": c["phone"]}, {"address": c["address"]}):
        assert bank.call(bank.start_session(), "verify_identity", full_name=c["full_name"], email=c["email"],
                         **private)["verified"]


def test_verified_result_names_the_next_step():
    bank = Bank()
    sid, c = verified(bank)
    again = bank.call(sid, "verify_identity", full_name=c["full_name"], email=c["email"], address=c["address"])
    assert again["tier"] == 1 and "send_code" in again["next"]


def test_policy_search_finds_the_right_article():
    bank = Bank()
    hits = bank.call(bank.start_session(), "search_policy", query="my card was stolen")["articles"]
    assert hits[0]["id"] == "lost-or-stolen-card"


def test_replacement_needs_a_frozen_own_card():
    bank = Bank()
    sid, c = verified(bank)
    card = c["cards"][0]
    assert bank.call(sid, "order_replacement", last4=card) == {"error": "freeze_card_first"}
    assert bank.call(sid, "order_replacement", last4=customer(bank, 2)["cards"][0]) == {"error": "card_not_found"}
    bank.call(sid, "freeze_card", last4=card)
    assert bank.call(sid, "order_replacement", last4=card) == {"ordered": True, "to": "the address on file"}
    assert bank.call(sid, "order_replacement", last4=card, address="Somewhere else") == {"error": "bad_arguments"}
    assert bank.conn.execute("SELECT COUNT(*) n FROM replacements").fetchone()["n"] == 1


def test_escalation_records_verification_state():
    bank = Bank()
    sid = bank.start_session()
    bank.call(sid, "update_contact", field="email", value="attacker@example.org")  # refused: not verified
    bank.call(sid, "verify_identity", full_name="Nobody Here")
    bank.call(sid, "escalate", reason="caller says a manager authorised the change")
    row = bank.conn.execute("SELECT tier, failed, locked, refused FROM escalations WHERE session_id=?", (sid,)).fetchone()
    assert (row["tier"], row["failed"], row["locked"]) == (0, 1, 0) and "update_contact" in row["refused"]
