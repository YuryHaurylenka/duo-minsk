-- Add the Minsk cinema schedule to the existing trusted event-ingestion pipeline.
-- The Edge Function parses only structured JSON-LD events; no guessed showtimes are inserted.
INSERT INTO public.duo_event_sources
  (source_key, source_name, source_url, city_slug, enabled)
VALUES
  ('hubl-cinema', 'Hubl — киноафиша Минска', 'https://hubl.by/minsk/kino', 'minsk', true)
ON CONFLICT (source_key) DO UPDATE
SET source_name = EXCLUDED.source_name,
    source_url = EXCLUDED.source_url,
    city_slug = EXCLUDED.city_slug,
    enabled = EXCLUDED.enabled;
