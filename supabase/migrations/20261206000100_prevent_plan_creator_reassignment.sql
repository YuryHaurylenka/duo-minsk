-- Preserve the original author of a shared date plan.
-- Both couple members may edit the plan, but neither may rewrite its creator.
CREATE OR REPLACE FUNCTION private.prevent_duo_date_plan_creator_change()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $function$
BEGIN
  IF NEW.created_by IS DISTINCT FROM OLD.created_by THEN
    RAISE EXCEPTION 'Date plan creator cannot be changed'
      USING ERRCODE = '42501';
  END IF;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION private.prevent_duo_date_plan_creator_change()
  FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS prevent_duo_date_plan_creator_change
  ON public.duo_date_plans;
CREATE TRIGGER prevent_duo_date_plan_creator_change
  BEFORE UPDATE OF created_by ON public.duo_date_plans
  FOR EACH ROW
  EXECUTE FUNCTION private.prevent_duo_date_plan_creator_change();
