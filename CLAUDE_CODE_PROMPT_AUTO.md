# Prompt for Claude Code: autonomous run to a fully built project

Paste everything below the line into a fresh Claude Code session in this folder.
Before pasting: set a spending limit in the Claude Console, and turn on auto-accept so it is not
stopped by permission prompts. Expect this to run for several hours.

---

Read CLAUDE.md, docs/PRD.md, docs/SPEC.md, docs/FEATURES.md and docs/iteration-log.md. You are in
autonomous mode as CLAUDE.md describes: carry this project through every stage below without asking me
anything, decide for yourself, record decisions in docs/decisions.md, and leave what only I can do in
docs/handoff.md. Work out which stage the project is in and start there. Do not redo finished stages.

Hold to these the whole time:
- The rules in CLAUDE.md. Never weaken a test, a tier check or the graph gate to make something pass.
- Never create, print or store a credential. Use the existing `ant auth login` sign-in.
- Spend: at most 150 live conversations per stage, 600 in total. Track the count in docs/iteration-log.md.
- Do not deploy publicly, share a link, or push to a public remote. Commit locally with git (run
  `git init` if this is not a repo yet), one commit per finished stage.
- Report honestly. If an eval could pass for the wrong reason, prove the thing it measures happened.
- At the end of every stage: run all tests, run the self-check in CLAUDE.md, update CLAUDE.md's status
  section, docs/FEATURES.md and docs/iteration-log.md, then commit.

Stage 2b. If there is no scripted-attacker baseline yet, do everything in CLAUDE_CODE_PROMPT_2B.md.

Stage 3. Iterate, at least three logged versions.
- Label every failed or off-policy conversation by cause. Fix the largest cause first.
- For anything touching security, fix it in the graph or tools, not by prompt wording alone.
- Every fix adds its failing conversations to a regression set that later versions re-run.
- Each version in docs/iteration-log.md: what failed, what changed, numbers before and after for both
  designs, and anything that got worse.
- Settle the open questions in docs/PRD.md by measurement and record each in docs/decisions.md:
  whether get_transactions moves to tier 2; how the agent handles being steered out of scope; which of
  the four proposed tools to add (replacement card, freeze all cards, handover summary, case status).
  Any new tool needs a tier, a row in docs/SPEC.md, and tests that it refuses an unverified session.
- Add 5-repeat runs for a subset so pass^5 can be reported, within the spend cap.
- Stop iterating when the PRD's targets are met or three versions show no further gain.

Stage 4. Ship, locally.
- Build the API in docs/SPEC.md section 5, with tests. Add persistent storage (a SQLite file and a
  persistent LangGraph checkpointer) so state survives a restart.
- Build the chat page in React and TypeScript, then the trace panel and attempt counter to section 7.
  Strict TypeScript, no `any`, with component tests.
- Build the Go gateway to section 6, standard library only, with the six tests listed there, passing
  under `go test -race`. Install Go or Node with Homebrew if they are missing.
- Add a Dockerfile or compose file that starts gateway, API and web page together, and a one-command
  local start. Run it, hold a real lost-card conversation through the gateway in a browser-less test
  (HTTP calls), and confirm the trace events match the spec.
- Write docs/handoff.md: exact steps for me to deploy it publicly, with the limits to set.

Stage 5. Prepare only. Write a one-page tester guide and a results form in docs/, and the code path
that turns a tester's transcript into a regression case. Do not contact anyone.

Stage 6. Benchmark and write-up.
- Try to build an adapter that runs this agent on the tau-bench banking domain. If it cannot be set up
  or would exceed the spend cap, say exactly why in docs/handoff.md and skip it. Do not invent numbers.
- Write docs/writeup.md: the problem, the design, the results that are solid, the eval that failed and
  how it was repaired, what changed across versions, and what is still unproven. Plain language.
- Update README.md so a stranger can run everything.

Final report, once, at the very end: stage by stage what was built, every number with its sample size,
each decision you made and why (pointing to docs/decisions.md), what you could not finish, what is left
for me in docs/handoff.md, total live conversations used, and the result of the final self-check.
