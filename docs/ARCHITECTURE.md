# DUO architecture

## Production topology
- Vercel serves the static client from public/ and the FastAPI application from main.py.
- FastAPI is deployed in fra1 (Frankfurt).
- PostgreSQL remains in Supabase Frankfurt.
- Supabase Auth provides identity; FastAPI validates JWTs using the project's JWKS endpoint.
- Runtime DB access uses the dedicated duo_api login with NOINHERIT and NOBYPASSRLS.
- The API switches transaction-locally to `anon` for public endpoints and to `authenticated` after JWT validation for normal private endpoints, setting Supabase request claims so RLS applies. Match endpoints switch to the dedicated non-login `duo_match_backend` role, which does not bypass RLS.
- Public discovery is city-scoped through `cities.slug`; places, events, updates, event sources and sync runs carry `city_slug`. Only active cities are returned by `/api/cities`.
- Couple activity is keyed by `place_slug` rather than venue name, preventing same-name collisions when more cities are added.
- Couple SECURITY DEFINER functions live in the non-exposed `private` schema; FastAPI calls them only after JWT verification. They are not exposed as PostgREST RPC endpoints.
- Public API roles have least-privilege grants: read-only public catalog access, no access to event-sync control tables, and no TRUNCATE/REFERENCES/TRIGGER privileges. Future objects created by postgres receive no broad API-role grants by default.
- The Supabase publishable key is used only by the browser Auth SDK; it is not a secret.
- The existing Supabase Edge Function continues to refresh the event catalog on its scheduled cadence.

## Data boundaries
- Public: active places, scheduled events, editorial city updates.
- Couple-private: memberships, shared activity, saved date plans.
- Match-private: sessions, candidates and votes are accessed by FastAPI through `duo_match_backend`; browser clients receive only couple-scoped session metadata for Realtime and cannot query raw votes.
- Private backend credentials: PostgreSQL login password and Supabase service-role material (not present in the browser or repository).

## Runtime routes
- GET /api/health (liveness), GET /api/health/ready (database readiness)
- GET /api/cities
- GET /api/places, GET /api/places/{slug}
- GET /api/events, GET /api/updates
- Cinema ingestion: Hubl movie screenings are stored as individual timed venue events; the discovery UI groups matching movie titles into one card with a list of cinema locations and showtimes. Calendar and planner keep the individual screening records.
- Authenticated: /api/me, /api/couples, /api/couples/join, /api/activity, /api/plans

## Deployment
- main.py is the Vercel FastAPI entry point.
- Root requirements.txt pins Python dependencies.
- .python-version pins the deployment runtime to Python 3.12.
- Vercel environment variables must never be committed.
- Database migrations are applied by a trusted operator connection; runtime uses the restricted pooler login.

## Operational risks
- Vercel Hobby has limits and is not an assumption for high-traffic scale. Revisit hosting, background jobs and observability after real usage.
- Event ingestion currently relies on a small set of Minsk sources and structured event metadata. A missing structured feed can reduce coverage.
- City openings/closures are editorially curated; they are not yet fully automated.
- Couple realtime uses Supabase Realtime; SQL-level two-user RLS isolation is verified, but browser-level realtime behavior still needs two real accounts before calling the feature fully production-verified.
- Event ingestion resolves each source to active city metadata and stores city-scoped events. Minsk is the only active city until another catalog and event feed pass the data-quality gate.
- See docs/SECURITY.md for database role boundaries, dated historical live-security observations, and the transaction-scoped RLS integration test.

## Architecture decision: modular monorepo (2026-12-06)

**Decision:** Keep the frontend and backend in this Git repository as separate application roots (`frontend/` and `backend/`). Keep the current single Vercel project and same-origin `/api` routing. Do not create separate Git repositories now. Independent deployment may be introduced later when ownership or release needs justify it, while retaining the monorepo.

**Evidence:** The frontend calls relative `/api` URLs and Vite proxies `/api` locally. Vite builds into repository-root `public/`; FastAPI mounts assets from that directory; `vercel.json` keeps API/assets outside its SPA rewrite. The root `main.py` is a Vercel shim for `backend/app/main.py`. CI already checks frontend, backend, and browser smoke from one checkout. These relationships mean deployment and build packaging are currently coupled.

**Required gates before considering repository split or separate release cadence:**

- Modularize the 777-line `backend/app/main.py` into app composition, routers, schemas, and service boundaries while preserving the root Vercel entrypoint and behavior.
- Modularize the 556-line `frontend/src/main.jsx` into focused route, component, and state modules while preserving same-origin behavior.
- Export a deterministic OpenAPI snapshot and validate it in CI. Generate or validate frontend types/client against that snapshot; review contract changes and reject unintentional breaking changes.
- Prove each app root can build and test independently from a clean checkout, with explicit artifact ownership and no stale generated assets.
- Only then evaluate separate Vercel projects if independent deployment is operationally needed. Keep same-origin routing via a controlled proxy/API origin and verify auth redirects, CORS, previews, and rollback before switching.
- Separate Git repositories only when independent contracts, ownership/access control, and release cadence justify the added versioning/coordination burden.

This decision records target architecture, not completed modularization or an authorization to change Vercel configuration or deploy.
