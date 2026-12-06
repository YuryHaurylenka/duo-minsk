from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "supabase" / "migrations"
RLS_SQL = ROOT / "supabase" / "tests" / "database" / "rls_isolation.sql"


def test_member_preferences_security_definer_is_hardened():
    migration = (MIGRATIONS / "20261121173259_validate_couple_member_preferences.sql").read_text()
    assert "SECURITY DEFINER" in migration
    assert "SET search_path = ''" in migration
    assert "requesting_user uuid := (SELECT auth.uid())" in migration
    assert "user_id = requesting_user" in migration
    grants = (MIGRATIONS / "20261121173224_secure_couple_member_preferences.sql").read_text()
    assert "REVOKE ALL ON FUNCTION private.set_couple_member_preferences(uuid, jsonb) FROM PUBLIC, anon" in grants
    assert "GRANT EXECUTE ON FUNCTION private.set_couple_member_preferences(uuid, jsonb) TO authenticated" in grants
    assert migration.index("jsonb_typeof(target_preferences -> 'avoid')") < migration.index("jsonb_array_length(target_preferences -> 'interests')")


def test_match_backend_role_is_non_login_and_rls_scoped():
    migration = (MIGRATIONS / "20261121185839_lock_down_match_client_writes.sql").read_text()
    assert "CREATE ROLE duo_match_backend NOLOGIN INHERIT" in migration
    assert "GRANT authenticated TO duo_match_backend" in migration
    assert "REVOKE ALL ON public.duo_match_candidates FROM authenticated" in migration
    assert "REVOKE ALL ON public.duo_match_votes FROM authenticated" in migration
    assert "FOR ALL TO duo_match_backend" in migration
    assert "cm.user_id = (SELECT auth.uid())" in migration


def test_runtime_login_can_assume_match_role_transaction_locally():
    migration = (MIGRATIONS / "20261121190516_grant_match_backend_to_runtime_role.sql").read_text()
    assert "GRANT duo_match_backend TO duo_api" in migration
    auth = (ROOT / "backend" / "app" / "auth.py").read_text()
    assert 'db.execute(text("RESET ROLE"))' in auth
    assert 'db.execute(text("SET LOCAL ROLE duo_match_backend"))' in auth


def test_live_rls_suite_checks_privileged_rpc_posture():
    sql = RLS_SQL.read_text()
    assert "has_function_privilege('anon', 'private.join_couple(text)', 'EXECUTE')" in sql
    assert "has_function_privilege('authenticated', 'private.join_couple(text)', 'EXECUTE')" in sql
    assert "private.set_couple_member_preferences(uuid,jsonb)" in sql
    assert "p.prosecdef IS TRUE" in sql
    assert "p.proconfig @> ARRAY['search_path=\"\"']" in sql


def test_member_preferences_rpc_is_user_scoped_and_validated_in_live_suite():
    sql = RLS_SQL.read_text()
    scenario = sql.split("-- Member preferences are scoped to the caller", 1)[1]
    scenario = scenario.split("  SELECT count(*) INTO visible_count FROM public.duo_date_plans;", 1)[0]
    assert "private.set_couple_member_preferences" in scenario
    assert "current_setting('duo.test.couple_a')::uuid" in scenario
    assert "preferences #> ARRAY['members', current_setting('duo.test.user_a')]" in scenario
    assert "preferences #> ARRAY['members', current_setting('duo.test.user_f')] IS NOT NULL" in scenario
    assert "current_setting('duo.test.couple_b')::uuid" in scenario
    assert "EXCEPTION WHEN insufficient_privilege THEN NULL;" in scenario
    assert "EXCEPTION WHEN invalid_parameter_value THEN NULL;" in scenario


def test_couple_member_can_leave_without_removing_partner_in_live_suite():
    sql = RLS_SQL.read_text()
    scenario = sql.split("-- A member may leave their own couple, but cannot remove the partner.", 1)[1]
    scenario = scenario.split("SET LOCAL ROLE anon;", 1)[0]
    assert "DELETE FROM public.couple_members" in scenario
    assert "user_id = current_setting('duo.test.user_a')::uuid" in scenario
    assert "IF affected <> 1 THEN" in scenario
    assert "user_id = current_setting('duo.test.user_f')::uuid" in scenario
    assert "-- Verify partner retention as the privileged test role" in scenario
    assert "RESET ROLE;\nDO $test$" in scenario
    assert "Partner membership was removed when the other member left" in scenario


def test_match_mutual_vote_scenario_restores_first_members_own_vote():
    sql = RLS_SQL.read_text()
    scenario = sql.split("-- Exercise the second member's Match vote", 1)[1]
    scenario = scenario.split("-- A user who already belongs to a couple", 1)[0]
    assert "PERFORM set_config('request.jwt.claim.sub', current_setting('duo.test.user_a'), true);" in scenario
    assert "AND user_id = current_setting('duo.test.user_a')::uuid;" in scenario
    assert "First member could not restore their own Match vote" in scenario
    assert "PERFORM set_config('request.jwt.claim.sub', current_setting('duo.test.user_f'), true);" in scenario
    assert "Expected one mutual Match after both members liked the candidate" in scenario
