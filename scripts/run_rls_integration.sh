#!/usr/bin/env bash
set -euo pipefail

: "${DUO_RLS_TEST_DATABASE_URL:?Set this to a fresh, disposable PostgreSQL test database; never use Primary/Production}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PSQL=(psql -X --set ON_ERROR_STOP=1 "$DUO_RLS_TEST_DATABASE_URL")

"${PSQL[@]}" --file "$ROOT_DIR/supabase/tests/database/bootstrap_schema.sql"
"${PSQL[@]}" --file "$ROOT_DIR/supabase/migrations/20261206000100_prevent_plan_creator_reassignment.sql"
"${PSQL[@]}" --file "$ROOT_DIR/supabase/tests/database/rls_isolation.sql"

echo "RLS SQL integration passed; all fixture writes were rolled back."
