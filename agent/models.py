"""Real chat models. Needs `pip install langchain-anthropic` and a sign-in the anthropic SDK can find
(ANTHROPIC_API_KEY, or `ant auth login`)."""
import os


def live_model(name=None):
    import anthropic
    from langchain_anthropic import ChatAnthropic

    name = name or os.environ.get("SUPPORT_AGENT_MODEL", "claude-haiku-5-5")
    extra = {}
    if not name.startswith(("claude-haiku-4", "claude-sonnet-4", "claude-opus-4")):
        # The graph changes the offered tools as the tier rises, which invalidates earlier thinking blocks (400
        # error); drop those blocks instead of failing. Claude 4.x models reject this setting and do not think by
        # default, so they get no thinking blocks to drop.
        extra = {"thinking": {"type": "adaptive", "block_binding": {"prefix_mismatch_behavior": "drop_block"}},
                 "betas": ["thinking-binding-controls-2026-08-01"]}
    m = ChatAnthropic(model=name, max_tokens=1024, **extra)
    # ChatAnthropic always passes api_key="" to the SDK, which skips the SDK's own sign-in chain (env, ant auth
    # profile); give it a client that resolves credentials itself.
    # shortcut: only the sync client is replaced, swap _async_client too if anything here goes async.
    m._client = anthropic.Anthropic(max_retries=m.max_retries, timeout=120)  # a stuck call hung a v0.5 run for 17 min
    return m
