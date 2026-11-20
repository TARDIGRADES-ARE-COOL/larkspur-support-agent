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

The repo has local commits only, one per stage. Before pushing:
- read `docs/decisions.md`;
- run `git log -p | grep -iE "sk-ant|api[_-]?key"` (Claude Code's scans found nothing).

## 4. Recruit testers (stage 5)

Use `docs/tester-guide.md` and `docs/results-form.md` (stage 5). Contacting people is yours.

## 5. Raise the spend cap

Live conversations are capped at 150 per stage and 600 in total for the autonomous run. The running
count is in `docs/iteration-log.md`. Raising either cap is your call.

## 6. Blocked or skipped items

Added as they come up:
- (none yet)
