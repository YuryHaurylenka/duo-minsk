# DUO — Editorial redesign & performance brief (2026)

## Design references and direction

The visual reference is **By-Kin** (https://by-kin.com), described in a 2026 award-site review as an editorial studio experience with confident typography, restrained transitions and motion that supports continuity rather than spectacle. Use the craft principles, not its agency layout. The project should also borrow the clarity and typography-led storytelling of **Longbow** (Awwwards Site of the Day, 12 July 2026) without importing its heavy visual assets. Reference notes: [2026 award-winning sites](https://www.hontran.dev/blog/best-award-winning-websites-2026).

DUO is a useful city guide, not a portfolio demo. Its design must feel like a premium independent city/culture magazine with a clear product interface.

## Visual system

- Palette: warm paper background `#F4F0E7`, deep forest navigation `#17342D`, ink `#1B2924`, vermilion accent `#DF6849`, muted sage and warm stone borders.
- Typography: Manrope for interface and body; DM Serif Display for editorial display headings. Load only these two families, with swap and preconnect. No four-family font bundle.
- Composition: generous editorial whitespace, oversized serif headline, strong image composition, clear grid, restrained rounded corners, no nested-card overload.
- Photography: use existing source-backed venue images in cards; hero/editorial imagery is decorative and must not imply a verified venue. Preserve photo attribution and honest placeholders.
- Navigation: deep forest sidebar with a clear active state; light paper content canvas; persistent but quiet top bar.
- Motion: CSS-only microinteractions, short opacity/transform transitions, gentle hero float, staggered entrance. No WebGL, autoplay video, scroll hijacking, animated cursor, or continuous expensive filters. Respect reduced motion.
- Responsive: 320px–1440px, no horizontal overflow, touch targets >=44px, mobile navigation remains usable.

## Product behavior

- Keep Discover as the immediate landing page; no blocking intro.
- Preserve catalogue, search, categories, favourites, notes, history, map, events, planner, analytics, profile and DUO Match.
- All visible controls must perform a real action; no decorative dead buttons.
- Recommendations must use real catalogue entries, explain why they fit, respect health/accessibility exclusions before ranking and limit, and provide a useful empty state.
- Never present category imagery as a verified venue photo.
- AI planner must use exact catalogue/event grounding, be authenticated and bounded, preserve an existing plan on failure, and report provider errors safely.

## Performance budgets

- One font stylesheet, two families maximum; no duplicate preconnects or unnecessary font weights.
- No new runtime animation dependency; prefer CSS transforms/opacity.
- Hero: one eager image plus one lazy secondary image; all below-fold images lazy with fixed aspect ratios.
- No new large image/video/3D payloads.
- Keep map and chart dependencies out of the initial critical path where existing lazy-loading permits.
- Avoid perpetual large blur/backdrop-filter layers and layout-triggering animations.
- Verify desktop and mobile in Chromium, including reduced-motion mode.

## Release acceptance

1. Production HTML uses the new font request and deployed asset hashes differ from the previous release.
2. Main page visibly changes: paper/forest/vermilion palette, editorial serif hero, new card and navigation treatment.
3. No console/page errors, horizontal overflow, broken navigation or dead primary controls.
4. Existing backend/frontend tests and browser smoke pass.
5. `/api/ai/status` returns JSON and does not import the planner module.
6. AI endpoint no longer fails because `httpx` is absent; exercise provider call with a safe mocked test, not a real paid request unless explicitly approved.
7. Production deploy is verified by checking the live root HTML, assets, health and AI status.
