# RLS testing: local and CI environments

## Default workflow: GitHub Actions (no local Docker required)

Developers do **not** need to keep Docker running on their Mac.

The `DUO CI` workflow provisions a fresh, disposable PostgreSQL 17 service inside the GitHub-hosted runner for the duration of the backend/RLS job:

- GitHub Actions starts the PostgreSQL service automatically.
- The job runs backend tests and the isolated RLS SQL harness against that service.
- GitHub Actions destroys the runner and its service when the job finishes.
- No local Docker daemon, persistent local database, cloud test database, or Primary DB connection string is needed.

This is the default and recommended way to run checks. The service is ephemeral and is not shared with the developer's computer.

## Optional local workflow

Local PostgreSQL/Docker is only for developers who specifically want to reproduce a database failure before pushing a change. It is not a project prerequisite and must not run continuously.

If a local container named `duo-rls-test-db` exists, it can be stopped when not in use:

```sh
docker stop duo-rls-test-db
```

Restart it only when intentionally doing local database work:

```sh
docker start duo-rls-test-db
```

Stopping the container does not delete its volume. Do not remove the volume unless its contents are known to be disposable and no longer needed.

## Important scope limitation: isolated RLS harness is not full Supabase

The current CI bootstrap in `supabase/tests/database/bootstrap_schema.sql` creates a deliberately isolated test schema, roles, helper functions, policies, and fixtures needed by the RLS isolation assertions. It is useful for regression-testing the specific security invariants represented by that harness.

It is **not** a complete export of the live Supabase schema and does not reproduce the hosted Supabase Auth service in full. A green run therefore means the checked-in RLS harness passed against disposable PostgreSQL; it must not be described as proof that every production Supabase policy, trigger, function, grant, or Auth integration has been exercised.

A separate hosted-Supabase/Auth end-to-end suite remains future work. It must use a dedicated non-production Supabase project and explicitly approved test credentials. Never use the Primary/Production database for automated writes or integration fixtures.

## Safety boundary

- Never point local tests or CI at the Primary/Production database.
- Never put a database password, connection URI, production rows, or secrets in Git.
- Never require a developer to leave Docker running for CI.
- CI must create and destroy its own disposable database service.
- Keep the distinction between the isolated RLS regression harness and full hosted Supabase/Auth E2E coverage visible in test reports and release readiness documentation.
