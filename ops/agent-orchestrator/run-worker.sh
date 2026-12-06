#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/launchd/env.sh"
exec "$DUO_PYTHON_BIN" "$DUO_REPO_ROOT/ops/agent-orchestrator/orchestrator.py" worker
