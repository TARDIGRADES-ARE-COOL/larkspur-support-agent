# Phase 0, step by step: foundations


- [ ] **Step 1.** **Set up (You):** Python 3.11+, a new repository, a virtual environment, an API key with a spending cap.
- [ ] **Step 2.** **Write a bare loop (You):** `loop.py`, no framework: send messages with one tool defined; if the model asks for the tool, run it and send the result back; repeat until it answers.
- [ ] **Step 3.** **Stretch the loop (You):** add a second tool and a three-turn conversation. Print the message list each turn.
- [ ] **Step 4.** **Rebuild it in LangGraph (You, Claude explains):** a model node, a tool node, a conditional edge. Compare with your own loop line by line.
- [ ] **Step 5.** **Add memory (You):** attach a checkpointer, hold a two-turn conversation under one thread ID, inspect the saved state.
- [ ] **Step 6.** **Run tau-bench (Claude helps):** baseline agent on five tasks in one domain; note time and cost.
- [ ] **Step 7.** **Read transcripts (You):** 20 conversations; half a page in `docs/notes-phase0.md` on where the agent failed and why.

Done when: your loop and your LangGraph version give the same answer, and you can explain what the graph does that your loop doesn't.

## How to learn in this phase

- Build first; don't take a course. This phase is the LangGraph learning.
- Read only the official LangGraph quickstart (about an hour) before step 4.
- If you're stuck on one idea for more than an hour, stop, read that one docs page or ask Claude to explain it, then go back to building.
- LangGraph stays in Python for the whole project.
