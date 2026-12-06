# DUO Codex Agent Workflow

## What is configured

Project-scoped Codex roles live in `.codex/agents/` and are registered in `.codex/config.toml`.

| Role | Main responsibility | File access |
|---|---|---|
| Architect | Architecture map, design risks, implementation plans | Read-only |
| Backend | FastAPI, domain logic, SQLAlchemy, backend tests | Scoped implementation |
| Security | Auth, RLS, grants, authorization, threat review | Read-only |
| QA | User journeys, regression risks, reproducible defects | Read-only |
| AI/Product | Grounded AI planner, recommendation quality, evaluation | Scoped implementation |

The project config allows up to four spawned agents at once. Roles are specialized instructions, not separate paid accounts or independent unlimited model subscriptions. Their usage is subject to the Codex account/workspace limits.

## Activation

1. Merge the base RLS/CI PR #72 into `main`.
2. Retarget this agent-setup PR (#73) to `main` after #72 is merged, then review and merge it.
3. Pull the updated repository locally.
4. Open the repository in Codex.
5. Review and trust the project when Codex prompts. Project-scoped config is not loaded for an untrusted project.
6. Reload/restart the Codex session so the project instructions and agent definitions are discovered.
7. Ask Codex to list the available project agents or delegate a bounded task to a named role.

## Example prompts

Architecture audit:

```text
Use the architect agent to map the current DUO backend and database architecture.
Do not edit files. Return the 10 highest-risk gaps with evidence and acceptance criteria.
```

Security audit:

```text
Use the security agent to audit authorization and RLS paths.
Read-only only. Do not connect to Supabase Primary DB or run SQL against it.
Return confirmed findings separately from hypotheses.
```

QA audit:

```text
Use the QA agent to map the critical user journeys and identify missing E2E coverage.
Do not edit files or mutate any database.
```

Implementation after review:

```text
Use the backend agent for the single approved task [describe task].
Work only on the assigned scope, add tests, and report exact commands and results.
Do not deploy, merge, or access Supabase Primary DB.
```

## Operating model

- Start with read-only architecture, security, and QA discovery.
- The coordinator consolidates findings, resolves conflicts, and creates a prioritized implementation plan.
- Assign implementation to one owner per file area. Avoid parallel edits to the same files.
- Ask a separate read-only reviewer to inspect the diff before acceptance.
- Run the relevant CI suite and inspect the results before declaring the task done.
- Keep changes on feature branches and use pull requests. Never merge automatically.

## Safety boundary

Supabase Primary DB remains read-only. No migrations, writes, destructive tests, seeds, or production operations are allowed without explicit, separate user authorization. The agent configuration does not grant additional access; agents inherit the parent Codex session's permissions.
