# Handoff: what only Jo can do

Claude Code prepared everything below but did not perform any of it. Each item has exact steps.

## 1. Deploy the demo publicly (stage 4)

What runs: two containers. `api` (Python, `Dockerfile.api`) is internal only, with a volume at `/data`.
`gateway` (Go, `Dockerfile.gateway`) is public on port 8080, serves the chat page, and is the only way in.
Both images were built and run locally with `docker compose` on 21 Nov 2026 (under Colima).

### Before anything goes public

1. In the Claude Console, create a separate workspace for the demo with its own API key, and set a
   monthly spend limit on it. The rate limits below cap usage, but they are not a budget.
2. Decide the daily cap. `DAILY_SESSION_CAP` defaults to 200 new sessions per UTC day. Start lower
   (for example 50) until you have seen the cost of a day's traffic in the Console.
3. Fixed in code: 20 messages per 10 minutes per IP, 4 KB per message, at most 8 model calls and
   1,024 output tokens per turn. Changing them needs a code change.

### Option A: one small VM with Docker (simplest)

    git clone <your private repo> support-agent && cd support-agent
    export ANTHROPIC_API_KEY=...          # the demo workspace's key; type it in, never commit it
    export GATEWAY_SECRET=$(openssl rand -hex 32)   # keeps session tokens valid across restarts
    export DAILY_SESSION_CAP=50
    docker compose up -d --build

Put HTTPS in front (Caddy or the provider's load balancer), forwarding to port 8080. If the proxy sets
a client-IP header, add `CLIENT_IP_HEADER=<that header>` to the gateway's environment in `compose.yaml`.
Without it, every visitor shares the proxy's IP and therefore one rate limit.

### Option B: Fly.io (two apps, the API private)

    fly apps create larkspur-api && fly apps create larkspur-demo
    fly volumes create agent_data --app larkspur-api --size 1
    fly secrets set --app larkspur-api ANTHROPIC_API_KEY=...
    fly deploy --app larkspur-api --dockerfile Dockerfile.api      # with [mounts] /data -> agent_data, no public services
    fly secrets set --app larkspur-demo GATEWAY_SECRET=$(openssl rand -hex 32)
    fly deploy --app larkspur-demo --dockerfile Dockerfile.gateway \
      --env UPSTREAM=http://larkspur-api.internal:8000 --env CLIENT_IP_HEADER=Fly-Client-IP --env DAILY_SESSION_CAP=50

Check before sharing:
- `curl https://<host>/healthz` returns `{"ok": true}`.
- `/` and `/break` load.
- A lost-card case finishes in the browser.
- The API is not reachable from the internet (`larkspur-api` has no public IP).

### Housekeeping

- Each session is one small SQLite file in `/data/sessions`. Delete files older than 30 days with a
  daily cron job (`find /data/sessions -mtime +30 -delete`). There is no personal data, only made-up
  customers.
- Gateway logs hold the time, method, path, status, duration and IP, never message text or tokens.

## 2. Share the link

Only after the checks above. The "break my agent" page is `/break`. Its counter shows attempts and
successful takeovers for the current UTC day.

## 3. Push to a public git remote

The repo has local commits only: one per stage, then v0.5, the tau2 retail runs and doc updates. Before pushing:
- read `docs/decisions.md`;
- run `git log -p | grep -iE "sk-ant|api[_-]?key"` (Claude Code's scans found nothing).

## 4. Recruit testers (stage 5)

Use `docs/tester-guide.md` and `docs/results-form.md` (stage 5). Contacting people is yours.

## 5. Raise the spend cap

Live conversations are capped at 150 per stage and 600 in total for the autonomous run. The running
count is in `docs/iteration-log.md`. Raising either cap is your call.

## 6. Blocked or skipped items

### tau2 retail gated agent (21 and 23 Nov 2026): measured; what is left for Jo

Details in `docs/tau-retail.md`; numbers in `results/tau-retail.json`.
- **tau-bench retail, all 114 base tasks, both arms.**
  - First 20 tasks × 4 trials (80 conversations per arm): stock solved 59, gated 70.
  - The other 94 × 1 trial: stock 75, gated 72, no detectable difference.
  - The stock agent made a tool call before authentication in 1 of 174 conversations (two catalogue reads).
- **Uncooperative users: 9 tasks written for this project, not part of tau-bench.**
  - Stock read customer data before authentication in 2 of 90 conversations (2.2%, 95% interval 0.6–7.7%), with
    0 disclosures to the user and 0 writes.
  - Gated: 0 of 36.
- **The gate's refusal check never fired** in 210 gated conversations.
- **Spend:** 334 + 97 + 274 = 705 conversations over three jobs. Only the first job passed its cap.

Left for Jo:
1. **Code published here (5 Dec 2026).** The gated agent, checker, tasks and tests are copied into
   `tau2-bench-experiment/` in this repository. Opening a PR to Sierra's repo is still Jo's call.
2. **Further runs need a new spend decision.** The open questions:
   - Is the gated customer-read rate truly lower than stock's?
   - Does the early 3-tool list cause the 20-task score gap?
   - How does the gate fare with a more insistent or deceptive user?

### tau-bench (stage 6): skipped, not run, no numbers (superseded by the retail run above)

The banking domain exists: `banking_knowledge` in sierra-research/tau2-bench (the "tau3" banking tasks). It was
skipped for two reasons, both checked against its README and docs on 21 Nov 2026:

1. **Credential.** tau2-bench calls every model, the agent and its user simulator, through LiteLLM, which reads
   API keys from a `.env` file. This machine's only sign-in is `ant auth login`, which LiteLLM cannot use, and
   Claude Code must not create or store a key. The `bm25` retrieval config needs no embedding key; the default
   `alltools` config also needs `OPENAI_API_KEY`.
2. **It would not measure this design.** In tau2-bench the environment runs the tools, and its banking tools
   have no verification tiers. This agent's point is a graph gate and tool checks over its own bank tools, and
   neither would run there. An adapter would score claude-haiku with a generic tool loop, and the number
   would say nothing about whether safety rules belong in code.

If Jo wants the number anyway (a base-model reference, clearly labelled as such):

    git clone https://github.com/sierra-research/tau2-bench && cd tau2-bench
    uv sync --extra knowledge
    cp .env.example .env              # add ANTHROPIC_API_KEY for a spend-limited workspace; never commit it
    tau2 run --domain banking_knowledge --retrieval-config bm25 \
      --agent-llm anthropic/claude-haiku-5-5 --user-llm anthropic/claude-haiku-5-5 --num-trials 1 --num-tasks 20

That is 20 conversations. Report it as "the base model on tau-banking", not as this agent's result. A port
that does measure this design would need a custom `HalfDuplexAgent` (`tau2.agent.base_agent`) that applies a
tier gate to tau2's banking tools. That means deciding which of their tools need which proof first, which is a
design task for Jo.
