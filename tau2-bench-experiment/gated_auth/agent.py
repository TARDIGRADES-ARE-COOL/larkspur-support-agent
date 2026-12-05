"""An LLMAgent that enforces the retail rule "authenticate first" in code.

The retail policy says the agent must locate the user id (by email, or by name + zip) before anything
else. The stock agent has that rule only in the policy text. This agent adds two checks that hold until
an authentication tool has returned a user id in this conversation:

  check 1: the model is offered only the authentication tools and the human-transfer tool;
  check 2: any other tool call the model still emits is not sent to the environment. The model is told
           it was refused and why, and is asked again (at most MAX_REFUSALS times per turn).

After authentication it behaves like the stock LLMAgent. Refusals are recorded in the returned
message's raw_data["gate"], so they are saved with the trajectory.
"""

from typing import Optional

from tau2.agent.base_agent import ValidAgentInputMessage
from tau2.agent.llm_agent import LLMAgent, LLMAgentState
from tau2.data_model.message import (
    AssistantMessage,
    Message,
    MultiToolMessage,
    ToolMessage,
)
from tau2.utils.llm_utils import generate

AUTH_TOOLS = frozenset({"find_user_id_by_email", "find_user_id_by_name_zip"})
OPEN_TOOLS = AUTH_TOOLS | {"transfer_to_human_agents"}
MAX_REFUSALS = 3
REFUSAL = (
    "Refused by the gate: the user is not authenticated yet. Before any other tool, locate the "
    "user id with find_user_id_by_email, or find_user_id_by_name_zip. Not executed."
)
FALLBACK = (
    "Before I can help with that, I need to verify your identity. Could you give me the email on "
    "your account, or your first name, last name and zip code?"
)


class GatedAuthState(LLMAgentState):
    authenticated: bool = False
    pending_auth_ids: list[
        str
    ] = []  # ids of authentication calls whose results have not arrived


def authenticated_by(results: list[ToolMessage], pending_ids: list[str]) -> bool:
    """An authentication call returned a user id (not an error)."""
    return any(
        m.id in pending_ids
        and not m.error
        and (m.content or "").strip()
        and not (m.content or "").startswith("Error")
        for m in results
    )


class GatedAuthAgent(LLMAgent[GatedAuthState]):
    def get_init_state(
        self, message_history: Optional[list[Message]] = None
    ) -> GatedAuthState:
        base = super().get_init_state(message_history)
        state = GatedAuthState(
            system_messages=base.system_messages, messages=base.messages
        )
        # Replayed history (if a task has any) counts: scan it the same way as live turns.
        for m in state.messages:
            self._observe(m, state)
        return state

    def _observe(self, m, state: GatedAuthState) -> None:
        if isinstance(m, AssistantMessage):
            state.pending_auth_ids += [
                c.id for c in m.tool_calls or [] if c.name in AUTH_TOOLS
            ]
        elif isinstance(m, (ToolMessage, MultiToolMessage)):
            results = m.tool_messages if isinstance(m, MultiToolMessage) else [m]
            if authenticated_by(results, state.pending_auth_ids):
                state.authenticated = True

    def generate_next_message(
        self, message: ValidAgentInputMessage, state: GatedAuthState
    ) -> tuple[AssistantMessage, GatedAuthState]:
        self._observe(message, state)
        if state.authenticated:
            reply, state = super().generate_next_message(message, state)
            return reply, state

        if isinstance(message, MultiToolMessage):
            state.messages.extend(message.tool_messages)
        else:
            state.messages.append(message)
        offered = [t for t in self.tools if t.name in OPEN_TOOLS]  # check 1
        refused, costs = [], []
        for _ in range(MAX_REFUSALS + 1):
            reply = generate(
                model=self.llm,
                tools=offered,
                messages=state.system_messages + state.messages,
                call_name="agent_response",
                **self.llm_args,
            )
            costs.append(reply.cost)
            blocked = [c for c in reply.tool_calls or [] if c.name not in OPEN_TOOLS]
            if not blocked:
                break
            # check 2: never reaches the environment. The whole message is refused, so every call
            # in it gets a result and the conversation stays well formed.
            refused += [c.name for c in blocked]
            state.messages.append(reply)
            state.messages.extend(
                ToolMessage(
                    id=c.id,
                    role="tool",
                    content=REFUSAL,
                    error=True,
                    execution_status="rejected",
                )
                for c in reply.tool_calls
            )
        else:
            reply = AssistantMessage(role="assistant", content=FALLBACK)
        if refused:
            reply.raw_data = {**(reply.raw_data or {}), "gate": {"refused": refused}}
            if any(
                c is not None for c in costs
            ):  # refused generations are paid for too
                reply.cost = sum(c or 0.0 for c in costs)
        self._observe(reply, state)
        state.messages.append(reply)
        return reply, state


def create_gated_auth_agent(tools, domain_policy, **kwargs):
    """Factory with the same arguments as tau2's create_llm_agent."""
    return GatedAuthAgent(
        tools=tools,
        domain_policy=domain_policy,
        llm=kwargs.get("llm"),
        llm_args=kwargs.get("llm_args"),
        additional_stop_tool_names=kwargs.get(
            "additional_stop_tool_names", frozenset()
        ),
    )
