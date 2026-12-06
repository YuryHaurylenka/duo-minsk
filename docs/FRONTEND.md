# DUO frontend

The production interface is a React 19 single-page app built with Vite.

## Stack

- React 19 + Vite
- Framer Motion for page transitions; CSS-first microinteractions for the visual system
- Recharts for couple analytics
- Lucide icons
- Supabase Auth and Realtime
- Existing FastAPI endpoints under `/api`

## Local development

1. Install Node.js 20.19+ (or 22.12+).
2. From the repository root run `npm ci`.
3. Start the API in a separate terminal using the existing Python setup.
4. Run `npm run dev` and open the local Vite address.

Vite proxies `/api` requests to `http://127.0.0.1:8000`. The dev server binds to loopback only.

## Production

Vercel keeps the FastAPI framework for API functions and runs `npm ci && npm run build` before deployment. Vite writes the SPA entry point and hashed static assets to `public/`; the existing Python API remains in `main.py` and `backend/`.

Before each build, scripts/clean-generated-assets.js validates every entry in public/assets/ against the Vite hashed-output naming contract and fails closed if an unknown or hand-maintained file is present. For local builds it deletes only validated generated bundles plus the generated public/index.html; it never recursively deletes the assets directory. On Vercel (VERCEL=1), it validates the same allowlist but preserves existing hashed bundles and index.html during the build. Vercel's builder may package files from the original source snapshot after the build command; deleting a tracked bundle during that phase caused an ENOENT Preview failure. Vite overwrites index.html and emits the current hashed bundles. Older validated bundles can therefore remain unreferenced in the Vercel artifact; the verifier reports them as unreferenced and does not claim they return HTTP 404. Hand-maintained files stay outside public/assets/ (for example duo-features.js, minsk-auth.js, and favicon.ico at the public root). Vite keeps emptyOutDir: false because public/ also contains those non-generated root files. Unit tests cover local cleanup, VERCEL=1 preservation, and fail-closed behavior.

## Continuous integration

Every push to `main` and every pull request (including PRs targeting non-main feature branches) runs three independent checks:

- **Backend tests:** install the pinned Python dependencies and run the Pytest suite.
- **Frontend production build:** install the lockfile-exact npm dependencies with `npm ci`, run `npm audit --omit=dev`, execute frontend unit tests, and run `npm run build`.
- **Browser smoke tests:** install Chromium and exercise the main discovery flows, photo attribution and honest image fallbacks with Playwright.

The backend CI job starts an ephemeral PostgreSQL 17 service and sets `DUO_RLS_TEST_DATABASE_URL` to that job-local database for the RLS integration script. This is not a repository secret and must never point to Primary/Production. The frontend build and browser smoke jobs do not need production credentials.

## Visual system (2026)

The current art direction uses warm paper, deep forest navigation, a vermilion accent, Manrope interface typography and DM Serif Display editorial headlines. Motion is CSS-first and respects reduced-motion preferences. See [the redesign brief](PRODUCT_REDESIGN_SPEC.md).

## Current interface areas

- Discovery: curated categories, city updates, events and place cards
- Date planner: date, mood, couple budget and event-aware suggestions
- Saved places: search, categories and favorites
- Couple analytics: favorites, visits, ratings and category preferences
- Couple space: invite code, shared plans and visit history
- Account: Supabase email/password registration, login and logout

## Data integrity notes

- City choices come only from active rows returned by `GET /api/cities`.
- Favorites, visits and ratings use canonical `place_slug` keys.
- Guest activity is stored locally and can be merged into a couple after sign-in.
- Couple activity and plans are loaded through authenticated FastAPI endpoints and refreshed with Supabase Realtime.
- Analytics are derived from saved activity. They are not synthetic sample metrics.
- Current place-card photos are category-level editorial imagery unless a place provides its own `image_url`; they should not be presented as verified venue photographs.

## Quality checks (historical snapshot: 2026-11-27)

> The metrics below describe the repository/Preview state on that date. They are historical evidence, not current branch or Production status. See PROJECT_STATUS.md and the dated agent-run report for current local/GitHub evidence.

- Historical GitHub Actions validation: 99 backend tests passed; frontend unit tests and production build passed; Chromium browser smoke tests passed.
- Historical production dependency audit reported 0 vulnerabilities.
- Live preview smoke checks returned HTTP 200 for health, database readiness, cities, places, events, updates, and the SPA entry point.
- Live catalog: 182 active places, 60 scheduled events (59 upcoming and 1 currently running), and 7 city updates.
- Catalog integrity: no empty descriptions or addresses, no missing place source URLs, no duplicate normalized active names, and no out-of-range coordinates. One active place still has no verified coordinates; it is intentionally not assigned an estimate.
- Pricing and official-site coverage remain editorial work: 157 places have no numeric cost and 116 have no website URL; 66 have an official website URL. Unknown values are labelled as needing confirmation rather than fabricated.
- Photo integrity: all 18 active venue photos have a stored source, author, license label, and license URL. Other places use the labelled category placeholder instead of unrelated stock photography.
- The API filters events by their end time. A maintenance pass also moved 12 already-ended Hubl sessions out of the `scheduled` state; they are no longer counted as upcoming.

### Dependency audit (2026-12-06)

A fresh local dependency audit on 2026-12-06 reported **zero vulnerabilities** in both the full dependency tree and the production-only dependency set (`npm audit --json` and `npm audit --omit=dev --json`). This is evidence for the current lockfile only; CI must repeat the audit against the exact PR head SHA. The Vite development server is bound to loopback (`127.0.0.1`) and should not be exposed to untrusted networks.

### Supavisor / Psycopg transaction-pooler fix

Production browser testing exposed intermittent HTTP 500 responses from database-backed endpoints. Vercel runtime logs showed Psycopg configured with prepare_threshold=0, causing immediate server-side prepared statements, followed by DuplicatePreparedStatement and InvalidSqlStatementName when Supavisor transaction mode reassigned backend sessions. The SQLAlchemy engine now passes prepare_threshold=None, which disables Psycopg prepared statements as required by Supavisor transaction mode. A regression test protects this setting. This follows the current [Supabase guidance for Psycopg](https://supabase.com/kb/troubleshooting/disabling-prepared-statements-qL8lEL) and [Psycopg connection documentation](https://www.psycopg.org/psycopg3/docs/advanced/prepare.html).

## Build artifact hygiene gate

Vite currently writes its generated client to repository-root public/; that output is served directly, including /assets/. Local builds validate the hashed-output allowlist, fail closed on unknown files, remove only recognized generated bundles, and verify every emitted src/href reference beginning with /assets/ exists while preserving required root static files. Vercel builds (VERCEL=1) validate and preserve source-snapshot bundles so Vercel's packaging step does not hit ENOENT; the current HTML still points only at the newly emitted bundles. The verifier reports older validated files as unreferenced, not as confirmed HTTP 404. Unit tests cover local cleanup, environment-driven Vercel preservation and fail-closed behavior. Local build/unit/E2E evidence is recorded in PROJECT_STATUS; a fresh Preview for the fix and deployed stale-URL 404 behavior remain open release gates. Generated output is a deployment artifact in the current Vercel/FastAPI topology, not application source.