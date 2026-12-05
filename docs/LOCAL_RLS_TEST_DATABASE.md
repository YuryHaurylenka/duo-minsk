# RLS test database bootstrap status

## Current local container

A local-only PostgreSQL 17 container was created on the developer Mac:

- Container: `duo-rls-test-db`
- Database: `duo_rls_test`
- Role: `duo_test` (container-local database owner)
- Host binding: `127.0.0.1:55432`
- Persistent Docker volume: `duo-rls-test-data`
- Extension: `pgcrypto`

The database was verified to accept connections and currently contains zero application tables. It is isolated from the Supabase Primary database. Do not copy production data into it.

Run local SQL commands without exposing the password or creating a network listener:

```sh
docker exec -i duo-rls-test-db psql -U duo_test -d duo_rls_test -v ON_ERROR_STOP=1 \
  --file supabase/tests/database/rls_isolation.sql
```

This command is **not expected to pass yet**: the container does not have the Supabase Auth schema/roles or the DUO application schema.

## Blocking repository gap: no reproducible baseline schema

The tracked `supabase/migrations/` directory contains incremental security/performance changes, but does not contain a complete initial schema for the existing application tables. The current RLS suite depends on pre-existing objects including:

- Supabase roles: `anon`, `authenticated`, `service_role`, and `duo_match_backend`
- `auth.users` and `auth.uid()`
- DUO tables such as `couples`, `couple_members`, `duo_date_plans`, `place_activity`, `places`, `cities`, and event-sync tables
- Existing policies, functions, grants, indexes, and constraints referenced by later migrations and assertions

The repository currently has only one backend Alembic migration, which creates `places`; that is not a substitute for the Supabase schema and RLS policies.

Therefore, applying the checked-in Supabase migrations to a fresh PostgreSQL container cannot reconstruct the live schema. A fabricated minimal schema would make the test pass against a mock rather than the deployed security model and is not acceptable.

## Required safe next step

Create a **versioned baseline migration/schema snapshot** from the actual current Supabase schema, without exporting production rows or secrets. This requires an authorized schema-only dump or equivalent read-only schema inspection of the Primary database. Review the dump to remove provider-managed objects and environment-specific data, then commit it as the reproducible starting point for local Supabase and CI.

After the baseline is reviewed:

1. Start the official Supabase local stack (or a fully compatible test stack) in Docker, so Auth roles, `auth.users`, and `auth.uid()` match Supabase behavior.
2. Apply the baseline and all subsequent migrations from an empty database.
3. Run `supabase/tests/database/rls_isolation.sql` and require a successful rollback.
4. Configure CI to start the same stack from repository files. No personal cloud connection string or production credential should be required.
5. Keep the existing warning until the full suite executes against this reproducible environment.

## Safety boundary

- Never point local tests at the Primary/Production database.
- Never put a database password, connection URI, or production dump containing rows in Git.
- The developer-local Docker container is not reachable by GitHub-hosted Actions at `127.0.0.1`; CI must create its own disposable service/stack.
- Do not claim RLS integration passed until the real schema and Supabase role behavior are exercised.
