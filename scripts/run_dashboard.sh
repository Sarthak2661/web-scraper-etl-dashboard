#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
frontend="$project_root/frontend"
cd "$frontend"

if curl --silent --fail --output /dev/null "http://127.0.0.1:3000/"; then
    echo "SkillSync already appears to be running at http://127.0.0.1:3000"
    exit 0
fi

if [[ ! -d "$frontend/node_modules" ]]; then
    npm install
fi

export SKILLSYNC_API_URL="${SKILLSYNC_API_URL:-http://127.0.0.1:8000}"
exec npm run dev -- --hostname 127.0.0.1 --port 3000
