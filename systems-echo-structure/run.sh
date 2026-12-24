#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
HOST="${EKBRAIN_HOST:-127.0.0.1}"
PORT="${EKBRAIN_PORT:-8787}"
exec python3 cli.py serve --host "$HOST" --port "$PORT"
