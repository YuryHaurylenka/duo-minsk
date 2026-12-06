# DUO — project status and handover

_Last reviewed: 6 December 2026_

This is the plain-language handover for the current DUO work. It separates what exists in the repository from what has actually been verified. A feature is not considered finished merely because its screen or endpoint exists.

## Repository and verification state — 6 December 2026

- Current checkout: branch `agents/p0-route-reliability`, HEAD `851e15a` (`test: cover catalog and account retry recovery`); local branch is 3 commits ahead of the remote feature ref. Six documentation/report files remain modified after the latest commit.
- GitHub public API snapshot refreshed at **2026-12-06 15:22 +0300**: remote `agents/p0-route-reliability` still points to base SHA `5777879`; local HEAD `851e15a` is three commits ahead and has not been pushed. No PR exists for local HEAD, and there is no CI run or Preview tied to it.
- Current open PR snapshot: #70 (cinema schedule, open), #71 (Auth redirects, open), #74 (cinema whitespace follow-up, draft and based on #70's branch). PRs #72 and #73 are merged. These are existing repository PRs, not PRs created by the current local agent run.
- Latest GitHub Actions run in the fetched snapshot: #47586734351 passed on `main` SHA `5777879`. This is a different SHA and does not verify local HEAD `bdb1512`.
- Current working-tree verification: Backend full pytest suite — **172 passed** (reused local test venv with placeholder DB/Supabase settings); `npm run test:unit` — **24 passed**; `npm run build` — passed; full Playwright browser suite — **41 passed**; `npm audit` and `npm audit --omit=dev` — **0 vulnerabilities**. Build cleanup/output verification covers 7 emitted HTML src/href asset references and preserves the three hand-maintained root public files. These are local results, not GitHub CI.
- The repository CI workflow currently starts ephemeral PostgreSQL 17 for its RLS integration job. This is not a hosted/Primary DB check and does not prove hosted Supabase Auth flows. A fresh successful CI run for current HEAD is not evidenced.
- No Primary DB writes/migrations, secret changes, production settings, merge, or deployment were performed. A read-only GitHub public API snapshot was fetched; no remote GitHub refs, PRs, checks, Vercel settings, or deployments were changed.
- Remaining external verification includes real Supabase confirmation/recovery/refresh/logout and two-account isolation using dedicated test accounts; hosted schema/RLS review and current release controls remain separate evidence requirements.

## Latest P0 implementation — 6 December 2026

- Backend agent fixed P0.2: PlanUpdate.expected_updated_at now rejects timezone-naive timestamps with HTTP 422 before database access; valid timezone-aware optimistic concurrency remains unchanged.
- Frontend agent fixed P0.4: catalog and account-data Retry actions rerun only the failed load effects without window.location.reload().
- Three new Playwright scenarios cover city 503 retry, place-data 503 retry with all catalog endpoints re-requested, and authenticated /api/me 503→success retry while preserving planner prompt, route and document navigation count.
- Security review: PASS. QA final review: PASS for requested retry scenarios. P1 follow-ups remain for logout/session switch during in-flight retry, guest activity migration side effects, and city changes/concurrent retries.
- Local verification after both changes: backend 172 passed, frontend unit 24 passed, build passed, Playwright 41 passed, git diff --check passed. Backend tests used a placeholder local DB URL; no Primary DB was accessed.
- Both implementation agents completed their Codex turns; the original runner did not preserve their OS exit codes. Independent Security/QA review processes completed and their evidence is recorded in the P0 run report.
- No commit/push/PR/CI/Preview/merge/deploy for this P0 iteration. Current changes remain local; merge and Production are untouched. See [P0 implementation report](agent-runs/20261206-p0-code-implementation-report-ru.md).

## Latest agent worktree — 6 December 2026

- Five specialist roles (Architect, Backend, Security, QA, AI/Product) completed separate Codex CLI audits with exit code 0. Two task-scoped implementer processes completed with exit code 0. Seven Security/QA review processes completed; final Security sign-off and QA evidence recheck both passed. Detailed run evidence is in [отчёт команды агентов](agent-runs/20261206-agent-work-report-ru.md).
- The six-role registry now includes Frontend; Frontend was added after the platform audit, so the build-cleanup process is recorded as a task-scoped implementation rather than falsely attributed to that newly registered profile.
- The local dashboard at `http://127.0.0.1:8765` now reads actual local Git state, event logs, and the public GitHub API (PRs, branches, commits and Actions runs). It is local-only and not a 24/7 service.
- The current working tree is not committed/pushed. There is no PR, branch CI, Preview, merge, or deployment for these changes. The GitHub CI trigger now includes PRs to non-main branches, but this change itself still needs a PR and CI evidence.

## 1. What DUO is

DUO is a service for finding things to do in Minsk and planning activities for one person or a couple. The first release is focused on Minsk. The product should help a user discover a real place, understand useful facts about it, save it, plan a visit, and return to the plan or activity history later.

Current scope includes places and activities, local events, and the Minsk cinema/movie experience requested by the owner. Monetization, other cities, series, board games, and unrelated verticals are not part of the first release.

## 2. What has been built in the repository

The repository already contains a substantial application, not just a prototype:

- A web client built with React and Vite, with routes/screens for discovery, places, map, planner, calendar, events, profile, history, notes, analytics, authentication, and couple-related flows.
- A Python 3.12 backend built with FastAPI, Pydantic, SQLAlchemy 2, and PostgreSQL/Supabase.
- Supabase Auth/JWT integration and user-scoped API access.
- Version-controlled database SQL migrations, Row Level Security policies, private RPC functions, and explicit grants.
- Place/activity data structures, city-aware API endpoints, event ingestion functions, and catalog seed/source data.
- A Quick/manual planner and an AI planner that is designed to ground recommendations in real catalog places and events rather than inventing venues.
- An MCP server and documentation for exposing selected DUO catalogue capabilities to compatible AI assistants.
- Frontend unit tests, backend pytest coverage, Playwright browser smoke tests, dependency audit, and GitHub Actions CI.
- A production-readiness specification, QA remediation backlog, security documentation, frontend/architecture documentation, and an isolated PostgreSQL RLS test harness.

The repository README describes the public-facing feature set and local development entry points. The detailed acceptance criteria remain in [PRODUCTION_READINESS_SPEC.md](PRODUCTION_READINESS_SPEC.md).

## 3. Product requirements that must be completed and verified

### Discovery and catalogue
- Real Minsk venues with accurate categories, districts, addresses, prices, ratings, photos, and coordinates only where those facts are sourced.
- Search, combined filters, sorting, useful empty states, and working venue details.
- One business may have multiple physical branches; branches must remain separate map locations while staying connected to the same business.
- No fake ratings, reviews, opening hours, coordinates, or venue photos.

### Personal use
- Separate solo and couple modes without broken or confusing UI.
- Favorites / want-to-visit, visited history, ratings, personal notes, and persistence after reload.
- A five-star rating may suggest leaving a review, but must not block other ratings.
- Empty states should lead to useful actions rather than dead ends.

### Planning and calendar
- Create, edit, save, reopen, and delete a plan.
- Calendar dates and times use the Minsk timezone.
- Quick and AI planning preserve entered fields when switching modes.
- AI output must reference real catalogue records, validate against a schema, explain uncertainty, and fail gracefully when the provider is unavailable.
- Map routes must not invent missing coordinates.

### Couple and Match
- Two real accounts can create/join a couple, manage invitations, and make independent choices.
- Each user can see only their own private data and the shared data they are authorized to see.
- Match results must be based on actual independent choices.
- A member can leave their couple without deleting the other member or corrupting personal data.

### Movies and cinemas in Minsk
- A film is represented once, with its showtimes linked to the relevant cinema and date.
- Multiple cinema branches must remain separately addressable.
- Showtimes, dates, venue addresses, and ticket links must be source-backed and current.
- This is a limited Minsk feature, not permission to expand into every entertainment vertical yet.

## 4. Security and test infrastructure in repository

The repository workflow uses an ephemeral PostgreSQL 17 service for RLS integration. This is configuration evidence; current branch execution is not proven until a fresh CI run is fetched for its exact SHA.

The current audit branch contains targeted work around several important access-control invariants:

- Prevent a user from changing the owner of their personal activity record.
- Prevent moving a shared activity record into another couple.
- Prevent one couple member from deleting the other member's membership.
- Confirm a member can leave their own couple.
- Keep the creator of a shared date plan immutable while allowing the other member to edit ordinary plan fields and set their own `updated_by`.
- Check the grants and security metadata for private couple RPC functions.
- Add SQL delimiter/static regression checks and backend tests for these invariants.
- Provision a disposable PostgreSQL 17 service in GitHub Actions, so a developer does not need to keep Docker running or provide a Primary database connection string.

Important distinction: the disposable test harness is a narrow, versioned PostgreSQL test environment. It is not a full copy of the hosted Supabase project and does not reproduce the entire Supabase Auth service. A green run proves only the scenarios actually represented by the harness. A separate hosted-Supabase/Auth E2E suite still needs a dedicated non-production Supabase project and explicit test credentials.

## 5. Historical CI evidence (not current branch status)

Historical audit reference: PR #72. Its current state was not refreshed for this handover; do not treat it as the active PR for this checkout.

The older CI run inspected in the prior handover was #473 on commit `e9bc82c` (historical context, not current branch CI):

- Backend pytest: **171 passed**.
- Frontend dependency audit, unit tests, and build: **passed**.
- Playwright browser smoke tests: **passed**.
- Disposable PostgreSQL service startup and most of the test-only schema bootstrap: **passed**.
- RLS integration job: **failed** because a local-device diagnostic line had accidentally been appended after the final `COMMIT;` in `supabase/tests/database/bootstrap_schema.sql`. PostgreSQL tried to execute that line as SQL.

The prior handover stated that the stray line had been removed on a PR branch. Current checkout CI evidence was not refreshed here. Until a new run tied to an identified corrected head completes bootstrap, migration, and RLS assertions, that branch result remains **not verified**.

Older CI runs and local checks are useful history, but they must not be presented as proof that the latest branch is green.

## 6. What remains before a production decision

Work in this order; do not jump to visual polish while a P0 remains open.

1. **Verify the disposable RLS CI path against the exact task head SHA.** The checked-in workflow uses ephemeral PostgreSQL 17; retrieve a fresh GitHub check snapshot and fix failures rather than weakening assertions.
2. **Complete the Supabase security audit.** Compare current schema, policies, functions, grants, triggers, and migrations with the application assumptions. Primary DB inspection is read-only unless the owner explicitly changes that authorization.
3. **Run real-account authentication tests.** Registration, confirmation email, redirect allow-list, login, refresh/expiry, recovery, logout, guest-data migration, and two-account isolation.
4. **Verify core backend flows.** Ownership, validation, plans, activity, favorites, history, notes, couple membership, invitations, Match, AI failure paths, idempotency, and rate limits.
5. **Verify real frontend journeys.** Direct URL/reload, browser navigation, all loading/empty/error states, map filters, images, profile, history, notes, planner, calendar, and solo/couple modes.
6. **Verify catalogue and event data quality.** Sources, timestamps, duplicates, branch modeling, coordinates, photos, movie showtimes, and ticket links.
7. **Finish accessibility, responsive, and performance checks.** Keyboard navigation, focus, contrast, reduced motion, touch targets, mobile widths, layout overflow, and production dependency audit.
8. **Prepare operations and legal basics.** Backups and restore rehearsal, monitoring/logging, rate limits, privacy policy, terms, and recovery procedures.
9. **Only after the owner reviews the evidence:** decide whether to merge and separately authorize production deployment.

## 7. Explicit safety boundary

Until the owner explicitly authorizes otherwise:

- Do not deploy or promote a Production release.
- Do not change Production environment variables, domains, Auth settings, or provider settings.
- Do not apply migrations or write fixtures to the Primary Supabase database.
- Do not use the Primary database as a test database.
- Do not merge any PR without explicit owner approval.
- Use only disposable/local test infrastructure for automated database writes.

## 8. Separate future task: personal developer website

After DUO is stabilized, build a separate personal portfolio website on a `.dev` domain. The desired art direction is distinctive and geometric rather than a conventional dark developer template: square/rectangular modules, sharp corners, a clear grid, light/off-white background, expressive black typography, restrained green accents, and genuinely interactive controls. The site should present real Python/backend work, DUO, other projects, experience, skills, downloadable CV, GitHub, and contact links.

This is a separate project and must not distract from DUO's P0 release blockers.


## Русский отчёт по запуску агентов — 6 декабря 2026

Полный разбор того, что было сделано, локальных проверок, ограничений доставки в GitHub и следующих задач по ТЗ: [agent-runs/20261206-agent-work-report-ru.md](agent-runs/20261206-agent-work-report-ru.md). Машиночитаемый manifest: [agent-runs/20261206-agent-work-report-ru.json](agent-runs/20261206-agent-work-report-ru.json).

Ключевой статус: локальная реализация и документация изменены; новый commit/push/PR/CI/merge/deploy для текущей итерации отсутствуют. Security замечание по очистке `public/assets/` закрыто fail-closed allowlist-проверкой и regression tests; QA замечание об устаревшем CI secret устранено в backlog. Остаются Preview-проверка 404 старых asset URL и hosted Supabase Auth/two-account проверки.
