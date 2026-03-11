#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-8501}"

if [ -x ".venv/bin/streamlit" ]; then
  PATH=".venv/bin:${PATH}"
fi

exec streamlit run src/app.py \
  --server.port "$PORT" \
  --server.address 0.0.0.0 \
  --server.headless true
