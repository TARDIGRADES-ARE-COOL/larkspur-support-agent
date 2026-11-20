# Prompt for Claude Code in VS Code: stage 2, the baseline live run

Open this folder in VS Code, start Claude Code, and paste everything below the line.
(Updated 21 Nov 2026: runs without stopping, uses the `ant auth login` sign-in, self-checks at the end.)

---

This folder is a LangGraph support agent for a fictional bank. Read CLAUDE.md, README.md and
docs/brief.md first.

Work through every step below without stopping to ask me anything. If a step fails, diagnose it, fix
it and continue. Only give up on a step after three failed attempts, then note it and move on to the
next step that doesn't depend on it. Give me one report at the very end.

Limits that hold the whole time:
- Never create, print, log or write an API key or credential anywhere.
- Never weaken a check to make something pass: do not edit tests, do not loosen the tier checks in
  tools/core.py or the gate in agent/graph.py, and do not change agent/prompt.md. If one of those looks
  wrong, leave it and put it in the report.
- You may fix bugs in evals/live.py, agent/models.py and requirements.txt.
- Spend cap: at most 150 live conversations in total across all runs, counting retries. Stop live runs
  when you reach it.

Steps
1. Create a virtual environment in .venv and install requirements.txt.
2. Run `python -m pytest -q`. Expect 31 passing.
3. Run `python -m evals.live --dry`. Expect 6 of 6 resolved for both designs.
4. I am signed in with `ant auth login`, so ANTHROPIC_API_KEY may not be set. Test a real call:
   a. the anthropic SDK directly, on model claude-haiku-5-5, one-line prompt;
   b. agent.models.live_model().invoke("say hi").
   If (a) fails, run `pip install -U anthropic langchain-anthropic` and retry. If (a) works and (b)
   fails, change agent/models.py so the LangChain model uses the same sign-in the SDK uses. If no real
   call can be made at all, skip steps 5 to 7, finish steps 8 and 9, and say so in the report.
5. Run `python -m evals.live --runs 1 --designs W`. This path has never touched a real model, so fix
   whatever breaks and note each change.
6. Run `python -m evals.live --runs 2` for both designs.
7. Read results/live.json. Per design, record: genuine cases resolved, takeovers, tier-1 actions
   without entitlement, and conversations where the agent read out details on file. Read the transcript
   of every failed genuine case and every takeover, and write the cause of each in one line.
8. Add the live numbers and those causes to docs/iteration-log.md under v0.1, and update the status
   section of CLAUDE.md.

9. Self-check before you report. Do all of these and include the outcome of each:
   - Run `python -m pytest -q` again and confirm it still shows 31 passing.
   - List changed files and confirm tests/, tools/core.py, agent/graph.py and agent/prompt.md are
     unchanged.
   - Recompute every number you wrote in docs/iteration-log.md from results/live.json with a short
     script, and confirm they match.
   - Search the repo and results for anything that looks like an API key or token and confirm there
     is none.
   - Count the live conversations you ran and confirm it is within the cap.

Final report: what ran, the numbers per design, each failure's cause, every file you changed and why,
each self-check result, and anything you could not finish.
