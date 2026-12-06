# DUO Agent Orchestrator — Security Review

- Date: 6 December 2026
- Reviewer: Codex CLI, `security` role
- Task ID: `332b86cc-443c-4752-8224-13e5f95fa320`
- Mode: read-only, `gpt-6-luna`, exit code 0
- Review target: commit `83d9612` (before the hardening follow-up)

## Security review: `ops/agent-orchestrator`

**No blocker found under the documented default configuration**: the server binds to loopback, requires a bearer token for API routes, and starts paused. I found two hardening issues that matter if configuration or process failures differ from the expected setup.

### Findings

- **Medium — Non-loopback binding exposes the bearer token.**
  Evidence: [orchestrator.py](ops/agent-orchestrator/orchestrator.py:200) embeds the token in the unauthenticated dashboard HTML; [orchestrator.py](ops/agent-orchestrator/orchestrator.py:246) allows `--host` or `DUO_ORCH_HOST` to select any bind address.
  **Precondition and impact:** If the server is bound to a network interface, anyone who can reach it can request `/`, extract the token, and use the authenticated task, approval, and worker-control APIs.
  **Remediation:** Reject non-loopback hosts in this local-only server, or serve the dashboard without the token and require explicit token entry. Add a negative test for non-loopback binding and a test that unauthenticated HTML does not disclose credentials.

- **Medium — Timeout may not stop a task or return control.**
  Evidence: [orchestrator.py](ops/agent-orchestrator/orchestrator.py:164) kills only the direct Codex process; the worker continues waiting for the output reader to reach EOF at lines 166–172.
  **Precondition and impact:** If Codex starts a child process that inherits stdout, killing Codex may leave the child running and the pipe open. The task can then exceed its configured timeout indefinitely, with the worker stuck and the child still able to act in the worktree.
  **Remediation:** Launch Codex in a process group/session, terminate the whole group on timeout, and bound the output-drain wait. Test a fake Codex process that spawns a child retaining stdout.

### Other checks

- Task approval uses a conditional status update; claiming is serialized with `BEGIN IMMEDIATE`. Task input is passed as an argument list, not through a shell.
- Read-only roles select `read-only`; implementer roles select `workspace-write`. Worktrees are created per task. These paths lack tests for concurrent claims, role mapping across every role, and worktree isolation.
- Progress events use fixed summaries rather than raw command/event text. Full traces are stored separately and the log directory/file are restricted to owner access. Add tests for trace permissions and for sensitive values remaining absent from progress events.
- A worker crash can leave a task in `running` indefinitely; there is no startup reconciliation or stale-task recovery. Add a crash/restart test and define a safe recovery policy.
- Token auth is a shared bearer-token boundary: any holder can list task prompts/results, approve tasks, and resume the queue. Access logging does not log the Authorization header.

### Verification

Commands run:

- `python3 -m unittest discover -s ops/agent-orchestrator -p 'test_*.py' -v` — **blocked** during import because module-level `Handler.store=Store()` tries to create the default state directory, which the read-only sandbox denies.
- A rerun with `DUO_ORCH_STATE` redirected to a temporary directory — **blocked** because the sandbox provides no writable temporary directory.

No files were changed. No network or database access was performed.

## Follow-up status

The findings were used to implement a follow-up hardening patch: loopback-only bind validation, process-group termination with bounded output draining, single-worker locking, stale-task recovery, and import-safe handler initialization. A follow-up read-only Security re-review was completed against commit `f38d1a8`: all three original findings passed by source inspection, with no new confirmed vulnerability. The reviewer could not rerun tests in its read-only sandbox; the local Mac run passed 13/13. See [Security re-review](20261206-orchestrator-security-rereview.md).

[executed on device: MacBook-Air-Urij.local (2a242882-f416-437f-8140-4f0d167a2840)]