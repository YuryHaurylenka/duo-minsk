# DUO — repository-wide agent instructions

## Mission
Build DUO to a verifiable 10/10 engineering and product standard. Optimize for correctness, security, maintainability, useful product behavior, and demonstrable evidence—not volume of code or feature count.

## Read before work
1. `docs/PROJECT_STATUS.md`
2. `docs/PRODUCTION_READINESS_SPEC.md`
3. `docs/QA_REMEDIATION_BACKLOG.md`
4. Relevant architecture, API, database, and testing documentation.

Treat repository code and passing tests as evidence; documentation and TODOs are not proof that a feature works. Verify the actual user journey and its failure states.

## Non-negotiable safety boundaries
- Supabase Primary DB is READ-ONLY unless the user gives explicit, separate authorization for a specific operation.
- Never run migrations, INSERT/UPDATE/DELETE, DDL, seed scripts, destructive tests, or write-capable procedures against Primary DB.
- Never use Primary DB as a test database. Use disposable local/CI PostgreSQL or a separately authorized non-production project.
- Never deploy, promote, merge PRs, rotate secrets, change Supabase settings, or alter production infrastructure without explicit user approval.
- Never print, commit, or copy secrets, tokens, connection strings, personal data, or production credentials.
- Do not invent test results. Report exact commands, outcomes, and limitations.

## Engineering rules
- Prefer the existing architecture and a well-structured modular monolith. Do not introduce microservices, Kubernetes, Kafka, or new paid services without a demonstrated requirement and approval.
- Keep changes small enough to review but batch related work into meaningful PRs.
- Every behavior change needs appropriate automated tests. Security-sensitive changes need negative tests proving forbidden access is denied.
- Preserve backward compatibility unless a migration plan and rationale are documented.
- Use migrations only for reviewed, version-controlled schema changes; test upgrade and downgrade against disposable databases.
- Avoid N+1 queries, unbounded list endpoints, hidden network calls, and unvalidated external data.
- AI features must be grounded in DUO catalog data, validate structured output, handle provider failure, and never fabricate venues, availability, prices, or opening hours.
- Do not mark a feature complete because a UI element exists. Verify loading, empty, success, error, permission-denied, and refresh/persistence states where relevant.
- Update the relevant docs and QA backlog when scope, behavior, or risk changes.

## Git workflow
- Work on a dedicated feature branch; do not commit directly to main.
- Do not merge pull requests. Open or update a PR and report the checks.
- Do not overwrite another agent's work. Coordinate file ownership and inspect git status/diff before editing.
- Do not modify lockfiles or dependencies unless required; explain why.
- Run focused tests first, then the broadest feasible relevant suite.
- Report changed files, commands run, results, risks, and follow-up work.

## Definition of Done
A task is done only when:
1. Acceptance criteria are explicit and met.
2. Implementation is reviewed for correctness and security.
3. Relevant automated tests pass (or an exact blocker is documented).
4. No unrelated changes or secrets are included.
5. Documentation/backlog is updated where needed.
6. The result is reproducible and the remaining limitations are stated.
