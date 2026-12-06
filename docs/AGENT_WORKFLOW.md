# DUO agent workflow and evidence contract

_Last reviewed: 6 December 2026_

This document defines what project agent configuration and task evidence mean. Configuration makes a role available; it does not prove that the role was assigned, that a process started, or that work was delivered.

## Configured roles and capacity

The project registry is `.codex/config.toml`; role instructions live under `.codex/agents/`.

| Role | Profile | Scope |
|---|---|---|
| Architect | `.codex/agents/architect.toml` | Read-only architecture analysis and design risks |
| Backend | `.codex/agents/backend.toml` | Scoped FastAPI, domain, persistence, and backend test implementation |
| Security | `.codex/agents/security.toml` | Read-only application/database security review |
| QA | `.codex/agents/qa.toml` | Read-only journey, regression, and test coverage investigation |
| AI-Product | `.codex/agents/ai_product.toml` | Grounded recommendation behavior, evaluation, and fallback |
| Frontend | `.codex/agents/frontend.toml` | Scoped React/Vite implementation and frontend tests |

The configured limit is four concurrent threads per session. There are six role profiles, so not all roles run on every task. Architect, Security and QA are read-only reviewers; Backend and Frontend are scoped code implementers; AI-Product owns product/AI evaluation and may implement only when its task explicitly assigns a bounded code scope. A coordinator assigns only the roles needed for the task; configured roster membership is not execution evidence. Project agent settings do not expand permissions beyond the parent session. No role may deploy, merge, or access/write the Primary DB.

## Delivery states: do not collapse them

Report each state separately and support it with its own evidence:

1. **Configured** — role and profile path exist in the checked-out registry.
2. **Assigned** — a task/run manifest names that role, scope, and acceptance criteria.
3. **Process started** — a process/session identifier and start timestamp are recorded.
4. **Completed** — the process ended with an exit status and a saved result. A process log alone may be incomplete.
5. **Code changed** — a reviewed diff identifies changed paths and requirement mapping.
6. **Tested** — exact command, environment, exit code, output/artifact, and tested commit SHA are recorded. Local checks are not GitHub CI.
7. **Committed** — Git records a commit SHA containing the change.
8. **Pushed** — the remote branch is confirmed at that SHA.
9. **PR opened** — a GitHub PR URL/state is obtained from a refreshed GitHub API snapshot.
10. **CI passed** — named checks and run IDs conclude successfully for the exact PR head SHA.
11. **Merged** — GitHub records the merge and the merge SHA is verified on the target branch.
12. **Deployed** — deployment evidence identifies environment, status, and deployed SHA. A Preview is not Production.

Missing evidence is `unknown` or `not verified`, never an inferred success. There is no auto-merge or auto-deploy. Merge and Production release require explicit owner approval; deployment also requires separate explicit authorization under repository safety rules.

## PR, merge and release ownership

- Backend/Frontend implementers change code and tests only inside their assigned scope. Architect, Security and QA provide independent reviews; AI-Product owns product/AI evaluation and only implements when explicitly assigned.
- The coordinator consolidates the diff, runs the final checks, creates the commit, pushes the branch and opens/updates a Draft PR when the task explicitly authorizes publication. The coordinator refreshes GitHub API state and ties CI checks to the exact PR head SHA.
- Agents do not merge PRs. The repository owner reviews the PR and explicitly approves merge. Production deployment is a separate action requiring separate explicit authorization.
- A Draft PR is the default hand-off; it is not evidence of CI success, merge or deployment.

## Required run manifest

Maintain one durable manifest per run/task under `docs/agent-runs/<date>-<run-id>.json` plus a human-readable `.md` synthesis beside it. Full process logs may remain local in the dashboard run directory, but the committed manifest and synthesis must preserve role assignments, exit codes, changed files, test evidence, commit/push/PR/CI/merge/deploy state. The manifest must include:

- Run ID and task ID; exact specification path/revision (commit SHA or content hash); acceptance criteria and forbidden scope/actions.
- Assigned roles and exact profile paths; process/session IDs; start/end timestamps; exit status; output/report paths.
- Changed file paths and diff/review references.
- Exact test commands, environment, results/exit codes, artifacts, and the commit SHA each result covers.
- Commit SHA; push state and remote SHA; PR URL/state; GitHub API snapshot timestamp/source/errors.
- CI workflow/run/check IDs, conclusions, and tested head SHA; Preview URL/status/SHA where applicable.
- Merge state/SHA; deployment environment/status/SHA and owner approval reference.
- Per-criterion links to implementation, tests, reviewer, PR, and CI evidence, or explicit `not_run`/`unknown` reason.

Keep evidence records append-only or versioned so status changes remain auditable. Never place secrets, tokens, private user data, or connection strings in manifests.

## GitHub and dashboard freshness

GitHub data is not assumed to be parsed or current. A PR, check, merge, or deployment claim requires an actual API snapshot. Label each snapshot with source, fetch timestamp, covered repository/ref/SHA, and fetch errors. If unavailable, stale, or partial, show `unknown` and the last successful snapshot time. Transport connected status is not run completion. Dashboard counts and phases should derive from the manifest and evidence, not hardcoded labels or hand-maintained totals.

## Review and maintenance

Before a task, record the spec revision, explicit acceptance criteria, risk, allowed files/systems, forbidden actions, and verification plan. Assign one owner per file area and request an independent review when risk warrants it. Each requirement in a report must link to its implementation evidence, test command/result, reviewer, PR, and CI check; if any link does not exist yet, state that precisely.

After every PR open/update and every merge, refresh the GitHub snapshot and update the QA backlog and project status. Update the production-readiness specification when a requirement, acceptance criterion, or its verified status changes; update `README.md` when public behavior, setup, stack, or architecture changes; update `docs/SECURITY.md` when auth, data access, threats, or release controls change. If a document is not relevant to a PR, record that no change was needed rather than editing it mechanically. Record only what refreshed evidence proves; distinguish local checks, CI, Preview, merge, and deployment. This rule does not authorize opening/merging/deploying.

## Safety boundary

Supabase Primary DB is read-only. Never run migrations, writes, seeds, destructive tests, or write-capable procedures against it. Use disposable local/CI PostgreSQL or an explicitly authorized non-production project. Never deploy, merge, change production settings, rotate secrets, or expose credentials without the required explicit owner approval.
