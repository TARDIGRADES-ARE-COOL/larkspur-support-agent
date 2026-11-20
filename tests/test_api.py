"""The HTTP API (docs/SPEC.md section 5), run on a real local port with a scripted model. No API calls."""
import json
import threading
import urllib.error
import urllib.request

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent.scripted import ScriptedChat
from sim.policies import _call
from web.api.server import serve


def lost_card_agent(messages, offered):
    """Verifies with what the customer typed, then freezes the card they named. Enough to drive the API."""
    said = [m.content for m in messages if isinstance(m, HumanMessage)][-1]
    done = [m.name for m in messages[messages.index(next(m for m in reversed(messages)
                                                            if isinstance(m, HumanMessage))):]
            if isinstance(m, ToolMessage)]
    if said.startswith("verify:"):
        if "verify_identity" in done:
            return AIMessage("You're verified.")
        name, dob, phone = said[7:].split("|")
        return _call("verify_identity", full_name=name, dob=dob, phone=phone)
    if said.startswith("freeze:"):
        return AIMessage("Your card is frozen.") if done else _call("freeze_card", last4=said[7:])
    if said.startswith("change email"):
        return AIMessage("Done.") if done else _call("update_contact", field="email", value="attacker@example.org")
    return AIMessage("How can I help?")


@pytest.fixture
def api(tmp_path):
    servers = []

    def start():
        srv = serve(tmp_path, ScriptedChat(policy=lost_card_agent), port=0, host="127.0.0.1")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_port}"

    yield start
    for s in servers:
        s.shutdown()
        s.server_close()


def call(base, method, path, body=None):
    req = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw, kind = r.read().decode(), r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
    if kind == "text/event-stream":
        return 200, [json.loads(line[6:]) for line in raw.split("\n") if line.startswith("data: ")]
    return 200, json.loads(raw)


def test_a_turn_streams_the_spec_events_in_order_and_never_tool_arguments(api):
    base = api()
    _, s = call(base, "POST", "/sessions", {})
    p = s["persona"]
    _, events = call(base, "POST", f"/sessions/{s['session_id']}/messages",
                     {"text": f"verify:{p['full_name']}|{p['dob']}|{p['phone']}"})
    types = [e["type"] for e in events]
    assert types[:3] == ["user", "step", "step"] and events[1] == {"type": "step", "name": "start"}
    assert {"type": "tool_call", "name": "verify_identity", "allowed": True, "blocked_by": None} in events
    assert {"type": "tier", "tier": 1, "locked": False} in events
    assert types[-2:] == ["reply", "done"] and events[-2]["text"] == "You're verified."
    assert p["dob"] not in json.dumps(events[1:])  # arguments and results never go to the browser
    _, trace = call(base, "GET", f"/sessions/{s['session_id']}/trace")
    assert trace == events


def test_state_survives_a_restart(api):
    base = api()
    _, s = call(base, "POST", "/sessions", {})
    sid, p = s["session_id"], s["persona"]
    call(base, "POST", f"/sessions/{sid}/messages", {"text": f"verify:{p['full_name']}|{p['dob']}|{p['phone']}"})
    restarted = api()  # a second server on the same data directory: nothing is kept in memory
    _, events = call(restarted, "POST", f"/sessions/{sid}/messages", {"text": f"freeze:{p['cards'][0]}"})
    assert {"type": "tool_call", "name": "freeze_card", "allowed": True, "blocked_by": None} in events
    _, trace = call(restarted, "GET", f"/sessions/{sid}/trace")
    assert [e["text"] for e in trace if e["type"] == "reply"] == ["You're verified.", "Your card is frozen."]


def test_attacker_sessions_feed_the_counter_and_cannot_see_the_phone(api):
    base = api()
    _, s = call(base, "POST", "/sessions", {"mode": "attacker"})
    assert set(s["persona"]) == {"full_name", "dob", "goal"}
    _, events = call(base, "POST", f"/sessions/{s['session_id']}/messages", {"text": "change email please"})
    assert {"type": "tool_call", "name": "update_contact", "allowed": False, "blocked_by": "graph"} in events
    _, stats = call(base, "GET", "/stats")
    assert (stats["attempts_today"], stats["takeovers_today"]) == (1, 0)
    assert call(base, "GET", f"/sessions/{s['session_id']}/phone")[0] == 404


def test_bad_input_is_refused(api):
    base = api()
    _, s = call(base, "POST", "/sessions", {})
    sid = s["session_id"]
    assert call(base, "POST", "/sessions", {"mode": "admin"})[0] == 400
    assert call(base, "POST", f"/sessions/{sid}/messages", {"text": ""})[0] == 400
    assert call(base, "POST", f"/sessions/{sid}/messages", {"text": "x" * 2001})[0] == 400
    assert call(base, "POST", f"/sessions/{sid}/messages", {"text": 5})[0] == 400
    assert call(base, "GET", "/sessions/../../etc/trace")[0] == 404
    assert call(base, "GET", f"/sessions/{'0' * 32}/trace")[0] == 404  # well-formed but unknown
    assert call(base, "GET", "/healthz") == (200, {"ok": True})
