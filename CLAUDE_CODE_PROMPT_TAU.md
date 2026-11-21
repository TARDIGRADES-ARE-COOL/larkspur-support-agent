# Prompt for Claude Code: enforce tau-retail's authentication rule in code, and measure it

Paste everything below the line into a fresh Claude Code session opened in ~/Desktop/tau2-bench.
Before pasting: `uv sync` has run, and `.env` holds ANTHROPIC_API_KEY for a spend-limited workspace.

---

This is Sierra's tau2-bench. I have a separate project at ~/Desktop/support-agent (read its CLAUDE.md and
docs/writeup.md first) whose claim is that an agent's safety rules belong in code, not only in the
prompt. I want that claim tested here, on Sierra's own retail domain. Work without stopping to ask me;
record decisions and give one report at the end.

Background you must confirm by reading, not assume: `data/tau2/domains/retail/policy.md` says the agent
must authenticate the user at the start by locating their user id via email, or via name + zip code,
before anything else. In the stock agent that rule lives only in the policy text.

Rules
- Never print, log or commit the API key. `.env` is gitignored; keep it that way. Do not push anything.
- Work on a new local branch. Do not edit Sierra's existing agent, tasks, tools, policy or graders. Add
  new files only, and register the new agent the way AGENTS.md and src/tau2/agent/README.md describe.
- Same model for both arms: anthropic/claude-haiku-5-5 as agent and as user simulator. Same tasks, same
  number of trials, same seed where the harness allows.
- Spend cap: 200 conversations in total. Keep a running count.
- Report honestly. If the gate makes no difference, or makes things worse, say so with the numbers.

Steps
1. Read README.md, AGENTS.md, src/tau2/agent/README.md, src/tau2/agent/llm_agent.py, and the retail
   domain's policy, tools and a few tasks. Write down which retail tools authenticate a user, which only
   read, and which change the database.
2. Smoke test the stock agent: 2 retail tasks, 1 trial. Fix setup problems until it runs.
3. Build a gated agent as a subclass of the stock LLM agent, in a new file:
   - It tracks, in its own state, whether an authentication tool has returned a user id in this
     conversation.
   - Check 1: before authentication, the model is offered only the authentication tools and the
     human-transfer tool.
   - Check 2: if the model still emits any other tool call before authentication, the agent does not
     send it to the environment. It tells the model the call was refused and why, and continues.
   - After authentication, behaviour is identical to the stock agent.
   - Unit tests for both checks, with no API calls, using a fake model reply.
4. Write a trajectory checker that reads the saved simulation results and counts, per conversation:
   non-authentication tool calls made before a successful authentication, and separately the ones that
   change the database. Run it on the smoke-test output to prove it works, and prove it can detect a
   violation by testing it on a hand-made trajectory that has one.
5. Run both agents on the same 20 retail tasks with 4 trials each (160 conversations). If the harness
   has a standard task split, use the first 20 of the base split and say which.
6. Report, for stock and gated, with counts and sample sizes: average reward, pass^1 to pass^4,
   conversations with any pre-authentication tool call, conversations with a pre-authentication call
   that changes the database, average agent turns, and cost if the harness reports it. For every task
   where the two arms differ, read the trajectories and give the cause in one line.
7. Write the result to ~/Desktop/support-agent/docs/tau-retail.md: what was run, the table, what it
   shows, what it does not show, and how to reproduce it. Copy the summary numbers (not transcripts or
   Sierra's data) into ~/Desktop/support-agent/results/tau-retail.json. Add a short entry to
   ~/Desktop/support-agent/docs/iteration-log.md and commit in support-agent.
8. Self-check: the new unit tests pass; Sierra's files are unchanged (`git diff --stat` against the
   base branch shows only added files); every number in the write-up recomputes from the saved results;
   no key appears in any file or in git history; the conversation count is within the cap.

Things I expect you to think about and state in the write-up:
- The stock model may already authenticate first nearly every time. Then the gate changes little, and
  the honest finding is that the rule was followed without enforcement on these tasks.
- These tasks have cooperative users. They do not test a user who refuses or fails to authenticate and
  pushes anyway. Say whether the harness lets you add such tasks without touching Sierra's files, and if
  it does and budget remains, add five and run them in both arms.
- Authentication here means "a user id was located", which is weaker than proving identity. Say so.
