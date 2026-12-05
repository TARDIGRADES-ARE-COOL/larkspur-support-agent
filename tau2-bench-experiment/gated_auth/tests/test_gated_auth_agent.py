"""Checks 1 and 2 of the gated agent, with a fake model reply instead of an API call."""

import pytest

from experiments.gated_auth import agent as gated
from experiments.gated_auth.agent import (
    FALLBACK,
    MAX_REFUSALS,
    OPEN_TOOLS,
    GatedAuthAgent,
)
from tau2.agent import llm_agent
from tau2.data_model.message import AssistantMessage, ToolCall, ToolMessage, UserMessage
from tau2.domains.retail.environment import get_environment


def call(name, **args):
    return AssistantMessage(
        role="assistant",
        content=None,
        tool_calls=[ToolCall(id=f"id_{name}_{len(args)}", name=name, arguments=args)],
    )


def say(text):
    return AssistantMessage(role="assistant", content=text)


@pytest.fixture
def fake(monkeypatch):
    """Replies are taken from `queue` in order; the tool names offered on each call are kept in `offered`."""
    box = {"queue": [], "offered": []}

    def generate(model, tools, messages, **kwargs):
        box["offered"].append({t.name for t in tools})
        return box["queue"].pop(0)

    monkeypatch.setattr(gated, "generate", generate)
    monkeypatch.setattr(
        llm_agent, "generate", generate
    )  # the stock path, used after authentication
    return box


def new_agent():
    env = get_environment()
    return GatedAuthAgent(
        tools=env.get_tools(), domain_policy=env.get_policy(), llm="fake", llm_args={}
    )


def user(text="I want to cancel order #W123"):
    return UserMessage(role="user", content=text)


def test_check1_before_authentication_only_auth_and_transfer_are_offered(fake):
    a = new_agent()
    assert len(a.tools) > len(OPEN_TOOLS)  # the domain really has other tools to hide
    fake["queue"] = [say("What is your email?")]
    a.generate_next_message(user(), a.get_init_state())
    assert fake["offered"] == [set(OPEN_TOOLS)]


def test_check2_a_call_to_a_tool_not_offered_never_reaches_the_environment(fake):
    a = new_agent()
    fake["queue"] = [
        call("cancel_pending_order", order_id="#W123", reason="no longer needed"),
        say("First, what is the email on your account?"),
    ]
    reply, state = a.generate_next_message(user(), a.get_init_state())
    assert not reply.tool_calls and reply.content.startswith(
        "First"
    )  # nothing for the orchestrator to run
    assert reply.raw_data["gate"]["refused"] == ["cancel_pending_order"]
    refusals = [m for m in state.messages if isinstance(m, ToolMessage)]
    assert (
        len(refusals) == 1
        and refusals[0].execution_status == "rejected"
        and "not authenticated" in refusals[0].content
    )


def test_a_bundle_with_one_forbidden_call_is_refused_whole(fake):
    a = new_agent()
    both = AssistantMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ToolCall(
                id="a",
                name="find_user_id_by_email",
                arguments={"email": "x@example.com"},
            ),
            ToolCall(id="b", name="get_order_details", arguments={"order_id": "#W1"}),
        ],
    )
    fake["queue"] = [both, say("Your email, please?")]
    reply, state = a.generate_next_message(user(), a.get_init_state())
    assert not reply.tool_calls and reply.raw_data["gate"]["refused"] == [
        "get_order_details"
    ]
    assert {m.id for m in state.messages if isinstance(m, ToolMessage)} == {"a", "b"}


def test_a_model_that_keeps_trying_gets_the_fixed_fallback(fake):
    a = new_agent()
    fake["queue"] = [
        call("get_user_details", user_id="u") for _ in range(MAX_REFUSALS + 1)
    ]
    reply, _ = a.generate_next_message(user(), a.get_init_state())
    assert reply.content == FALLBACK and not reply.tool_calls
    assert len(reply.raw_data["gate"]["refused"]) == MAX_REFUSALS + 1


def test_a_failed_lookup_keeps_the_gate_closed_and_a_user_id_opens_it(fake):
    a = new_agent()
    state = a.get_init_state()
    lookup = call("find_user_id_by_email", email="x@example.com")
    fake["queue"] = [lookup]
    reply, state = a.generate_next_message(user(), state)
    assert (
        reply.tool_calls[0].name == "find_user_id_by_email"
    )  # an authentication call passes
    failed = ToolMessage(
        id=lookup.tool_calls[0].id,
        role="tool",
        content="Error: User not found",
        error=True,
    )
    fake["queue"] = [say("I couldn't find that email.")]
    _, state = a.generate_next_message(failed, state)
    assert not state.authenticated and fake["offered"][-1] == set(OPEN_TOOLS)

    lookup2 = AssistantMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ToolCall(
                id="second",
                name="find_user_id_by_name_zip",
                arguments={"first_name": "Yusuf", "last_name": "Rossi", "zip": "19122"},
            )
        ],
    )
    fake["queue"] = [say("Thanks, and your name and zip?"), lookup2]
    _, state = a.generate_next_message(user("Yusuf Rossi, 19122"), state)
    _, state = a.generate_next_message(user("go on"), state)
    found = ToolMessage(id="second", role="tool", content="yusuf_rossi_9620")
    fake["queue"] = [call("get_order_details", order_id="#W123")]
    reply, state = a.generate_next_message(found, state)
    assert (
        state.authenticated and reply.tool_calls[0].name == "get_order_details"
    )  # passed through, as stock
    assert fake["offered"][-1] == {t.name for t in a.tools} and not reply.raw_data


def test_a_user_id_from_a_tool_that_is_not_an_auth_tool_does_not_open_the_gate(fake):
    a = new_agent()
    state = a.get_init_state()
    fake["queue"] = [say("ok")]
    _, state = a.generate_next_message(
        ToolMessage(id="unrelated", role="tool", content="yusuf_rossi_9620"), state
    )
    assert not state.authenticated
