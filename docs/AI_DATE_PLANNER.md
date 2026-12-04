# DUO AI Date Planner

The AI planner turns a natural-language request into a structured date itinerary grounded in DUO's live catalogue. It is exposed as an MCP tool and uses an OpenAI-compatible Chat Completions provider configured through environment variables.

## Configuration

Set these variables in the backend environment (for the web planner, configure them in Vercel Project Settings → Environment Variables; for the local MCP server, export them in the shell):

| Variable | Default | Description |
|---|---|---|
| `DUO_LLM_API_KEY` | — | Provider API key (required to run the planner) |
| `DUO_LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible API base URL |
| `DUO_LLM_MODEL` | `gpt-4.1-mini` | Model with function/tool calling support |
| `DUO_API_URL` | Existing DUO API default | DUO API origin |

No API key is stored in source control. The provider endpoint is configuration-only and is never accepted from an MCP tool argument. Redirects and environment proxy discovery are disabled for outbound requests.

## Web application integration

The React planner exposes two modes: the existing deterministic planner and the new AI planner. The AI mode sends the user's natural-language brief and selected date, time, duration, party size, budget, preferences, and activity constraints to the authenticated `POST /api/ai/date-plan` endpoint. The endpoint requires a signed-in DUO account to prevent anonymous LLM usage. Its response is converted into the existing itinerary model, displayed on the existing Leaflet route map, and can be saved using the existing plan workflow. Saving remains an explicit user action.

The web endpoint uses the same provider environment variables. `DUO_API_URL` should point to the DUO API origin; the default is the production DUO URL. No provider key is committed to the repository. Until `DUO_LLM_API_KEY` is configured in the deployment environment, the UI returns a clear configuration message and the classic planner remains available.

## MCP tool

`plan_date(request, city_slug="minsk", constraints={})` accepts a natural-language request and optional structured constraints such as budget, duration, interests, and accessibility considerations. It returns a validated object containing a title, summary, duration, budget estimate, catalogue-backed stops, and practical notes.

## Agent workflow

1. The model receives the user's request and the available DUO tool definitions.
2. It decides whether to search the catalogue or upcoming events.
3. The planner executes only the allowlisted tools against the configured DUO API.
4. Tool results are fed back to the model for another reasoning step.
5. The final JSON is validated with Pydantic.
6. Every proposed stop is checked against exact `slug` and `name` values returned by the catalogue. Invented venues are rejected.

The loop is bounded to four tool rounds. Tool arguments are validated before network calls, and tool responses are size-limited before being sent to the model.

## Safety and limitations

- The planner is read-only. It does not book, purchase, save, vote, or change account data.
- The model cannot provide arbitrary URLs or invoke arbitrary Python functions.
- Venue identity is grounded in the DUO API; estimates and narrative explanations remain model-generated and should be checked before visiting.
- The current implementation supports OpenAI-compatible Chat Completions providers with function calling. Provider-specific APIs may need an adapter.
- The feature is opt-in and requires the operator to configure an LLM key. No key is required for the existing catalogue MCP tools.

## Tests

```bash
cd backend
PYTHONPATH=. python -m pytest -q tests/test_ai_planner.py tests/test_mcp_server.py
```


## Conversational itinerary revision

The authenticated web endpoint also accepts an optional `current_plan` object. When present, the planner treats the request as an edit instruction rather than a new itinerary request. Existing stops are re-fetched by slug from the DUO API before the model sees them, and their exact catalogue identity is included in grounding validation. The web UI exposes a revision prompt below an AI-generated itinerary; revisions replace the preview only after the returned stops pass catalogue, activity-safety, duration, and budget checks. The original preview remains intact if validation fails. Saving is still a separate explicit action.
