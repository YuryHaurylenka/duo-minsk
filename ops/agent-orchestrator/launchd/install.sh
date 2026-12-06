#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
SRC="$ROOT/ops/agent-orchestrator/launchd"
DEST="$HOME/Library/LaunchAgents"
LOG_DIR="$HOME/Library/Logs/DUO"
DOMAIN="gui/$(id -u)"
mkdir -p "$DEST" "$LOG_DIR"
chmod 700 "$LOG_DIR"
for name in server worker; do
  label="com.duo.agent-orchestrator.$name"
  plist="$DEST/$label.plist"
  launchctl bootout "$DOMAIN/$label" 2>/dev/null || true
  sed -e "s|__REPO_ROOT__|$ROOT|g" -e "s|__HOME__|$HOME|g" "$SRC/$label.plist.template" > "$plist"
  chmod 644 "$plist"
done
for log in orchestrator-server.log orchestrator-server.error.log orchestrator-worker.log orchestrator-worker.error.log; do
  touch "$LOG_DIR/$log"; chmod 600 "$LOG_DIR/$log"
done
launchctl bootstrap "$DOMAIN" "$DEST/com.duo.agent-orchestrator.server.plist"
launchctl bootstrap "$DOMAIN" "$DEST/com.duo.agent-orchestrator.worker.plist"
launchctl enable "$DOMAIN/com.duo.agent-orchestrator.server"
launchctl enable "$DOMAIN/com.duo.agent-orchestrator.worker"
echo "Installed DUO server and worker LaunchAgents. Dashboard: http://127.0.0.1:8766"
echo "They restart on login/crash; the Mac must remain awake for local jobs to run."
