# DUO — Product & Frontend Redesign Specification (2026)

## Goal
Turn DUO into a polished, fast, useful Minsk discovery product for couples and solo users. The first screen must immediately be the working product, not a blocking welcome modal. Visual quality must feel editorial and premium without sacrificing clarity, accessibility, mobile performance, or real data.

## Product principles
1. **Utility first:** opening `/` lands directly on Discover. No intro gate, mandatory dismissal, sessionStorage dependency, or heavy full-screen welcome overlay.
2. **Real information only:** venues, events, ratings, prices, availability, addresses, photos and recommendations must originate from the DUO API/catalogue or be clearly marked as estimates. Never invent business facts.
3. **One obvious action per context:** reduce competing CTAs, keep labels explicit, remove decorative/inert controls, and make every visible action work.
4. **Recommendations earn trust:** combine saved interests, exclusions, safety preferences, visited/favourite/rating signals and available catalogue quality; explain why a result appears. Empty states must provide a useful next step.
5. **AI is optional and safe:** authenticated, bounded tool-calling; catalogue-grounded venues and date-verified events; explicit constraints for date, time, duration, party size, budget and exclusions; preserve existing plans on failed revisions. No key means the AI action is visibly disabled with a clear configuration hint, never fake output.
6. **No silent data loss:** saving, edits, favourites, notes, and history must show explicit success/failure states and preserve user input on errors.

## 2026 visual direction
- Art direction: cinematic city guide / independent culture magazine; near-black pine and deep olive surfaces, restrained acid-lime accent, warm ivory text, subtle muted sage; use real venue/city photography as the colour source.
- Typography: strong display scale, tighter tracking, clear contrast between editorial headings and compact metadata.
- Layout: generous breathing room, asymmetric hero, concise bento-like utility blocks, clear section hierarchy, consistent card rhythm. Avoid nested boxes and excessive borders.
- Motion: short, purposeful transitions for route changes, hover/focus feedback, recommendation loading and state changes. No blocking loader, scroll hijacking, heavy WebGL, autoplay sound, or animations that hide content. Respect `prefers-reduced-motion`.
- Responsive: 320px, 360px, 390px, 768px, 1024px, 1280px and 1440px. No horizontal overflow, clipped controls, unreadable metadata, or inaccessible touch targets.
- Performance: lazy-load below-fold photography, reserve image aspect ratios, avoid duplicate hero downloads, keep the initial route interactive quickly, split heavy map/chart code where practical.

## Core screens
- Discover: direct landing, fast search, meaningful catalogue metrics, personalised recommendations with reasons, mood shortcuts, upcoming events and a compact venue selection.
- Catalogue: search, categories, filters, sorting, favourites and usable empty states.
- Planner: deterministic planner always available; AI mode gated by authentication/configuration; event stops retain exact time and ticket details; clear constraints and revision workflow.
- Map/events/profile/history/notes/match: retain existing capabilities; fix visual and interaction regressions rather than deleting product value.

## Reliability and quality gates
- Backend: schema validation, bounded tool calls/timeouts, upstream error mapping, exact catalogue/event grounding, local-date/timezone validation, safe URL handling, and authorization tests.
- Frontend: unit tests plus Playwright smoke tests on desktop and mobile; check no page errors, no horizontal overflow, key routes render, controls work, and loading/error/empty states are legible.
- Release: preview first; compare tested commit with `main`; inspect Production state and runtime errors. Do not merge or promote Production without explicit release approval.

## Current implementation focus
1. Remove blocking welcome overlay and use Discover as the landing page.
2. Apply one coherent visual system to navigation, hero, search, cards, planner and responsive layouts.
3. Verify recommendation data flow and all primary actions.
4. Finish event-aware AI itinerary grounding and regression tests.
5. Run full backend/frontend/browser checks and publish a Preview for review.
