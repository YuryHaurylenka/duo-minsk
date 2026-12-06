# DUO engineering run — platform, agents and production hygiene

**Run ID:** DUO-2026-12-06-PLATFORM-01
**Date:** 6 December 2026
**Repository:** YuryHaurylenka/duo-minsk
**Local branch:** agents/p0-route-reliability
**Base/local head at run start:** main 5777879 → local HEAD bdb1512
**Specification baseline:** PRODUCTION_READINESS_SPEC.md at bdb1512; this run updated its working copy.

## Executive summary

Five configured specialist roles completed independent read-only audits: Architect, Backend, Security, QA and AI/Product. Two additional task-scoped Codex processes implemented frontend build cleanup and documentation/workflow improvements. Security and QA then performed three review/recheck waves, followed by a final Security sign-off. The roles ran as separate Codex CLI processes; their hand-offs were report-based. This is not a continuous peer-to-peer chat, and it is not a 24/7 service.

A sixth persistent role, Frontend, was registered after the audit wave. The earlier build-cleanup implementation is therefore recorded as a task-scoped process, not falsely attributed to that profile.

The run changed the local working tree, but did not create a new commit, push, PR, merge or deployment. Local feature commit bdb1512 remains one commit ahead of the remote branch ref, which still points to 5777879. GitHub Actions run 47586734351 is green on main/5777879 and does not validate bdb1512 or the uncommitted changes in this run.

## Agent execution evidence

| Role/process | PID | Mode | Result |
|---|---:|---|---|
| Architect | 1679 | Read-only Codex CLI | Exit 0 |
| Backend | 1680 | Read-only Codex CLI | Exit 0 |
| Security | 1681 | Read-only Codex CLI | Exit 0 |
| QA | 1682 | Read-only Codex CLI | Exit 0 |
| AI/Product | 2663 | Read-only Codex CLI | Exit 0 |
| Frontend build engineer | 3451 | Scoped workspace-write Codex CLI | Exit 0 |
| Documentation/workflow engineer | 3452 | Scoped workspace-write Codex CLI | Exit 0 |
| Security initial cross-review | 6162 | Read-only Codex CLI | Exit 0 |
| QA initial cross-review | 6163 | Read-only Codex CLI | Exit 0 |
| Security recheck | 8761 | Read-only Codex CLI | Exit 0 |
| QA evidence recheck | 8762 | Read-only Codex CLI | Exit 0 |
| Security release recheck | 10806 | Read-only Codex CLI | Exit 0 |
| QA release recheck | 10807 | Read-only Codex CLI | Exit 0 |
| Security final sign-off | 11778 | Read-only Codex CLI | Exit 0 — PASS |

Full JSONL process logs remain on the Mac under /tmp/duo-agents-live/runs/. This committed report and adjacent JSON manifest preserve the durable summary and evidence pointers.

## Changes implemented in the local working tree

### Frontend production build hygiene

- Added scripts/clean-generated-assets.js. It validates each entry against an exact 8-character Vite hash and explicit extension allowlist, fails closed on unknown files/directories, and removes only validated generated bundles plus generated public/index.html.
- Kept Vite emptyOutDir=false because repository-root public/ also contains hand-maintained files.
- Removed five confirmed orphaned old hashed bundles from the generated output. The new build references only its current generated assets.
- Preserved public/duo-features.js, public/minsk-auth.js and public/favicon.ico because a lack of repository references alone was not sufficient evidence to delete them.
- Added scripts/verify-generated-assets.js. It verifies emitted HTML src/href attributes beginning with /assets/ against files in public/assets. It does not claim coverage for srcset, CSS url(), JavaScript dynamic imports, or deployed URL behavior.
- Added unit tests for cleanup, preservation of unknown files, rejection of double .map extensions, missing HTML references and unexpected output files.
- npm run test:unit passed: 24 tests.
- npm run build passed twice consecutively; each build verified 7 emitted HTML src/href /assets/ references against 7 generated files and preserved the 3 hand-maintained root files.
- Full Playwright browser suite passed: 38 tests.
- npm audit --json and npm audit --omit=dev --json both reported 0 vulnerabilities for the current local lockfile.
- git diff --check passed.

### Agent workflow and project documentation

Updated README, docs/AGENT_WORKFLOW.md, docs/ARCHITECTURE.md, docs/DUO_10_OF_10_EXECUTION_STANDARD.md, docs/FRONTEND.md, docs/PRODUCTION_READINESS_SPEC.md, docs/PROJECT_STATUS.md and docs/SECURITY.md, plus the QA remediation backlog.

The workflow distinguishes configured, assigned, started, completed, code changed, tested, committed, pushed, PR opened, CI passed, merged and deployed. Each status requires its own evidence. The technical specification changes when requirements/acceptance criteria or verified status changes; README and SECURITY change when relevant, rather than mechanically on every PR.

The local dashboard was redesigned and now reads actual local Git state, process events, and the public GitHub REST API for PRs, branches, commits and Actions runs. It is at http://127.0.0.1:8765 and is local-only.

### CI and GitHub visibility

- Changed GitHub Actions pull_request trigger to run for PRs targeting any branch, not only main. Push CI remains scoped to main.
- Workflow declares read-only contents permission. This change is local and has not yet been validated by a GitHub Actions run for this feature head.
- GitHub status is fetched independently by the dashboard. Codex agent reports are not automatically parsed from GitHub; durable run summaries/manifests are committed under docs/agent-runs, while local JSONL logs stay on the Mac.

## Architecture decision

Keep a modular monorepo with distinct frontend/ and backend/ application roots. Do not split Git repositories now.

Current coupling is real: frontend requests use same-origin /api; Vite proxies /api locally; Vite outputs to repository-root public/; FastAPI mounts public/assets; Vercel routes API/assets separately from SPA fallback; CI tests both apps from one checkout.

Next architecture work:
1. Modularize the 777-line backend/app/main.py into app composition, routers, schemas and services.
2. Modularize the 556-line frontend/src/main.jsx into focused routes, components and state modules.
3. Publish and test a deterministic OpenAPI contract; generate or validate frontend types/client from it.
4. Prove independent builds/tests from clean checkouts and define artifact ownership.
5. Consider separate Vercel projects only if independent deployment is operationally useful. Separate Git repositories require an additional explicit justification.

## 10/10 acceptance improvements

The production-readiness specification now makes broad goals measurable:

- User value: at least five moderated usability sessions on a current Preview, with a defined task-success target.
- Catalog data: a reproducible random sample of at least 60 active venues (or the full smaller catalog), source/freshness evidence, and zero critical address/branch errors.
- AI: a versioned Minsk evaluation set of at least 50 scenarios covering constraints, missing facts, sparse results, fixed-time events, edits, provider failures and invalid output; explicit grounding, constraint, duplicate and fallback gates.
- Privacy: a data lifecycle map for prompts, plans, notes, analytics and diagnostic logs, plus a non-production account/data deletion test.
- Operations: explicit availability, latency and error-rate targets with volume caveats and alert ownership.
- Release evidence: commit/Preview SHA, PR review, CI checks tied to head SHA, journey/security/data/AI/privacy/backup evidence, residual risks and owner decision.

These are target criteria, not completed checks. DUO is not being declared 10/10 or production-ready.

## Cross-review findings and corrections

1. Security initially found that deleting the entire public/assets directory could remove future hand-maintained files. The cleanup was changed to validate all entries before deletion, use an exact 8-character hash plus explicit extension allowlist, and fail closed on unknown entries. Tests cover no deletion when an unknown file or directory is present.
2. Security then noted that the asset verifier only covers emitted HTML src/href attributes beginning with /assets/. Documentation was narrowed to that exact scope; srcset, CSS url(), JavaScript dynamic imports and deployed old URLs remain explicitly outside its claim.
3. QA found stale historical statements that implied a protected DUO_RLS_TEST_DATABASE_URL secret was required. The backlog now marks those statements as historical; current CI uses an ephemeral PostgreSQL 17 service. Hosted Supabase Auth/Realtime and two-real-account verification remain separate gates.
4. QA requested a durable machine-readable run manifest. Added docs/agent-runs/20261206-platform-audit.json beside this report.
5. Final Security sign-off: PASS. Final QA evidence recheck: PASS.
6. A pre-existing read-only Codex smoke-test process (PID 71480) was found idle for 1h31m, using 0% CPU with no child processes or output; it was stopped and logged as an orphaned process, not counted as an active agent.

## Live GitHub snapshot

Fetched from GitHub public API on 2026-12-06 at 15:22 +0300:

- Remote agents/p0-route-reliability still points to 5777879; local bdb1512 is one commit ahead and not pushed.
- No PR exists for local bdb1512.
- Existing open PRs: #70, #71 and draft #74. PRs #72 and #73 are merged.
- Latest fetched Actions run #47586734351 passed on main/5777879 only. The earlier merged agent-team PR #73 had a green PR run #47586593780 on d8fa7db; merged RLS PR #72 had a green run #47584855953 on 7edf0d2.
- No CI/Preview evidence exists for local bdb1512 or the working-tree changes in this run.

## Security and production boundaries

No Supabase Primary DB was accessed or modified. No migrations, seeds, database writes, secrets, production environment settings, domains, Auth settings, deployment or merge were changed. Secret scanning and branch protection/release environment protection remain NOT VERIFIED.

The five old bundle files were removed from the local repository output, not from a live Production deployment. The cleanup takes effect in a future deployment only after a reviewed PR is merged and a separately authorized deployment occurs.

## Next sequence

1. Create a versioned commit, push the branch and open a Draft PR; verify CI against that exact PR head SHA.
2. Do not merge until the owner explicitly approves after review.
3. Verify hosted Supabase confirmation/recovery/refresh/logout and two-account isolation using dedicated non-production accounts.
4. Run the 60-place catalog quality sample and 50-scenario AI planner evaluation.
5. Verify secret scanning, branch protection and protected release controls.
6. Continue the frontend/backend modularization behind a tested OpenAPI contract.
