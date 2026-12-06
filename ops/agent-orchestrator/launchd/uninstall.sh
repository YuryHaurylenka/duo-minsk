#!/bin/bash
set -euo pipefail
DEST="$HOME/Library/LaunchAgents"
DOMAIN="gui/$(id -u)"
for name in server worker; do
  label="com.duo.agent-orchestrator.$name"
  launchctl bootout "$DOMAIN/$label" 2>/dev/null || true
  rm -f "$DEST/$label.plist"
done
echo "DUO LaunchAgents removed. SQLite state, token, traces and worktrees were left untouched."
