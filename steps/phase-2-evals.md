# Phase 2, step by step: evals


- [ ] **Step 1.** **Write ten cases by hand (You):** persona, goal, what the customer knows, expected final database state -> `evals/cases/`.
- [ ] **Step 2.** **Build the customer simulator (Claude; you write the persona prompt):** a `create_agent` agent that plays the customer and stops when the goal is met or it gives up.
- [ ] **Step 3.** **Build the runner (Claude):** reset the database, run simulator against agent with a turn limit, save transcript and tool calls.
- [ ] **Step 4.** **Write the grader (You for two cases, then Claude generalises):** compare final database state with expected. No LLM judging.
- [ ] **Step 5.** **Add node and path tests (Claude builds; you write three path tests):** fake chat model with scripted replies.
- [ ] **Step 6.** **Compute the metrics (You define, Claude builds):** five runs per case; resolution rate, pass^k, wrongful refusals, latency, cost.
- [ ] **Step 7.** **Grow to 40 cases:** generate variations from your ten; read every one.
- [ ] **Step 8.** **Record the baseline (You):** v0.1 numbers in `docs/iteration-log.md`.

Done when: one command prints the metrics table, and the cheap tests finish in under a minute.
