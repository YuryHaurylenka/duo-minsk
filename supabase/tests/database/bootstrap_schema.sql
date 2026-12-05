-- TEST-ONLY schema baseline for the DUO RLS integration suite.
-- Reconstructed from read-only PostgreSQL catalog metadata of Supabase project
-- minsk-date-ideas on 2026-12-06. No production rows or secrets are included.
-- This is NOT a production migration. Apply only to a disposable local/test DB.
-- Supabase-managed Auth is represented by the minimal auth.users/auth.uid subset
-- used by the RLS suite; this does not emulate the hosted Auth service.

\set ON_ERROR_STOP on
BEGIN;

DO $$ BEGIN CREATE ROLE anon NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE authenticated NOLOGIN; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE service_role NOLOGIN BYPASSRLS; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE duo_match_backend NOLOGIN INHERIT; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN CREATE ROLE duo_api NOLOGIN NOINHERIT; EXCEPTION WHEN duplicate_object THEN NULL; END $$;
ALTER ROLE anon NOLOGIN NOBYPASSRLS;
ALTER ROLE authenticated NOLOGIN NOBYPASSRLS;
ALTER ROLE service_role NOLOGIN BYPASSRLS;
ALTER ROLE duo_match_backend NOLOGIN INHERIT NOBYPASSRLS;
ALTER ROLE duo_api NOLOGIN NOINHERIT NOBYPASSRLS;

GRANT authenticated TO duo_match_backend WITH INHERIT TRUE, SET TRUE;
GRANT anon TO duo_api WITH INHERIT FALSE, SET TRUE;
GRANT authenticated TO duo_api WITH INHERIT FALSE, SET TRUE;
GRANT duo_match_backend TO duo_api WITH INHERIT FALSE, SET TRUE;

CREATE SCHEMA auth;
CREATE SCHEMA private;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role, duo_api;
GRANT USAGE ON SCHEMA auth TO anon, authenticated, service_role;
GRANT USAGE ON SCHEMA private TO authenticated, service_role;

CREATE EXTENSION pgcrypto WITH SCHEMA public;

CREATE TABLE auth.users (
  id uuid PRIMARY KEY,
  aud varchar(255),
  role varchar(255),
  email varchar(255),
  encrypted_password varchar(255),
  email_confirmed_at timestamptz,
  raw_app_meta_data jsonb,
  raw_user_meta_data jsonb,
  created_at timestamptz,
  updated_at timestamptz
);

CREATE OR REPLACE FUNCTION auth.uid()
RETURNS uuid
LANGUAGE sql
STABLE
AS $function$
  SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$function$;
GRANT EXECUTE ON FUNCTION auth.uid() TO PUBLIC;

CREATE SEQUENCE public.duo_event_sync_runs_id_seq
  AS bigint START WITH 1 INCREMENT BY 1 NO MINVALUE NO MAXVALUE CACHE 1;

SET search_path = public, auth, private;

CREATE TABLE public.cities (
  slug text NOT NULL,
  name text NOT NULL,
  country_code character(2) NOT NULL,
  country_name text NOT NULL,
  timezone text NOT NULL,
  currency_code character(3) NOT NULL,
  default_language text NOT NULL,
  is_active boolean DEFAULT false NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  name_localized text NOT NULL,
  country_name_localized text NOT NULL
);

CREATE TABLE public.couple_members (
  couple_id uuid NOT NULL,
  user_id uuid NOT NULL,
  role text DEFAULT 'member'::text NOT NULL,
  joined_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.couples (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  name text DEFAULT 'Наша пара'::text NOT NULL,
  invite_code text DEFAULT upper(substr(encode(gen_random_bytes(8), 'hex'::text), 1, 8)) NOT NULL,
  created_by uuid NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  preferences jsonb DEFAULT '{"members": {}}'::jsonb NOT NULL
);

CREATE TABLE public.duo_date_plans (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  couple_id uuid NOT NULL,
  created_by uuid NOT NULL,
  plan_date date NOT NULL,
  title text DEFAULT 'Наше свидание'::text NOT NULL,
  mood text DEFAULT 'surprise'::text NOT NULL,
  budget numeric(10,2) DEFAULT 100 NOT NULL,
  items jsonb DEFAULT '[]'::jsonb NOT NULL,
  notes text DEFAULT ''::text NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_by uuid
);

CREATE TABLE public.duo_event_sources (
  source_key text NOT NULL,
  source_name text NOT NULL,
  source_url text NOT NULL,
  enabled boolean DEFAULT true NOT NULL,
  last_checked_at timestamp with time zone,
  last_success_at timestamp with time zone,
  last_error text,
  city_slug text DEFAULT 'minsk'::text NOT NULL
);

CREATE TABLE public.duo_event_sync_config (
  id boolean DEFAULT true NOT NULL,
  cron_token text NOT NULL
);

CREATE TABLE public.duo_event_sync_runs (
  id bigint DEFAULT nextval('duo_event_sync_runs_id_seq'::regclass) NOT NULL,
  started_at timestamp with time zone DEFAULT now() NOT NULL,
  finished_at timestamp with time zone,
  source_key text,
  found_count integer DEFAULT 0 NOT NULL,
  upserted_count integer DEFAULT 0 NOT NULL,
  status text DEFAULT 'running'::text NOT NULL,
  details text DEFAULT ''::text NOT NULL,
  city_slug text DEFAULT 'minsk'::text NOT NULL
);

CREATE TABLE public.duo_events (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  source_key text NOT NULL,
  source_url text NOT NULL,
  title text NOT NULL,
  description text DEFAULT ''::text NOT NULL,
  category text DEFAULT 'Событие'::text NOT NULL,
  venue text DEFAULT ''::text NOT NULL,
  address text DEFAULT ''::text NOT NULL,
  starts_at timestamp with time zone NOT NULL,
  ends_at timestamp with time zone,
  price_min numeric(10,2),
  price_max numeric(10,2),
  currency text DEFAULT 'BYN'::text NOT NULL,
  image_url text,
  ticket_url text,
  status text DEFAULT 'scheduled'::text NOT NULL,
  last_verified_at timestamp with time zone DEFAULT now() NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  city_slug text DEFAULT 'minsk'::text NOT NULL
);

CREATE TABLE public.duo_match_candidates (
  session_id uuid NOT NULL,
  place_slug text NOT NULL,
  "position" smallint NOT NULL
);

CREATE TABLE public.duo_match_sessions (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  couple_id uuid NOT NULL,
  city_slug text NOT NULL,
  created_by uuid NOT NULL,
  status text DEFAULT 'active'::text NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  activity_version bigint DEFAULT 0 NOT NULL
);

CREATE TABLE public.duo_match_votes (
  session_id uuid NOT NULL,
  place_slug text NOT NULL,
  user_id uuid NOT NULL,
  liked boolean NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.duo_place_updates (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  place_name text NOT NULL,
  change_type text NOT NULL,
  address text DEFAULT ''::text NOT NULL,
  description text DEFAULT ''::text NOT NULL,
  reported_on date NOT NULL,
  source_name text NOT NULL,
  source_url text NOT NULL,
  verified_at timestamp with time zone DEFAULT now() NOT NULL,
  city_slug text DEFAULT 'minsk'::text NOT NULL
);

CREATE TABLE public.personal_place_activity (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  user_id uuid NOT NULL,
  place_slug character varying(180) NOT NULL,
  place_name text NOT NULL,
  is_favorite boolean DEFAULT false NOT NULL,
  visited_at timestamp with time zone,
  rating smallint,
  note text DEFAULT ''::text NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.place_activity (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  couple_id uuid NOT NULL,
  place_name text NOT NULL,
  is_favorite boolean DEFAULT false NOT NULL,
  visited_at timestamp with time zone,
  rating smallint,
  note text DEFAULT ''::text NOT NULL,
  updated_by uuid NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  place_slug text NOT NULL
);

CREATE TABLE public.places (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  slug character varying(180) NOT NULL,
  name character varying(255) NOT NULL,
  category character varying(120) NOT NULL,
  emoji character varying(16) DEFAULT '✨'::character varying NOT NULL,
  description text DEFAULT ''::text NOT NULL,
  address text DEFAULT ''::text NOT NULL,
  rating character varying(32) DEFAULT '—'::character varying NOT NULL,
  reviews character varying(32) DEFAULT '—'::character varying NOT NULL,
  price_label text DEFAULT ''::text NOT NULL,
  couple_price_label text DEFAULT ''::text NOT NULL,
  level smallint DEFAULT 1 NOT NULL,
  risk character varying(24) DEFAULT 'good'::character varying NOT NULL,
  tip text DEFAULT ''::text NOT NULL,
  website_url text DEFAULT ''::text NOT NULL,
  source_name character varying(120) DEFAULT ''::character varying NOT NULL,
  source_url text DEFAULT ''::text NOT NULL,
  cost numeric(10,2),
  is_active boolean DEFAULT true NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  city_slug text DEFAULT 'minsk'::text NOT NULL,
  latitude double precision,
  longitude double precision,
  location_verified_at timestamp with time zone,
  district text,
  image_url text,
  image_source_url text,
  image_author text,
  image_license text,
  image_license_url text
);

CREATE TABLE public.recommendation_feedback (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  user_id uuid NOT NULL,
  place_slug character varying(180) NOT NULL,
  action character varying(20) DEFAULT 'dismiss'::character varying NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL
);

ALTER SEQUENCE public.duo_event_sync_runs_id_seq OWNED BY public.duo_event_sync_runs.id;

ALTER TABLE cities ADD CONSTRAINT cities_pkey PRIMARY KEY (slug);
ALTER TABLE couple_members ADD CONSTRAINT couple_members_pkey PRIMARY KEY (couple_id, user_id);
ALTER TABLE couples ADD CONSTRAINT couples_invite_code_key UNIQUE (invite_code);
ALTER TABLE couples ADD CONSTRAINT couples_pkey PRIMARY KEY (id);
ALTER TABLE duo_date_plans ADD CONSTRAINT duo_date_plans_pkey PRIMARY KEY (id);
ALTER TABLE duo_event_sources ADD CONSTRAINT duo_event_sources_pkey PRIMARY KEY (source_key);
ALTER TABLE duo_event_sync_config ADD CONSTRAINT duo_event_sync_config_pkey PRIMARY KEY (id);
ALTER TABLE duo_event_sync_runs ADD CONSTRAINT duo_event_sync_runs_pkey PRIMARY KEY (id);
ALTER TABLE duo_events ADD CONSTRAINT duo_events_pkey PRIMARY KEY (id);
ALTER TABLE duo_events ADD CONSTRAINT duo_events_source_key_source_url_key UNIQUE (source_key, source_url);
ALTER TABLE duo_match_candidates ADD CONSTRAINT duo_match_candidates_pkey PRIMARY KEY (session_id, place_slug);
ALTER TABLE duo_match_candidates ADD CONSTRAINT duo_match_candidates_session_id_position_key UNIQUE (session_id, "position");
ALTER TABLE duo_match_sessions ADD CONSTRAINT duo_match_sessions_pkey PRIMARY KEY (id);
ALTER TABLE duo_match_votes ADD CONSTRAINT duo_match_votes_pkey PRIMARY KEY (session_id, place_slug, user_id);
ALTER TABLE duo_place_updates ADD CONSTRAINT duo_place_updates_pkey PRIMARY KEY (id);
ALTER TABLE duo_place_updates ADD CONSTRAINT duo_place_updates_place_name_change_type_source_url_key UNIQUE (place_name, change_type, source_url);
ALTER TABLE personal_place_activity ADD CONSTRAINT personal_place_activity_pkey PRIMARY KEY (id);
ALTER TABLE personal_place_activity ADD CONSTRAINT personal_place_activity_user_place_key UNIQUE (user_id, place_slug);
ALTER TABLE place_activity ADD CONSTRAINT place_activity_couple_id_place_slug_key UNIQUE (couple_id, place_slug);
ALTER TABLE place_activity ADD CONSTRAINT place_activity_pkey PRIMARY KEY (id);
ALTER TABLE places ADD CONSTRAINT places_pkey PRIMARY KEY (id);
ALTER TABLE places ADD CONSTRAINT places_slug_key UNIQUE (slug);
ALTER TABLE recommendation_feedback ADD CONSTRAINT recommendation_feedback_pkey PRIMARY KEY (id);
ALTER TABLE recommendation_feedback ADD CONSTRAINT recommendation_feedback_user_place_key UNIQUE (user_id, place_slug);
CREATE UNIQUE INDEX couple_members_user_id_key ON public.couple_members USING btree (user_id);
ALTER TABLE cities ADD CONSTRAINT cities_country_code_format CHECK (country_code ~ '^[A-Z]{2}$'::text);
ALTER TABLE cities ADD CONSTRAINT cities_currency_code_format CHECK (currency_code ~ '^[A-Z]{3}$'::text);
ALTER TABLE cities ADD CONSTRAINT cities_slug_format CHECK (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'::text);
ALTER TABLE couple_members ADD CONSTRAINT couple_members_role_check CHECK (role = ANY (ARRAY['owner'::text, 'member'::text]));
ALTER TABLE duo_event_sync_config ADD CONSTRAINT duo_event_sync_config_id_check CHECK (id);
ALTER TABLE duo_events ADD CONSTRAINT duo_events_status_check CHECK (status = ANY (ARRAY['scheduled'::text, 'cancelled'::text, 'ended'::text, 'needs_review'::text]));
ALTER TABLE duo_match_sessions ADD CONSTRAINT duo_match_sessions_status_check CHECK (status = ANY (ARRAY['active'::text, 'completed'::text]));
ALTER TABLE duo_place_updates ADD CONSTRAINT duo_place_updates_change_type_check CHECK (change_type = ANY (ARRAY['opened'::text, 'closed'::text, 'temporary_closure'::text, 'announced_closure'::text, 'reopened'::text]));
ALTER TABLE personal_place_activity ADD CONSTRAINT personal_place_activity_rating_check CHECK (rating >= 1 AND rating <= 5);
ALTER TABLE place_activity ADD CONSTRAINT place_activity_rating_check CHECK (rating >= 1 AND rating <= 5);
ALTER TABLE places ADD CONSTRAINT places_image_attribution_complete CHECK (image_author IS NULL AND image_license IS NULL AND image_license_url IS NULL OR NULLIF(btrim(image_author), ''::text) IS NOT NULL AND NULLIF(btrim(image_license), ''::text) IS NOT NULL AND NULLIF(btrim(image_license_url), ''::text) IS NOT NULL);
ALTER TABLE places ADD CONSTRAINT places_level_check CHECK (level >= 1 AND level <= 5);
ALTER TABLE places ADD CONSTRAINT places_risk_check CHECK (risk::text = ANY (ARRAY['good'::character varying, 'caution'::character varying, 'avoid'::character varying]::text[]));
ALTER TABLE recommendation_feedback ADD CONSTRAINT recommendation_feedback_action_check CHECK (action::text = 'dismiss'::text);
ALTER TABLE couple_members ADD CONSTRAINT couple_members_couple_id_fkey FOREIGN KEY (couple_id) REFERENCES couples(id) ON DELETE CASCADE;
ALTER TABLE couple_members ADD CONSTRAINT couple_members_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE couples ADD CONSTRAINT couples_created_by_fkey FOREIGN KEY (created_by) REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE duo_date_plans ADD CONSTRAINT duo_date_plans_couple_id_fkey FOREIGN KEY (couple_id) REFERENCES couples(id) ON DELETE CASCADE;
ALTER TABLE duo_date_plans ADD CONSTRAINT duo_date_plans_created_by_fkey FOREIGN KEY (created_by) REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE duo_date_plans ADD CONSTRAINT duo_date_plans_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES auth.users(id) ON DELETE SET NULL;
ALTER TABLE duo_event_sources ADD CONSTRAINT duo_event_sources_city_slug_fkey FOREIGN KEY (city_slug) REFERENCES cities(slug);
ALTER TABLE duo_event_sync_runs ADD CONSTRAINT duo_event_sync_runs_city_slug_fkey FOREIGN KEY (city_slug) REFERENCES cities(slug);
ALTER TABLE duo_events ADD CONSTRAINT duo_events_city_slug_fkey FOREIGN KEY (city_slug) REFERENCES cities(slug);
ALTER TABLE duo_match_candidates ADD CONSTRAINT duo_match_candidates_place_slug_fkey FOREIGN KEY (place_slug) REFERENCES places(slug) ON DELETE CASCADE;
ALTER TABLE duo_match_candidates ADD CONSTRAINT duo_match_candidates_session_id_fkey FOREIGN KEY (session_id) REFERENCES duo_match_sessions(id) ON DELETE CASCADE;
ALTER TABLE duo_match_sessions ADD CONSTRAINT duo_match_sessions_city_slug_fkey FOREIGN KEY (city_slug) REFERENCES cities(slug);
ALTER TABLE duo_match_sessions ADD CONSTRAINT duo_match_sessions_couple_id_fkey FOREIGN KEY (couple_id) REFERENCES couples(id) ON DELETE CASCADE;
ALTER TABLE duo_match_votes ADD CONSTRAINT duo_match_votes_session_id_place_slug_fkey FOREIGN KEY (session_id, place_slug) REFERENCES duo_match_candidates(session_id, place_slug) ON DELETE CASCADE;
ALTER TABLE duo_place_updates ADD CONSTRAINT duo_place_updates_city_slug_fkey FOREIGN KEY (city_slug) REFERENCES cities(slug);
ALTER TABLE personal_place_activity ADD CONSTRAINT personal_place_activity_place_slug_fkey FOREIGN KEY (place_slug) REFERENCES places(slug) ON DELETE CASCADE;
ALTER TABLE personal_place_activity ADD CONSTRAINT personal_place_activity_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE place_activity ADD CONSTRAINT place_activity_couple_id_fkey FOREIGN KEY (couple_id) REFERENCES couples(id) ON DELETE CASCADE;
ALTER TABLE place_activity ADD CONSTRAINT place_activity_place_slug_fkey FOREIGN KEY (place_slug) REFERENCES places(slug) ON DELETE CASCADE;
ALTER TABLE place_activity ADD CONSTRAINT place_activity_updated_by_fkey FOREIGN KEY (updated_by) REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE places ADD CONSTRAINT places_city_slug_fkey FOREIGN KEY (city_slug) REFERENCES cities(slug);
ALTER TABLE recommendation_feedback ADD CONSTRAINT recommendation_feedback_place_slug_fkey FOREIGN KEY (place_slug) REFERENCES places(slug) ON DELETE CASCADE;
ALTER TABLE recommendation_feedback ADD CONSTRAINT recommendation_feedback_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
CREATE INDEX idx_couples_created_by ON public.couples USING btree (created_by);
CREATE INDEX duo_date_plans_couple_date_idx ON public.duo_date_plans USING btree (couple_id, plan_date);
CREATE INDEX duo_date_plans_updated_by_idx ON public.duo_date_plans USING btree (updated_by);
CREATE INDEX idx_duo_date_plans_created_by ON public.duo_date_plans USING btree (created_by);
CREATE INDEX duo_event_sources_city_enabled_idx ON public.duo_event_sources USING btree (city_slug, enabled);
CREATE INDEX duo_event_sync_runs_city_slug_idx ON public.duo_event_sync_runs USING btree (city_slug);
CREATE INDEX duo_events_city_starts_at_idx ON public.duo_events USING btree (city_slug, starts_at);
CREATE INDEX duo_events_starts_idx ON public.duo_events USING btree (starts_at) WHERE (status = 'scheduled'::text);
CREATE INDEX duo_match_candidates_place_slug_idx ON public.duo_match_candidates USING btree (place_slug);
CREATE INDEX duo_match_sessions_city_slug_idx ON public.duo_match_sessions USING btree (city_slug);
CREATE INDEX duo_match_sessions_couple_created_idx ON public.duo_match_sessions USING btree (couple_id, created_at DESC);
CREATE UNIQUE INDEX duo_match_sessions_one_active_per_couple_city_idx ON public.duo_match_sessions USING btree (couple_id, city_slug) WHERE (status = 'active'::text);
CREATE INDEX duo_match_votes_session_idx ON public.duo_match_votes USING btree (session_id, user_id);
CREATE INDEX duo_place_updates_city_reported_on_idx ON public.duo_place_updates USING btree (city_slug, reported_on DESC);
CREATE INDEX personal_place_activity_place_slug_idx ON public.personal_place_activity USING btree (place_slug);
CREATE INDEX personal_place_activity_user_updated_idx ON public.personal_place_activity USING btree (user_id, updated_at DESC);
CREATE INDEX idx_place_activity_updated_by ON public.place_activity USING btree (updated_by);
CREATE INDEX place_activity_couple_idx ON public.place_activity USING btree (couple_id);
CREATE INDEX place_activity_place_slug_idx ON public.place_activity USING btree (place_slug);
CREATE INDEX places_category_idx ON public.places USING btree (category);
CREATE INDEX places_city_active_category_idx ON public.places USING btree (city_slug, is_active, category);
CREATE INDEX places_city_coordinates_idx ON public.places USING btree (city_slug) WHERE ((latitude IS NOT NULL) AND (longitude IS NOT NULL));
CREATE INDEX places_name_idx ON public.places USING btree (name);
CREATE INDEX recommendation_feedback_place_slug_idx ON public.recommendation_feedback USING btree (place_slug);
CREATE INDEX recommendation_feedback_user_id_idx ON public.recommendation_feedback USING btree (user_id);

CREATE OR REPLACE FUNCTION private.create_couple(couple_name text DEFAULT 'Наша пара'::text)
 RETURNS TABLE(id uuid, name text, invite_code text)
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare new_id uuid; new_code text;
begin
  if auth.uid() is null then raise exception 'Authentication required'; end if;
  if exists (select 1 from public.couple_members where user_id = auth.uid()) then
    raise exception 'User already belongs to a couple';
  end if;
  insert into public.couples(name,created_by)
  values (coalesce(nullif(trim(couple_name),''),'Наша пара'),auth.uid())
  returning couples.id,couples.invite_code into new_id,new_code;
  insert into public.couple_members(couple_id,user_id,role)
  values (new_id,auth.uid(),'owner');
  return query select c.id,c.name,c.invite_code from public.couples c where c.id=new_id;
end;
$function$;


CREATE OR REPLACE FUNCTION private.is_couple_member(target_couple uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  select exists (
    select 1 from public.couple_members
    where couple_id = target_couple and user_id = (select auth.uid())
  );
$function$;


CREATE OR REPLACE FUNCTION private.join_couple(code text)
 RETURNS TABLE(id uuid, name text, invite_code text)
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  target public.couples%rowtype;
BEGIN
  IF auth.uid() IS NULL THEN
    RAISE EXCEPTION 'Authentication required';
  END IF;

  SELECT c.* INTO target
  FROM public.couples AS c
  WHERE c.invite_code = upper(trim(code))
  FOR UPDATE OF c;

  IF target.id IS NULL THEN
    RAISE EXCEPTION 'Неверный код приглашения';
  END IF;

  IF EXISTS (
    SELECT 1 FROM public.couple_members AS cm
    WHERE cm.user_id = auth.uid() AND cm.couple_id <> target.id
  ) THEN
    RAISE EXCEPTION 'User already belongs to another couple';
  END IF;

  IF (
    SELECT count(*) FROM public.couple_members AS cm WHERE cm.couple_id = target.id
  ) >= 2 AND NOT EXISTS (
    SELECT 1 FROM public.couple_members AS cm
    WHERE cm.couple_id = target.id AND cm.user_id = auth.uid()
  ) THEN
    RAISE EXCEPTION 'В паре уже два участника';
  END IF;

  BEGIN
    INSERT INTO public.couple_members(couple_id, user_id, role)
    VALUES (target.id, auth.uid(), 'member')
    ON CONFLICT (couple_id, user_id) DO NOTHING;
  EXCEPTION WHEN unique_violation THEN
    RAISE EXCEPTION 'User already belongs to another couple';
  END;

  RETURN QUERY
  SELECT c.id, c.name, c.invite_code
  FROM public.couples AS c
  WHERE c.id = target.id;
END;
$function$;


CREATE OR REPLACE FUNCTION private.set_couple_member_preferences(target_couple uuid, target_preferences jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
    requesting_user uuid := (SELECT auth.uid());
BEGIN
    IF requesting_user IS NULL THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE = '42501';
    END IF;

    IF jsonb_typeof(target_preferences) IS DISTINCT FROM 'object' THEN
        RAISE EXCEPTION 'Invalid preference payload' USING ERRCODE = '22023';
    END IF;

    IF jsonb_typeof(target_preferences -> 'interests') IS DISTINCT FROM 'array'
       OR jsonb_typeof(target_preferences -> 'avoid') IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'Invalid preference payload' USING ERRCODE = '22023';
    END IF;

    IF jsonb_array_length(target_preferences -> 'interests') > 7
       OR jsonb_array_length(target_preferences -> 'avoid') > 4
       OR target_preferences - ARRAY['interests', 'avoid'] <> '{}'::jsonb THEN
        RAISE EXCEPTION 'Invalid preference payload' USING ERRCODE = '22023';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM public.couple_members
        WHERE couple_id = target_couple
          AND user_id = requesting_user
    ) THEN
        RAISE EXCEPTION 'User is not a member of this couple' USING ERRCODE = '42501';
    END IF;

    UPDATE public.couples
    SET preferences = jsonb_set(
        COALESCE(preferences, '{"members": {}}'::jsonb),
        ARRAY['members', requesting_user::text],
        target_preferences,
        true
    )
    WHERE id = target_couple;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Couple not found' USING ERRCODE = 'P0002';
    END IF;

    RETURN target_preferences;
END;
$function$;


REVOKE ALL ON FUNCTION private.create_couple(text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION private.create_couple(text) TO authenticated, service_role;
REVOKE ALL ON FUNCTION private.join_couple(text) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION private.join_couple(text) TO authenticated, service_role;
REVOKE ALL ON FUNCTION private.is_couple_member(uuid) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION private.is_couple_member(uuid) TO authenticated, service_role;
REVOKE ALL ON FUNCTION private.set_couple_member_preferences(uuid,jsonb) FROM PUBLIC, anon, service_role;
GRANT EXECUTE ON FUNCTION private.set_couple_member_preferences(uuid,jsonb) TO authenticated;

ALTER TABLE public.cities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.couple_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.couples ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_date_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_event_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_event_sync_config ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_event_sync_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_match_candidates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_match_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_match_votes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duo_place_updates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.personal_place_activity ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.place_activity ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.places ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recommendation_feedback ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public can read active cities" ON public.cities AS permissive FOR SELECT TO anon, authenticated USING ((is_active IS TRUE));
CREATE POLICY "members can read memberships" ON public.couple_members AS permissive FOR SELECT TO authenticated USING (private.is_couple_member(couple_id));
CREATE POLICY "users can leave memberships" ON public.couple_members AS permissive FOR DELETE TO authenticated USING ((user_id = ( SELECT auth.uid() AS uid)));
CREATE POLICY "authenticated users can create couples" ON public.couples AS permissive FOR INSERT TO authenticated WITH CHECK ((created_by = ( SELECT auth.uid() AS uid)));
CREATE POLICY "members can read their couples" ON public.couples AS permissive FOR SELECT TO authenticated USING (private.is_couple_member(id));
CREATE POLICY "owners can update couples" ON public.couples AS permissive FOR UPDATE TO authenticated USING ((EXISTS ( SELECT 1
   FROM couple_members m
  WHERE ((m.couple_id = couples.id) AND (m.user_id = ( SELECT auth.uid() AS uid)) AND (m.role = 'owner'::text))))) WITH CHECK (private.is_couple_member(id));
CREATE POLICY "Couple members can create date plans" ON public.duo_date_plans AS permissive FOR INSERT TO authenticated WITH CHECK ((private.is_couple_member(couple_id) AND (created_by = ( SELECT auth.uid() AS uid)) AND (updated_by = ( SELECT auth.uid() AS uid))));
CREATE POLICY "Couple members can delete date plans" ON public.duo_date_plans AS permissive FOR DELETE TO authenticated USING (private.is_couple_member(couple_id));
CREATE POLICY "Couple members can read date plans" ON public.duo_date_plans AS permissive FOR SELECT TO authenticated USING (private.is_couple_member(couple_id));
CREATE POLICY "Couple members can update date plans" ON public.duo_date_plans AS permissive FOR UPDATE TO authenticated USING (private.is_couple_member(couple_id)) WITH CHECK ((private.is_couple_member(couple_id) AND (updated_by = ( SELECT auth.uid() AS uid))));
CREATE POLICY "Public can read scheduled Minsk events" ON public.duo_events AS permissive FOR SELECT TO anon, authenticated USING (((status = 'scheduled'::text) AND ((ends_at IS NULL) OR (ends_at >= now()))));
CREATE POLICY duo_match_candidates_backend_access ON public.duo_match_candidates AS permissive FOR ALL TO duo_match_backend USING ((EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_candidates.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid)))))) WITH CHECK ((EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_candidates.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid))))));
CREATE POLICY duo_match_sessions_backend_access ON public.duo_match_sessions AS permissive FOR ALL TO duo_match_backend USING ((EXISTS ( SELECT 1
   FROM couple_members cm
  WHERE ((cm.couple_id = duo_match_sessions.couple_id) AND (cm.user_id = ( SELECT auth.uid() AS uid)))))) WITH CHECK ((EXISTS ( SELECT 1
   FROM couple_members cm
  WHERE ((cm.couple_id = duo_match_sessions.couple_id) AND (cm.user_id = ( SELECT auth.uid() AS uid))))));
CREATE POLICY duo_match_sessions_member_read ON public.duo_match_sessions AS permissive FOR SELECT TO authenticated USING ((EXISTS ( SELECT 1
   FROM couple_members cm
  WHERE ((cm.couple_id = duo_match_sessions.couple_id) AND (cm.user_id = ( SELECT auth.uid() AS uid))))));
CREATE POLICY duo_match_votes_backend_delete ON public.duo_match_votes AS permissive FOR DELETE TO duo_match_backend USING (((user_id = ( SELECT auth.uid() AS uid)) AND (EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_votes.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid)))))));
CREATE POLICY duo_match_votes_backend_insert ON public.duo_match_votes AS permissive FOR INSERT TO duo_match_backend WITH CHECK (((user_id = ( SELECT auth.uid() AS uid)) AND (EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_votes.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid)))))));
CREATE POLICY duo_match_votes_backend_read ON public.duo_match_votes AS permissive FOR SELECT TO duo_match_backend USING ((EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_votes.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid))))));
CREATE POLICY duo_match_votes_backend_update ON public.duo_match_votes AS permissive FOR UPDATE TO duo_match_backend USING (((user_id = ( SELECT auth.uid() AS uid)) AND (EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_votes.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid))))))) WITH CHECK (((user_id = ( SELECT auth.uid() AS uid)) AND (EXISTS ( SELECT 1
   FROM (duo_match_sessions s
     JOIN couple_members cm ON ((cm.couple_id = s.couple_id)))
  WHERE ((s.id = duo_match_votes.session_id) AND (cm.user_id = ( SELECT auth.uid() AS uid)))))));
CREATE POLICY "Public can read place updates" ON public.duo_place_updates AS permissive FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY "Users manage their own personal place activity" ON public.personal_place_activity AS permissive FOR ALL TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id)) WITH CHECK ((( SELECT auth.uid() AS uid) = user_id));
CREATE POLICY "couple members manage activity" ON public.place_activity AS permissive FOR ALL TO authenticated USING (private.is_couple_member(couple_id)) WITH CHECK ((private.is_couple_member(couple_id) AND (updated_by = ( SELECT auth.uid() AS uid))));
CREATE POLICY places_public_read ON public.places AS permissive FOR SELECT TO anon, authenticated USING ((is_active IS TRUE));
CREATE POLICY recommendation_feedback_delete_own ON public.recommendation_feedback AS permissive FOR DELETE TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));
CREATE POLICY recommendation_feedback_insert_own ON public.recommendation_feedback AS permissive FOR INSERT TO authenticated WITH CHECK ((( SELECT auth.uid() AS uid) = user_id));
CREATE POLICY recommendation_feedback_select_own ON public.recommendation_feedback AS permissive FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

GRANT SELECT ON TABLE public.cities TO anon;
GRANT SELECT ON TABLE public.duo_events TO anon;
GRANT SELECT ON TABLE public.duo_place_updates TO anon;
GRANT SELECT ON TABLE public.places TO anon;
GRANT SELECT ON TABLE public.cities TO authenticated;
GRANT DELETE ON TABLE public.couple_members TO authenticated;
GRANT SELECT ON TABLE public.couple_members TO authenticated;
GRANT SELECT ON TABLE public.couples TO authenticated;
GRANT DELETE ON TABLE public.duo_date_plans TO authenticated;
GRANT INSERT ON TABLE public.duo_date_plans TO authenticated;
GRANT SELECT ON TABLE public.duo_date_plans TO authenticated;
GRANT UPDATE ON TABLE public.duo_date_plans TO authenticated;
GRANT SELECT ON TABLE public.duo_events TO authenticated;
GRANT SELECT ON TABLE public.duo_match_sessions TO authenticated;
GRANT SELECT ON TABLE public.duo_place_updates TO authenticated;
GRANT DELETE ON TABLE public.personal_place_activity TO authenticated;
GRANT INSERT ON TABLE public.personal_place_activity TO authenticated;
GRANT SELECT ON TABLE public.personal_place_activity TO authenticated;
GRANT UPDATE ON TABLE public.personal_place_activity TO authenticated;
GRANT DELETE ON TABLE public.place_activity TO authenticated;
GRANT INSERT ON TABLE public.place_activity TO authenticated;
GRANT SELECT ON TABLE public.place_activity TO authenticated;
GRANT UPDATE ON TABLE public.place_activity TO authenticated;
GRANT SELECT ON TABLE public.places TO authenticated;
GRANT DELETE ON TABLE public.recommendation_feedback TO authenticated;
GRANT INSERT ON TABLE public.recommendation_feedback TO authenticated;
GRANT SELECT ON TABLE public.recommendation_feedback TO authenticated;
GRANT DELETE ON TABLE public.duo_match_candidates TO duo_match_backend;
GRANT INSERT ON TABLE public.duo_match_candidates TO duo_match_backend;
GRANT SELECT ON TABLE public.duo_match_candidates TO duo_match_backend;
GRANT UPDATE ON TABLE public.duo_match_candidates TO duo_match_backend;
GRANT DELETE ON TABLE public.duo_match_sessions TO duo_match_backend;
GRANT INSERT ON TABLE public.duo_match_sessions TO duo_match_backend;
GRANT SELECT ON TABLE public.duo_match_sessions TO duo_match_backend;
GRANT UPDATE ON TABLE public.duo_match_sessions TO duo_match_backend;
GRANT DELETE ON TABLE public.duo_match_votes TO duo_match_backend;
GRANT INSERT ON TABLE public.duo_match_votes TO duo_match_backend;
GRANT SELECT ON TABLE public.duo_match_votes TO duo_match_backend;
GRANT UPDATE ON TABLE public.duo_match_votes TO duo_match_backend;
GRANT DELETE ON TABLE public.cities TO service_role;
GRANT INSERT ON TABLE public.cities TO service_role;
GRANT REFERENCES ON TABLE public.cities TO service_role;
GRANT SELECT ON TABLE public.cities TO service_role;
GRANT TRIGGER ON TABLE public.cities TO service_role;
GRANT TRUNCATE ON TABLE public.cities TO service_role;
GRANT UPDATE ON TABLE public.cities TO service_role;
GRANT DELETE ON TABLE public.couple_members TO service_role;
GRANT INSERT ON TABLE public.couple_members TO service_role;
GRANT REFERENCES ON TABLE public.couple_members TO service_role;
GRANT SELECT ON TABLE public.couple_members TO service_role;
GRANT TRIGGER ON TABLE public.couple_members TO service_role;
GRANT TRUNCATE ON TABLE public.couple_members TO service_role;
GRANT UPDATE ON TABLE public.couple_members TO service_role;
GRANT DELETE ON TABLE public.couples TO service_role;
GRANT INSERT ON TABLE public.couples TO service_role;
GRANT REFERENCES ON TABLE public.couples TO service_role;
GRANT SELECT ON TABLE public.couples TO service_role;
GRANT TRIGGER ON TABLE public.couples TO service_role;
GRANT TRUNCATE ON TABLE public.couples TO service_role;
GRANT UPDATE ON TABLE public.couples TO service_role;
GRANT DELETE ON TABLE public.duo_date_plans TO service_role;
GRANT INSERT ON TABLE public.duo_date_plans TO service_role;
GRANT REFERENCES ON TABLE public.duo_date_plans TO service_role;
GRANT SELECT ON TABLE public.duo_date_plans TO service_role;
GRANT TRIGGER ON TABLE public.duo_date_plans TO service_role;
GRANT TRUNCATE ON TABLE public.duo_date_plans TO service_role;
GRANT UPDATE ON TABLE public.duo_date_plans TO service_role;
GRANT DELETE ON TABLE public.duo_event_sources TO service_role;
GRANT INSERT ON TABLE public.duo_event_sources TO service_role;
GRANT REFERENCES ON TABLE public.duo_event_sources TO service_role;
GRANT SELECT ON TABLE public.duo_event_sources TO service_role;
GRANT TRIGGER ON TABLE public.duo_event_sources TO service_role;
GRANT TRUNCATE ON TABLE public.duo_event_sources TO service_role;
GRANT UPDATE ON TABLE public.duo_event_sources TO service_role;
GRANT DELETE ON TABLE public.duo_event_sync_config TO service_role;
GRANT INSERT ON TABLE public.duo_event_sync_config TO service_role;
GRANT REFERENCES ON TABLE public.duo_event_sync_config TO service_role;
GRANT SELECT ON TABLE public.duo_event_sync_config TO service_role;
GRANT TRIGGER ON TABLE public.duo_event_sync_config TO service_role;
GRANT TRUNCATE ON TABLE public.duo_event_sync_config TO service_role;
GRANT UPDATE ON TABLE public.duo_event_sync_config TO service_role;
GRANT DELETE ON TABLE public.duo_event_sync_runs TO service_role;
GRANT INSERT ON TABLE public.duo_event_sync_runs TO service_role;
GRANT REFERENCES ON TABLE public.duo_event_sync_runs TO service_role;
GRANT SELECT ON TABLE public.duo_event_sync_runs TO service_role;
GRANT TRIGGER ON TABLE public.duo_event_sync_runs TO service_role;
GRANT TRUNCATE ON TABLE public.duo_event_sync_runs TO service_role;
GRANT UPDATE ON TABLE public.duo_event_sync_runs TO service_role;
GRANT DELETE ON TABLE public.duo_events TO service_role;
GRANT INSERT ON TABLE public.duo_events TO service_role;
GRANT REFERENCES ON TABLE public.duo_events TO service_role;
GRANT SELECT ON TABLE public.duo_events TO service_role;
GRANT TRIGGER ON TABLE public.duo_events TO service_role;
GRANT TRUNCATE ON TABLE public.duo_events TO service_role;
GRANT UPDATE ON TABLE public.duo_events TO service_role;
GRANT DELETE ON TABLE public.duo_match_candidates TO service_role;
GRANT INSERT ON TABLE public.duo_match_candidates TO service_role;
GRANT REFERENCES ON TABLE public.duo_match_candidates TO service_role;
GRANT SELECT ON TABLE public.duo_match_candidates TO service_role;
GRANT TRIGGER ON TABLE public.duo_match_candidates TO service_role;
GRANT TRUNCATE ON TABLE public.duo_match_candidates TO service_role;
GRANT UPDATE ON TABLE public.duo_match_candidates TO service_role;
GRANT DELETE ON TABLE public.duo_match_sessions TO service_role;
GRANT INSERT ON TABLE public.duo_match_sessions TO service_role;
GRANT REFERENCES ON TABLE public.duo_match_sessions TO service_role;
GRANT SELECT ON TABLE public.duo_match_sessions TO service_role;
GRANT TRIGGER ON TABLE public.duo_match_sessions TO service_role;
GRANT TRUNCATE ON TABLE public.duo_match_sessions TO service_role;
GRANT UPDATE ON TABLE public.duo_match_sessions TO service_role;
GRANT DELETE ON TABLE public.duo_match_votes TO service_role;
GRANT INSERT ON TABLE public.duo_match_votes TO service_role;
GRANT REFERENCES ON TABLE public.duo_match_votes TO service_role;
GRANT SELECT ON TABLE public.duo_match_votes TO service_role;
GRANT TRIGGER ON TABLE public.duo_match_votes TO service_role;
GRANT TRUNCATE ON TABLE public.duo_match_votes TO service_role;
GRANT UPDATE ON TABLE public.duo_match_votes TO service_role;
GRANT DELETE ON TABLE public.duo_place_updates TO service_role;
GRANT INSERT ON TABLE public.duo_place_updates TO service_role;
GRANT REFERENCES ON TABLE public.duo_place_updates TO service_role;
GRANT SELECT ON TABLE public.duo_place_updates TO service_role;
GRANT TRIGGER ON TABLE public.duo_place_updates TO service_role;
GRANT TRUNCATE ON TABLE public.duo_place_updates TO service_role;
GRANT UPDATE ON TABLE public.duo_place_updates TO service_role;
GRANT DELETE ON TABLE public.personal_place_activity TO service_role;
GRANT INSERT ON TABLE public.personal_place_activity TO service_role;
GRANT REFERENCES ON TABLE public.personal_place_activity TO service_role;
GRANT SELECT ON TABLE public.personal_place_activity TO service_role;
GRANT TRIGGER ON TABLE public.personal_place_activity TO service_role;
GRANT TRUNCATE ON TABLE public.personal_place_activity TO service_role;
GRANT UPDATE ON TABLE public.personal_place_activity TO service_role;
GRANT DELETE ON TABLE public.place_activity TO service_role;
GRANT INSERT ON TABLE public.place_activity TO service_role;
GRANT REFERENCES ON TABLE public.place_activity TO service_role;
GRANT SELECT ON TABLE public.place_activity TO service_role;
GRANT TRIGGER ON TABLE public.place_activity TO service_role;
GRANT TRUNCATE ON TABLE public.place_activity TO service_role;
GRANT UPDATE ON TABLE public.place_activity TO service_role;
GRANT DELETE ON TABLE public.places TO service_role;
GRANT INSERT ON TABLE public.places TO service_role;
GRANT REFERENCES ON TABLE public.places TO service_role;
GRANT SELECT ON TABLE public.places TO service_role;
GRANT TRIGGER ON TABLE public.places TO service_role;
GRANT TRUNCATE ON TABLE public.places TO service_role;
GRANT UPDATE ON TABLE public.places TO service_role;
GRANT DELETE ON TABLE public.recommendation_feedback TO service_role;
GRANT INSERT ON TABLE public.recommendation_feedback TO service_role;
GRANT REFERENCES ON TABLE public.recommendation_feedback TO service_role;
GRANT SELECT ON TABLE public.recommendation_feedback TO service_role;
GRANT TRIGGER ON TABLE public.recommendation_feedback TO service_role;
GRANT TRUNCATE ON TABLE public.recommendation_feedback TO service_role;
GRANT UPDATE ON TABLE public.recommendation_feedback TO service_role;

GRANT USAGE, SELECT, UPDATE ON SEQUENCE public.duo_event_sync_runs_id_seq TO service_role;

INSERT INTO public.cities (
  slug,name,country_code,country_name,timezone,currency_code,default_language,
  is_active,name_localized,country_name_localized
) VALUES (
  'minsk','Minsk','BY','Belarus','Europe/Minsk','BYN','ru',true,'Минск','Беларусь'
);

INSERT INTO public.places (slug,name,category)
VALUES ('rls-fixture-place','RLS fixture place','test');

COMMIT;

[executed on device: MacBook-Air-Urij.local (2a242882-f416-437f-8140-4f0d167a2840)]