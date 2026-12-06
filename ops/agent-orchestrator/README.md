# DUO Agent Orchestrator (local MVP)

A small, auditable control plane for bounded Codex CLI tasks. It is intentionally dependency-free (Python standard library + SQLite) so it can be tested locally without touching Supabase or production infrastructure.

## What it does

- Persists tasks and append-only event records in SQLite.
- Starts **paused**. New tasks are `awaiting_approval`; a human must approve each task.
- A single worker claims approved tasks by priority and creates a separate Git worktree/branch per task. An OS file lock prevents a second worker; after a crash/restart, orphaned `running` tasks are marked failed for manual inspection instead of being silently replayed.
- Calls `codex --model gpt-6-luna --config approval_policy="never" exec --json --sandbox workspace-write --trust` (for read-only roles, `--sandbox read-only`) with the selected `.codex/agents/*.toml` role profile and a bounded task prompt.
- Streams structured Codex progress events into the dashboard while the task is running; stores the full JSONL trace locally with owner-only permissions. Captures exit code, branch, worktree, timestamps, and final result.
- Rejects non-loopback bind addresses, even if `DUO_ORCH_HOST` or `--host` is overridden.
- Never commits, pushes, opens PRs, merges, deploys, changes secrets, or writes to Supabase Primary DB.

This is a **local MVP, not 24/7 cloud execution**. It runs only while the host is awake and both server and worker processes are alive. Cloud deployment requires a persistent worker host, managed PostgreSQL/queue, secret manager, TLS/auth, monitoring, budget limits, and a dedicated non-production execution environment. Do not expose this development HTTP server directly to the internet.

## Start on the Mac

From the repository root:

```bash
python3 ops/agent-orchestrator/orchestrator.py serve
```

Open `http://127.0.0.1:8766`; the token is bootstrapped into the dashboard only because the server is strictly loopback-bound. Create tasks from the page. The queue is paused by default. Approve each task in the dashboard, then press **Resume worker**. Live progress events appear in the event journal while Codex is running.

In a second terminal, start the worker:

```bash
python3 ops/agent-orchestrator/orchestrator.py worker
```

Check state:

```bash
python3 ops/agent-orchestrator/orchestrator.py status
```

## Keep the local worker running in the background (macOS)

To start the dashboard server and worker automatically at login and restart them after a crash:

```bash
./ops/agent-orchestrator/launchd/install.sh
```

Check the services with `launchctl print gui/$(id -u)/com.duo.agent-orchestrator.server` and `launchctl print gui/$(id -u)/com.duo.agent-orchestrator.worker`. Logs are written to `~/Library/Logs/DUO/` with owner-only permissions. Remove the auto-start services with `./ops/agent-orchestrator/launchd/uninstall.sh`; this leaves the queue, token, traces and worktrees untouched.

LaunchAgents run while the user session is logged in and the Mac is awake. They restart after process crashes and on the next login, but **they do not prevent macOS sleep** and are not a cloud 24/7 service. The queue still requires explicit task approval.

The Codex CLI must be installed and authenticated in the same user environment. The worker defaults to `gpt-6-luna` (appropriate for Free/Go Codex access) and medium reasoning effort; override with `DUO_CODEX_MODEL` or `DUO_CODEX_BIN` if your account has another supported model. The CLI model is explicit so a stale global `~/.codex/config.toml` model cannot break background jobs. If Codex is unavailable, the task is recorded as failed with a clear error; it is not simulated. Use `DUO_AGENT_TIMEOUT_SECONDS` to set the per-task timeout (default 1800 seconds).

State, token, task traces, and worktrees are stored under `ops/agent-orchestrator/state/` and are git-ignored. The state directory is mode 0700; token, SQLite database, and JSONL traces are mode 0600. The HTTP server is strictly loopback-only (`127.0.0.1` or `::1`); non-loopback bind addresses are rejected because the local dashboard bootstraps its bearer token into the page. Do not expose this service to a LAN or the public internet.

## Tests

```bash
python3 -m unittest discover -s ops/agent-orchestrator -p 'test_*.py' -v
```

## Operating model and limitations

This version uses a **single worker**, not simultaneous peer-to-peer agents. Role profiles are specialized task instructions. A task may request a specialist review, but independent multi-agent debate/cross-review is not implemented in this MVP. A future cloud version should model explicit workflow stages (implement → security review → QA → coordinator), store each stage's trace, and enforce approval gates between them.

Read-only roles (`architect`, `qa`, `security`) run with the read-only sandbox. Implementer roles use `workspace-write` with `approval_policy="never"`; the filesystem sandbox remains enforced and the dangerous sandbox bypass is never used. Each task gets an isolated git worktree. Completed worktrees are retained for human inspection; changes are not merged back into the primary checkout. The worker runs each Codex task in a new process group; timeout handling terminates the whole group and bounds output draining. The worker does not infer that a task is complete merely because the model returned: review the diff and run tests before manually cherry-picking or opening a PR.
