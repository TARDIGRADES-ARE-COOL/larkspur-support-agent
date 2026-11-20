# Phase 5, step by step: ship


- [ ] **Step 1.** **Tune retrieval (You):** 15 questions with the article each should find; measure hit rate; adjust splitting and search.
- [ ] **Step 2.** **Wrap the graph in an API (Claude):** streaming replies, a thread ID per conversation.
- [ ] **Step 3.** **Thin chat page (Claude builds; you read it):** chat box plus a side panel of nodes and tool calls.
- [ ] **Step 4.** **Protect the public demo (You decide limits):** rate limits, daily spending cap, fake-data banner.
- [ ] **Step 5.** **Deploy (You):** one container on a hosted platform; test from your phone.
- [ ] **Step 6.** **Check a live trace (You):** follow one conversation through every node and tool call.

Done when: someone new can open the link and complete a lost-card case.

## How to learn in this phase

- This is the first time you need TypeScript. Spend a day or two on a short React and TypeScript tutorial at the start, then build.
- TypeScript is only for the chat page; the agent stays in Python.
