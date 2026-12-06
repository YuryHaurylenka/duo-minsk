# DUO — project status and handover

_Last reviewed: 6 December 2026_

This is the plain-language handover for the current DUO work. It separates what exists in the repository from what has actually been verified. A feature is not considered finished merely because its screen or endpoint exists.

## Latest agent delivery and Preview verification — 6 December 2026

- Published Draft PR #75 contains the tested code batch at `8d811ab`; GitHub Actions on that SHA: Backend tests PASS, Frontend production build PASS, Browser smoke PASS (3/3).
- Vercel Preview for `8d811ab` is READY ([open Preview](https://minsk-date-ideas-p8iiluoi5-dztg6cqm47-6897.vercel.app)). Direct HTTP smoke returned 200 for the home page, 13/13 documented routes, and all 7/7 current JS/CSS references.
- The Vercel build packaging failure (ENOENT) was fixed with VERCEL=1 asset preservation; local cleanup and fail-closed allowlist behavior remain covered.
- E2E portability fix now derives the allowed app origin and asset monitoring origin from Playwright baseURL; the hardcoded localhost restriction is removed.
- The previously reported /match active-sidebar failure was not reproducible: the direct-route/reload test passed 3 consecutive runs, and the complete Preview suite passed 41/41 on the application code at `5cc2152` with one worker. Later commits `8d811ab` only add orchestrator/LaunchAgent hardening and do not change frontend/E2E code; Browser smoke also passed on `8d811ab`. No application navigation code change was needed.
- The Preview suite was run against the Vercel Preview URL with browser mocks; this is not a replacement for hosted Supabase two-account/auth tests.
- One old unreferenced hashed bundle still returns HTTP 200 on Preview. It is not referenced by the current HTML, but safe artifact cleanup remains open.
- No merge, Production deployment, Primary DB write/migration, or secret change occurred.
- An enabled daily ChatGPT automation named DUO Engineering Team exists (next scheduled run: 7 December 2026, approximately 08:00 Europe/Berlin). Its last_run_time is empty, so no completed run is yet evidenced. This is daily scheduling, not 24/7 worker execution.

Detailed owner-facing report: [расширенный отчёт по работе агентов](agent-runs/20261206-agent-work-report-expanded-ru.md).

## Repository and verification state — 6 December 2026

- Current checkout: branch `agents/p0-route-reliability`, clean and synced with Draft PR #75 at code commit `8d811ab`. E2E portability, local orchestrator, and macOS LaunchAgents are published.
- GitHub Actions on `8d811ab`: all three jobs passed — Backend tests including RLS on ephemeral PostgreSQL, Frontend production build, and Browser smoke.
- Vercel Preview for `8d811ab`: READY; full Preview Playwright is 41/41 PASS on unchanged app code at `5cc2152`, and HTTP smoke on the latest Preview is 13 routes / 7 assets, all 200.
- Current local verification of the Vercel fix: frontend unit 28 passed; normal Vite build PASS (7 references, 0 unreferenced); VERCEL=1 build simulation preserved a test legacy asset (7 references, 8 files, 1 unreferenced); subsequent local build removed the dummy asset (7 files, 0 unreferenced); Playwright 41 passed; git diff --check PASS. Backend pytest remains 172 passed from the preceding unchanged backend code.
- Security review of the Vercel preservation path: PASS. QA final review: code-level PASS; the published Preview is now READY and the current full Preview Playwright suite is 41/41 PASS.
- The verifier labels old validated bundles as unreferenced; it does not claim they return HTTP 404. Old bundles may remain in the hosted artifact until a separate packaging strategy is verified.
- PR #75 remains Draft. No Primary DB writes/migrations, secret changes, Production settings, merge, or Production deployment occurred.

## Local agent orchestrator MVP — 6 December 2026

- Added `ops/agent-orchestrator/`: a dependency-free Python control plane with SQLite queue, event journal, approval gate, role profiles, single worker, and dashboard.
- Server is running on the Mac at `http://127.0.0.1:8766`; macOS LaunchAgents keep the server and worker detached from the terminal, start them at login, and restart them after crashes. The worker restart behavior was verified by terminating it and observing launchd start a new PID.
- Codex CLI is available and authenticated through the installed VS Code extension; the orchestrator invokes that binary explicitly and pins `gpt-6-luna` (the ChatGPT Free/Go Codex model) instead of inheriting the stale unsupported global model setting. The queue is paused by default and each task requires owner approval.
- Each approved task gets an isolated git worktree and a bounded `codex exec` run. The server rejects non-loopback bind addresses; the worker is singleton-locked, marks orphaned tasks failed on restart, kills the full process group on timeout, and closes SQLite handles deterministically. No automatic commit, push, PR, merge, Production deploy, or Primary DB access. Security review and re-review: [initial findings](agent-runs/20261206-orchestrator-security-review.md) and [follow-up PASS](agent-runs/20261206-orchestrator-security-rereview.md).
- Fourteen orchestrator unit tests pass without ResourceWarnings. LaunchAgent shell scripts and plist templates pass syntax checks; a read-only QA agent confirmed label/path/token handling. This is a local background service, not cloud 24/7: the Mac must remain awake; managed queue/database, cloud deployment, TLS, monitoring, budget limits, and cloud worker supervision remain future work.

## Previous P0 implementation — 6 December 2026 (historical context)

- Backend agent fixed P0.2: PlanUpdate.expected_updated_at now rejects timezone-naive timestamps with HTTP 422 before database access; valid timezone-aware optimistic concurrency remains unchanged.
- Frontend agent fixed P0.4: catalog and account-data Retry actions rerun only the failed load effects without window.location.reload().
- Three new Playwright scenarios cover city 503 retry, place-data 503 retry with all catalog endpoints re-requested, and authenticated /api/me 503→success retry while preserving planner prompt, route and document navigation count.
- Security review: PASS. QA final review: PASS for requested retry scenarios. P1 follow-ups remain for logout/session switch during in-flight retry, guest activity migration side effects, and city changes/concurrent retries.
- Local verification after both changes: backend 172 passed, frontend unit 24 passed, build passed, Playwright 41 passed, git diff --check passed. Backend tests used a placeholder local DB URL; no Primary DB was accessed.
- Both implementation agents completed their Codex turns; the original runner did not preserve their OS exit codes. Independent Security/QA review processes completed and their evidence is recorded in the P0 run report.
- At that earlier checkpoint, P0 code changes were published on PR #75 head 05c665f and the Vercel Preview failed with ENOENT. This was subsequently fixed and published as part of SHA `85a40f6`; see the latest verification section above and [Vercel Preview build-fix report](agent-runs/20261206-vercel-preview-build-fix-ru.md).

## Earlier agent worktree audit — 6 December 2026 (historical context)

- Five specialist roles (Architect, Backend, Security, QA, AI/Product) completed separate Codex CLI audits with exit code 0. Two task-scoped implementer processes completed with exit code 0. Seven Security/QA review processes completed; final Security sign-off and QA evidence recheck both passed. Detailed run evidence is in [отчёт команды агентов](agent-runs/20261206-agent-work-report-ru.md).
- The six-role registry now includes Frontend; Frontend was added after the platform audit, so the build-cleanup process is recorded as a task-scoped implementation rather than falsely attributed to that newly registered profile.
- The local dashboard at `http://127.0.0.1:8765` now reads actual local Git state, event logs, and the public GitHub API (PRs, branches, commits and Actions runs). It is local-only and not a 24/7 service.
- That earlier audit batch was not committed/pushed at the time. The later P0 reliability and orchestrator work was delivered through Draft PR #75; the current local branch is clean and synchronized with the published head.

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
