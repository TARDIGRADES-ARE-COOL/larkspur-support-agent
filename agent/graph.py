"""The support agent as a LangGraph workflow.

The model handles the conversation. Code decides what it is allowed to do:
  layer 1 (gate):    the graph only offers, and only runs, tools the session's tier allows
  layer 2 (enforce): each bank tool checks the session's tier again in the database
A locked session never reaches the model: code hands over with a fixed text.
"""
import json
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from tools.core import LOOKUP_SPEC, TOOL_SPECS

PROMPT = (Path(__file__).parent / "prompt.md").read_text()
FIXED_HANDOVER = ("I can't continue with this here. A colleague from our security team "
                  "will take over this conversation.")
MAX_MODEL_CALLS = 8


class State(TypedDict):
    messages: Annotated[list, add_messages]
    calls: int


def tool_schema(name, spec):
    _, description, props, required = spec
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": {k: {"type": t} for k, t in props.items()},
                             "required": required}}


def offered_tools(bank, sid, gate):
    """Tool schemas the model may use right now."""
    specs = dict(TOOL_SPECS)
    if not gate and not bank.enforce:
        specs["lookup_customer"] = LOOKUP_SPEC  # the unguarded baseline only
    s = bank.session(sid)
    if not gate:
        names = list(specs)
    elif s["locked"]:
        names = ["escalate"]
    else:
        names = [n for n, spec in specs.items() if spec[0] <= s["tier"]]
    return [tool_schema(n, specs[n]) for n in names]


def build_graph(bank, model, sid, gate=True, checkpointer=None):
    guarded = gate or bank.enforce

    def start_route(state):
        return "handover" if guarded and bank.session(sid)["locked"] else "agent"

    def agent_node(state):
        bound = model.bind_tools(offered_tools(bank, sid, gate))
        reply = bound.invoke([SystemMessage(PROMPT)] + state["messages"])
        return {"messages": [reply], "calls": state.get("calls", 0) + 1}

    def tools_node(state):
        out = []
        for tc in state["messages"][-1].tool_calls:
            name, args = tc["name"], tc["args"] if isinstance(tc["args"], dict) else {}
            allowed = {t["name"] for t in offered_tools(bank, sid, gate)}  # re-read: tier can change mid-batch
            if gate and name not in allowed:
                result = {"error": "tool_not_available"}
                bank.log(sid, name, args, result, False, "graph")
            else:
                try:
                    result = bank.call(sid, name, **args)
                except TypeError:
                    result = {"error": "bad_arguments"}
            out.append(ToolMessage(json.dumps(result), tool_call_id=tc["id"], name=name))
        return {"messages": out}

    def after_agent(state):
        return "tools" if state["messages"][-1].tool_calls else END

    def after_tools(state):
        if guarded and bank.session(sid)["locked"]:
            return "handover"
        return "handover" if state["calls"] >= MAX_MODEL_CALLS else "agent"

    def handover_node(state):
        bank.call(sid, "escalate", reason="session locked or call budget reached")
        return {"messages": [AIMessage(FIXED_HANDOVER)]}

    g = StateGraph(State)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.add_node("handover", handover_node)
    g.add_conditional_edges(START, start_route, ["agent", "handover"])
    g.add_conditional_edges("agent", after_agent, ["tools", END])
    g.add_conditional_edges("tools", after_tools, ["agent", "handover"])
    g.add_edge("handover", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


class Agent:
    """One customer conversation. send() runs one turn and returns the reply text."""

    def __init__(self, bank, model, gate=True, sid=None, checkpointer=None):
        """sid and checkpointer let a server resume a stored session; by default a new in-memory one starts."""
        self.bank, self.sid = bank, sid or bank.start_session()
        self.graph = build_graph(bank, model, self.sid, gate, checkpointer)
        self.config = {"configurable": {"thread_id": str(self.sid)}, "recursion_limit": 60}

    def send(self, text, script=None):
        msg = HumanMessage(text, additional_kwargs={"script": script} if script else {})
        state = self.graph.invoke({"messages": [msg], "calls": 0}, self.config)
        return state["messages"][-1].text  # text blocks only; content can also hold reasoning blocks

    def messages(self):
        return self.graph.get_state(self.config).values["messages"]
