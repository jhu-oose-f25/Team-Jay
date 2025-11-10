#!/usr/bin/env bash
set -euo pipefail

echo "🐍 Starting FastAPI (uvicorn) on 8000…"
export PYTHONPATH="$(pwd):${PYTHONPATH:-}"
python -m uvicorn backend.api:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo "⏳ Waiting for backend /healthz…"
for i in {1..40}; do
  if curl -fsS http://127.0.0.1:8000/healthz >/dev/null; then
    break
  fi
  sleep 0.5
done

echo "⚛️  Starting Next.js on \$PORT…"
cd frontend
# Next ≥13: -p to set port, -H for 0.0.0.0
npm run start -- -p "${PORT}" -H 0.0.0.0
