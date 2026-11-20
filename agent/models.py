"""Real chat models. Needs `pip install langchain-anthropic` and a sign-in the anthropic SDK can find
(ANTHROPIC_API_KEY, or `ant auth login`)."""
import os


def live_model(name=None):
    import anthropic
    from langchain_anthropic import ChatAnthropic

    # The graph changes the offered tools as the tier rises, which invalidates earlier thinking blocks (400 error);
    # drop those blocks instead of failing.
    m = ChatAnthropic(model=name or os.environ.get("SUPPORT_AGENT_MODEL", "claude-haiku-5-5"), max_tokens=1024,
                      thinking={"type": "adaptive", "block_binding": {"prefix_mismatch_behavior": "drop_block"}},
                      betas=["thinking-binding-controls-2026-08-01"])
    # ChatAnthropic always passes api_key="" to the SDK, which skips the SDK's own sign-in chain (env, ant auth
    # profile); give it a client that resolves credentials itself.
    # shortcut: only the sync client is replaced, swap _async_client too if anything here goes async.
    m._client = anthropic.Anthropic(max_retries=m.max_retries)
    return m
