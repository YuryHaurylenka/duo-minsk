#!/bin/bash
set -euo pipefail

DUO_REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
export DUO_REPO_ROOT
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/3.11/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export DUO_CODEX_MODEL="${DUO_CODEX_MODEL:-gpt-6-luna}"
export DUO_ORCH_STATE="$DUO_REPO_ROOT/ops/agent-orchestrator/state"
export DUO_ORCH_HIDE_TOKEN=1

CODEX_EXTENSION_DIR="$(ls -dt "$HOME"/.vscode/extensions/openai.chatgpt-*/ 2>/dev/null | head -1 || true)"
CODEX_BIN="${CODEX_EXTENSION_DIR%/}/bin/macos-aarch64/codex"
if [[ ! -x "$CODEX_BIN" ]]; then
  CODEX_BIN="$(command -v codex || true)"
fi
if [[ -z "$CODEX_BIN" || ! -x "$CODEX_BIN" ]]; then
  echo "Codex CLI not found. Open VS Code and install/sign in to the Codex extension." >&2
  exit 127
fi
export DUO_CODEX_BIN="$CODEX_BIN"
PYTHON_BIN="$(command -v python3)"
if [[ -z "$PYTHON_BIN" ]]; then echo "python3 not found" >&2; exit 127; fi
export DUO_PYTHON_BIN="$PYTHON_BIN"
umask 077
