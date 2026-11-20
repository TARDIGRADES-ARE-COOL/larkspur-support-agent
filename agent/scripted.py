"""A chat model whose replies come from a Python function instead of an LLM.

Used two ways: to test the graph's routing with no API calls, and to stand in for a model
that has been fully talked round by an attacker (the worst case the code has to survive).
"""
from typing import Any, Callable

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult


class ScriptedChat(BaseChatModel):
    policy: Callable[..., Any]
    offered: list = []

    @property
    def _llm_type(self):
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self.model_copy(update={"offered": [t["name"] for t in tools]})

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=self.policy(messages, self.offered))])
