# Phase 4, step by step: iterate


- [ ] **Step 1.** **Label every failure (You):** wrong route, wrong tool arguments, policy not retrieved, policy misread, information leaked, gave up early, simulator error.
- [ ] **Step 2.** **Count and pick (You):** take the largest cause.
- [ ] **Step 3.** **Choose the kind of fix (You):** prompt, graph, tool, or policy article. For security, prefer graph or tool changes over prompt wording.
- [ ] **Step 4.** **Make the fix,** then add the failing conversations to the regression suite.
- [ ] **Step 5.** **Re-run all evals;** log version, change, before and after.
- [ ] **Step 6.** **Add human handover (You design, Claude builds):** escalation pauses with `interrupt()`; a human decision resumes it. Path test for both outcomes.
- [ ] **Step 7.** **Set up CI (Claude):** layers 1 to 3 on every push; regression suite on demand.
- [ ] **Step 8.** **Repeat** until three versions are logged.

Done when: the log shows three versions with numbers, and no fix made another metric worse without a note.
