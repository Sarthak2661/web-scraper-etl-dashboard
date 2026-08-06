#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

python_bin="$project_root/.venv/bin/python"
if [[ ! -x "$python_bin" ]]; then
    python_bin="python3"
fi

if curl --silent --fail --output /dev/null "http://127.0.0.1:8000/health"; then
    echo "API already appears to be running at http://127.0.0.1:8000"
    echo "Open docs at http://127.0.0.1:8000/docs"
    exit 0
fi

exec "$python_bin" -m uvicorn api.main:app --host 127.0.0.1 --port 8000
