#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/launchd/env.sh"
exec "$DUO_PYTHON_BIN" "$DUO_REPO_ROOT/ops/agent-orchestrator/orchestrator.py" serve --host 127.0.0.1 --port 8766
