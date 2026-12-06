# DUO Agent Orchestrator — Security Re-review

- Date: 6 December 2026
- Reviewer: Codex CLI, `security` role
- Task ID: `6d4f45ca-afe1-4bbd-9b79-5a182135edbe`
- Review target: commit `f38d1a8`
- Mode: read-only, `gpt-6-luna`, exit code 0

## Security re-review

**No confirmed vulnerability found** in the requested safeguards. The two medium findings in the previous review—network binding and timeout cleanup—are addressed in the current source. Runtime behavior could not be fully confirmed because the focused tests require temporary writes, which this read-only sandbox blocks.

- **Loopback-only binding — PASS by source inspection.** `validate_bind_host` accepts only IP loopback addresses and rejects hostnames and non-loopback IPs; `serve` calls it before constructing the HTTP server ([orchestrator.py](ops/agent-orchestrator/orchestrator.py:32), [line 287](ops/agent-orchestrator/orchestrator.py:287)). Tests cover accepted and rejected hosts ([test_orchestrator.py](ops/agent-orchestrator/test_orchestrator.py:25)).

- **Process-group timeout cleanup — PASS by source inspection.** Codex starts a new session; timeout handling sends TERM then KILL to its process group, bounds the reader join, and closes the pipe if needed ([orchestrator.py](ops/agent-orchestrator/orchestrator.py:37), [line 190](ops/agent-orchestrator/orchestrator.py:190), [line 203](ops/agent-orchestrator/orchestrator.py:203)). A child-process test exists ([test_orchestrator.py](ops/agent-orchestrator/test_orchestrator.py:37)).

- **Worker restart recovery — PASS by source inspection.** The worker takes its lock before marking stale `running` tasks failed for manual inspection; recovery does not silently requeue them ([orchestrator.py](ops/agent-orchestrator/orchestrator.py:149), [line 155](ops/agent-orchestrator/orchestrator.py:155)). A recovery test is present ([test_orchestrator.py](ops/agent-orchestrator/test_orchestrator.py:30)).

- **Single-worker locking — PASS by source inspection.** A nonblocking OS file lock guards worker startup and is released on exit ([orchestrator.py](ops/agent-orchestrator/orchestrator.py:149), [line 166](ops/agent-orchestrator/orchestrator.py:166)).

- **Queue atomicity — PASS by source inspection.** Claiming uses `BEGIN IMMEDIATE` around the paused check, queued-task selection, status update, and event insert ([orchestrator.py](ops/agent-orchestrator/orchestrator.py:101)). I found no gap that permits two claimers to select the same task.

- **File permissions — PASS by source inspection, with runtime verification blocked.** State and run-log directories are set to `0700`; SQLite DB, token, worker lock/PID, and traces are set to `0600` ([orchestrator.py](ops/agent-orchestrator/orchestrator.py:54), [line 148](ops/agent-orchestrator/orchestrator.py:148), [line 188](ops/agent-orchestrator/orchestrator.py:188), [line 280](ops/agent-orchestrator/orchestrator.py:280)). The private `0700` parent directory protects SQLite WAL sidecars as well.

### Verification

Ran `python3 -m unittest discover -s ops/agent-orchestrator -p 'test_*.py' -v`: **13 tests discovered, all errored in setup** because `tempfile.TemporaryDirectory()` could not find a writable temporary directory. This is a sandbox blocker, not a test assertion failure.

**Changed files:** none. `git status --short` and `git diff --stat` were empty. No database or network access occurred.

## Local verification cross-check

The full focused suite was run on the Mac outside the read-only agent sandbox: **13/13 passed**. Python compilation and `git diff --check` also passed. The agent's inability to rerun tests was due to its read-only sandbox lacking a writable temporary directory, not an assertion failure.

[executed on device: MacBook-Air-Urij.local (2a242882-f416-437f-8140-4f0d167a2840)]