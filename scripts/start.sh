#!/usr/bin/env bash
# One-command local start: builds the chat page and the gateway, then runs the API (:8000) and the
# gateway (:8080), which serves the page. Uses your `ant auth login` sign-in (or ANTHROPIC_API_KEY).
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/opt/go/bin:$PATH"   # where this machine keeps Go; harmless elsewhere
if [ ! -d .venv ]; then python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; fi
if [ ! -d web/app/node_modules ]; then (cd web/app && npm ci); fi
(cd web/app && npm run build >/dev/null)
mkdir -p data
(cd web/gateway && go build -o ../../data/gateway .)
DATA_DIR=data .venv/bin/python -m web.api.server &
API=$!
WEB_DIR=web/app/dist UPSTREAM=http://localhost:8000 DAILY_SESSION_CAP="${DAILY_SESSION_CAP:-200}" ./data/gateway &
GW=$!
trap 'kill $API $GW 2>/dev/null || true' EXIT INT TERM
echo "Open http://localhost:8080 to be a customer, or http://localhost:8080/break to attack. Ctrl-C stops both."
wait
