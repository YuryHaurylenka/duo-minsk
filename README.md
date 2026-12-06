<!-- DUO README | Product-first, backend-focused -->

<div align="center">

# DUO
### Make time together count.

**A shared space for discovering places, choosing what to do, and planning experiences together.**

[Open DUO](https://minsk-date-ideas.vercel.app) · [Report an issue](https://github.com/YuryHaurylenka/duo-minsk/issues)

<br/>

![CI](https://github.com/YuryHaurylenka/duo-minsk/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/Status-Active%20development-8B5CF6)

</div>

---

## The idea

Choosing a place or planning a date should feel easy.

DUO helps couples and friends discover things to do, make decisions together, save ideas, and turn them into shared plans. Minsk is the first city in the catalog; the product is being built with a foundation for expanding to other cities and activity categories.

## What you can do

| Discover | Decide together | Keep the memories |
|:--|:--|:--|
| Explore places and local events | Create a shared couple space | Save favorites and plans |
| Search by category and district | Compare preferences and votes | Keep a shared activity history |
| View places on an interactive map | Find ideas that work for both | Rate places and add personal notes |
| Build an evening plan | Coordinate a date itinerary | Return to ideas you liked |

> The product is evolving. Some collaborative flows still need end-to-end verification with two real user accounts.

## Product preview

The home screen opens directly into Discover—there is no blocking welcome overlay. The interface follows an editorial, photo-led 2026 direction while keeping the catalogue, map, recommendations, events and planner as working product screens. See [`docs/PRODUCT_REDESIGN_SPEC.md`](docs/PRODUCT_REDESIGN_SPEC.md) for the product and quality requirements.

<div align="center">

[**Explore the live application →**](https://minsk-date-ideas.vercel.app)

</div>

## Engineering

DUO is built around a Python backend, a relational data model, and explicit access boundaries for shared data.

```text
                         ┌─────────────────────┐
                         │     Web client      │
                         │  responsive UI      │
                         └──────────┬──────────┘
                                    │ HTTPS / JWT
                                    ▼
                         ┌─────────────────────┐
                         │     FastAPI         │
                         │ routes · schemas    │
                         │ services · auth     │
                         └──────────┬──────────┘
                                    │ SQLAlchemy 2
                                    ▼
                         ┌─────────────────────┐
                         │  PostgreSQL         │
                         │  Supabase           │
                         │  RLS · migrations   │
                         └─────────────────────┘
```

### Core stack

| Area | Technology |
|---|---|
| Backend | **Python 3.12, FastAPI, Pydantic** |
| ORM & database access | **SQLAlchemy 2** |
| Database | **PostgreSQL (Supabase)** |
| Authentication | Supabase Auth, JWT verification via JWKS |
| Schema migrations | Alembic + versioned Supabase SQL migrations |
| Frontend | React + Vite |
| Deployment | Vercel (API and web client) |
| AI integrations | **Model Context Protocol (MCP), official Python SDK, tool-calling AI planner** |
| AI orchestration | **Bounded tool loop, Pydantic structured output, catalogue grounding** |
| HTTP client | **HTTPX (async)** |
| Quality | Pytest, GitHub Actions, PostgreSQL isolation checks |

## Architecture at a glance

- **API-first backend** — FastAPI owns request validation, authentication and domain APIs. The current route composition is still concentrated in `backend/app/main.py`; extraction into focused routers/services is an explicit architecture task, not a completed refactor.
- **Typed data layer** — SQLAlchemy 2 models and Pydantic schemas define the application contracts.
- **User-scoped access** — JWT identity is verified by the API; PostgreSQL Row-Level Security protects couple-related records.
- **Explicit migrations** — application schema changes and database security changes are version-controlled.
- **Multi-city foundation** — city-aware endpoints make it possible to add locations without mixing unverified catalog data.
- **AI-agent integration** — a read-only MCP server exposes the live catalogue, event discovery, and optional personalized recommendations to MCP-compatible assistants; the web planner also supports a bounded LLM tool-calling workflow.
- **Automated checks** — GitHub Actions is configured for backend tests on ephemeral PostgreSQL 17, frontend build/unit/dependency audit, and browser smoke. Results are commit-specific; see [current project status](docs/PROJECT_STATUS.md) rather than assuming this checkout has a green CI run.
- **Reliability safeguards** — shared-plan version tokens require an explicit timezone; catalog/account retries repeat failed loads without resetting the current route or planner input. Vercel builds preserve validated source-snapshot bundles during packaging to avoid ENOENT; local builds still clean old generated bundles. Unreferenced files are reported honestly, not assumed to return 404. See the [P0 implementation report](docs/agent-runs/20261206-p0-code-implementation-report-ru.md) and [Vercel Preview build-fix report](docs/agent-runs/20261206-vercel-preview-build-fix-ru.md).
- **Agent workflow** — project profiles cover Architect, Backend, Security, QA, AI-Product, and Frontend. Four concurrent threads maximum means only task-relevant roles are assigned. See [the auditable agent workflow](docs/AGENT_WORKFLOW.md) and [the latest P0 implementation report (RU)](docs/agent-runs/20261206-p0-code-implementation-report-ru.md).

## Architecture decision

DUO stays a modular monorepo with distinct `frontend/` and `backend/` application roots. The current same-origin Vercel `/api` routing remains in place. Modularize the large frontend/backend entry modules and establish an OpenAPI client contract before considering independent deployments; separate Git repositories are not planned unless independent contracts and release cadence justify them. See [the architecture decision](docs/ARCHITECTURE.md#architecture-decision-modular-monorepo-2026-12-06).

[Local agent dashboard](http://127.0.0.1:8765) — local-only; this is not a public service.

## API

Interactive API documentation is available when running the backend locally:

- Swagger UI: `/docs`
- ReDoc: `/redoc`

A few key routes:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service health |
| GET | `/api/cities` | Active cities |
| GET | `/api/places` | Discover places |
| GET | `/api/places/{slug}` | Place details |
| GET | `/api/events` | Local events |
| GET | `/api/ai/status` | Public AI readiness check (no credentials exposed) |
| GET | `/api/activity` | User activity |
| PUT | `/api/activity` | Update activity |
| GET | `/api/plans` | Saved plans |
| POST | `/api/plans` | Create a plan |
| POST | `/api/ai/date-plan` | Generate or conversationally revise an AI itinerary from verified places and scheduled events (authenticated; requires `DUO_LLM_API_KEY`) |

Authenticated routes require a valid Supabase access token.

## Run locally

### Requirements

- Python 3.12
- Node.js and npm
- A Supabase project (PostgreSQL + Auth)

### Backend

```bash
git clone https://github.com/YuryHaurylenka/duo-minsk.git
cd duo-minsk

python3.12 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
cp backend/.env.example backend/.env
```

Configure the environment variables in `backend/.env`. Set `DATABASE_URL` to the Supabase Transaction Pooler connection string. Use `MIGRATION_DATABASE_URL` only for trusted migration operations.

Apply migrations and start the API:

```bash
alembic -c backend/alembic.ini upgrade head
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

### Frontend

The frontend source and scripts are maintained separately. See [docs/FRONTEND.md](docs/FRONTEND.md) for the current build, local development, and deployment instructions.

## Security principles

- Secrets belong in environment variables, never in source control.
- The Supabase service-role key must never be exposed to the browser.
- Couple data is protected with PostgreSQL RLS policies.
- The API verifies user identity before accessing protected operations.
- Database permissions follow least-privilege principles.
- Never commit `.env` files or production credentials.

For implementation details, see [SECURITY.md](docs/SECURITY.md).

## Project structure

```text
.
├── backend/
│   ├── app/                 # API, auth, models, schemas and services
│   ├── mcp_server.py        # MCP tools for AI assistants
│   ├── migrations/          # Alembic migrations
│   └── seed/                # Catalog source data
├── public/                  # Web application assets and entry point
├── supabase/
│   ├── migrations/          # Database security and performance SQL
│   ├── tests/               # PostgreSQL isolation checks
│   └── functions/           # Scheduled event ingestion
├── docs/                    # Architecture, workflow, readiness, frontend and security docs
├── .codex/                  # Project-scoped role registry and profiles
├── main.py                  # FastAPI application entry point
└── requirements.txt
```

## Roadmap

The release target and acceptance gates are defined in [the DUO 10/10 execution standard](docs/DUO_10_OF_10_EXECUTION_STANDARD.md). Work is prioritized in this order:

1. Close P0 security, data-integrity, authentication, and reliability blockers.
2. Verify complete solo and two-account user journeys end to end.
3. Finish the high-quality Minsk catalogue, map, events, and cinema experience.
4. Improve grounded AI planning and measurable recommendations.
5. Complete performance, accessibility, operations, and portfolio evidence.

New cities, monetization, and unrelated verticals are explicitly out of the first release scope.

## Documentation

- [Frontend guide](docs/FRONTEND.md)
- [Security notes](docs/SECURITY.md)
- [MCP server for AI assistants](docs/MCP_SERVER.md)
- [AI Date Planner architecture](docs/AI_DATE_PLANNER.md)
- [Product and market direction](docs/GO_TO_MARKET.md)
- [Project status and handover](docs/PROJECT_STATUS.md)
- [10/10 execution standard — target quality and release gates](docs/DUO_10_OF_10_EXECUTION_STANDARD.md)
- [Production readiness specification — detailed acceptance criteria](docs/PRODUCTION_READINESS_SPEC.md)
- [QA remediation backlog](docs/QA_REMEDIATION_BACKLOG.md)
- [Agent workflow and evidence contract](docs/AGENT_WORKFLOW.md)

---

<div align="center">

**Built with Python, FastAPI, PostgreSQL, and a lot of care.**

[Live application](https://minsk-date-ideas.vercel.app) · [GitHub repository](https://github.com/YuryHaurylenka/duo-minsk)

</div>
