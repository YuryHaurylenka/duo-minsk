# DUO MCP server

DUO exposes a local [Model Context Protocol](https://modelcontextprotocol.io/) server so an AI assistant can use the live city catalogue as tools instead of scraping pages or guessing venue details.

## Tools

| Tool | Purpose | Authentication |
|---|---|---|
| `search_places` | Search by name, description, address, category, and max cost | Public catalogue |
| `get_place_details` | Read a place's full details and photo attribution | Public catalogue |
| `list_upcoming_events` | Discover events with dates, venues, and ticket links | Public catalogue |
| `get_personalized_recommendations` | Rank places using saved user/couple preferences and activity | DUO access token |
| `plan_date` | Build a catalogue-grounded itinerary through bounded LLM tool calling | LLM provider key |

The server is read-only. It cannot book, purchase, cast Match votes, change favourites, or modify account data. The AI planner returns a proposed itinerary; it does not persist it.

## Install and run

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
PYTHONPATH=backend python -m mcp_server
```

The server uses the MCP **stdio** transport, which is suitable for local MCP hosts such as Claude Desktop and Cursor.

## Claude Desktop example

Add the following to the MCP server configuration. Replace the paths with the absolute path to this repository and its virtual environment:

```json
{
  "mcpServers": {
    "duo-minsk": {
      "command": "/absolute/path/to/duo-minsk/.venv/bin/python",
      "args": ["-m", "mcp_server"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/duo-minsk/backend",
        "DUO_API_URL": "https://minsk-date-ideas.vercel.app"
      }
    }
  }
}
```

Restart the MCP host. The assistant should discover the five DUO tools automatically.

## Personalized recommendations

The public catalogue tools work without credentials. The AI planner additionally requires `DUO_LLM_API_KEY`; see [AI Date Planner](AI_DATE_PLANNER.md) for provider configuration and grounding guarantees. The web application's AI planner uses the authenticated FastAPI endpoint and the same provider configuration. To enable the personalized tool, add `DUO_ACCESS_TOKEN` to the MCP server's local environment. Use a short-lived access token from your own DUO session and keep it outside source control. Do not put it in the MCP tool arguments, chat messages, or repository configuration.

The token is sent only to the configured DUO API origin over HTTPS. The MCP server disables redirects and does not allow tool inputs to select arbitrary URLs. The recommendation endpoint applies DUO's normal authentication and database role boundaries.

## Development and testing

Run the MCP tool contract tests with the backend test suite:

```bash
cd backend
PYTHONPATH=. python -m pytest -q
```

The tests mock the HTTP boundary; they do not require a live DUO account or modify production data.

## Architecture

```text
AI host (Claude / Cursor / MCP client)
              |
          MCP stdio
              |
      Python MCP server
              |
       HTTPS + httpx
              |
         DUO FastAPI
              |
     PostgreSQL + RLS
```

The MCP server is an adapter over the existing API, not a second data-access layer. Authentication, recommendation logic, and private-data access remain in DUO's backend.
