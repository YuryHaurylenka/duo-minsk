from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RLS_SQL = REPOSITORY_ROOT / "supabase" / "tests" / "database" / "rls_isolation.sql"


def test_personal_activity_ownership_transfer_is_rejected():
    sql = RLS_SQL.read_text()
    attack = sql.split("-- A successful UPDATE would be an ownership-transfer vulnerability.", 1)[1]
    attack = attack.split("-- Couple C has no activity fixture", 1)[0]

    assert "SET user_id = current_setting('duo.test.user_c')::uuid" in attack
    assert "WHERE user_id = current_setting('duo.test.user_a')::uuid" in attack
    assert "IF affected <> 0 THEN" in attack
    assert "RLS allowed User A to transfer personal activity to User C" in attack
    assert "IF affected <> 1 THEN" not in attack
    assert "EXCEPTION WHEN insufficient_privilege THEN NULL;" in attack


def test_couple_activity_transfer_is_rejected():
    sql = RLS_SQL.read_text()
    attack = sql.split("-- Couple C has no activity fixture", 1)[1]
    attack = attack.split("  BEGIN\n    INSERT INTO public.duo_date_plans", 1)[0]

    assert "SET couple_id = current_setting('duo.test.couple_c')::uuid" in attack
    assert "WHERE couple_id = current_setting('duo.test.couple_a')::uuid" in attack
    assert "IF affected <> 0 THEN" in attack
    assert "RLS allowed User A to transfer couple activity to Couple C" in attack
    assert "IF affected <> 1 THEN" not in attack
    assert "EXCEPTION WHEN insufficient_privilege THEN NULL;" in attack


def test_date_plan_creator_cannot_be_reassigned():
    migration = (REPOSITORY_ROOT / "supabase" / "migrations" /
                 "20261206000100_prevent_plan_creator_reassignment.sql").read_text()
    sql = RLS_SQL.read_text()
    attack = sql.split("-- The original creator is audit metadata", 1)[1]
    attack = attack.split("  DELETE FROM public.place_activity", 1)[0]

    assert "BEFORE UPDATE OF created_by ON public.duo_date_plans" in migration
    assert "NEW.created_by IS DISTINCT FROM OLD.created_by" in migration
    assert "USING ERRCODE = '42501'" in migration
    assert "SET created_by = current_setting('duo.test.user_b')::uuid" in attack
    assert "IF NOT EXISTS (" in attack
    assert "created_by = current_setting('duo.test.user_a')::uuid" in attack
    assert "Date plan creator cannot be changed" in migration
