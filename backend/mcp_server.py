"""DUO MCP server: expose the discovery API to AI assistants through MCP.

Run with: python -m mcp_server
Transport: stdio (Claude Desktop, Cursor, and other MCP hosts).
"""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import quote

import httpx
from mcp.server import MCPServer


server = MCPServer("DUO Minsk")
DEFAULT_API_URL = "https://minsk-date-ideas.vercel.app"
REQUEST_TIMEOUT = 12.0


def _api_base_url() -> str:
    return os.getenv("DUO_API_URL", DEFAULT_API_URL).rstrip("/")


def _headers(*, authenticated: bool = False) -> dict[str, str]:
    headers = {"Accept": "application/json"}
    token = os.getenv("DUO_ACCESS_TOKEN", "").strip()
    if authenticated:
        if not token:
            raise ValueError(
                "This tool needs DUO_ACCESS_TOKEN. Set it to your DUO access token "
                "in the MCP server environment; never paste it into a chat."
            )
        headers["Authorization"] = f"Bearer {token}"
    return headers


async def _api_request(
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    payload: dict[str, Any] | None = None,
    authenticated: bool = False,
) -> Any:
    """Call only the configured DUO API origin; tool inputs cannot choose a URL."""
    async with httpx.AsyncClient(
        base_url=_api_base_url(),
        timeout=REQUEST_TIMEOUT,
        follow_redirects=False,
        trust_env=False,
    ) as client:
        response = await client.request(
            method,
            path,
            params=params,
            json=payload,
            headers=_headers(authenticated=authenticated),
        )
        response.raise_for_status()
        return response.json()


@server.tool()
async def search_places(
    query: str,
    city_slug: str = "minsk",
    category: str | None = None,
    max_cost: float | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search DUO's verified place catalogue by name, description, or address."""
    clean_query = query.strip()
    if not clean_query:
        raise ValueError("query must not be empty")
    if len(clean_query) > 160:
        raise ValueError("query must be 160 characters or fewer")
    if not 1 <= limit <= 30:
        raise ValueError("limit must be between 1 and 30")
    if max_cost is not None and max_cost < 0:
        raise ValueError("max_cost must be zero or greater")
    params: dict[str, Any] = {"q": clean_query, "city": city_slug, "limit": limit}
    if category:
        params["category"] = category
    if max_cost is not None:
        params["max_cost"] = max_cost
    return await _api_request("GET", "/api/places", params=params)


@server.tool()
async def get_place_details(
    slug: str,
    city_slug: str = "minsk",
) -> dict[str, Any]:
    """Get full details, location, price guidance, safety notes, and photo attribution for a place."""
    if not slug.strip() or len(slug) > 180:
        raise ValueError("slug must contain 1–180 characters")
    return await _api_request(
        "GET", f"/api/places/{quote(slug, safe='')}", params={"city": city_slug}
    )


@server.tool()
async def list_upcoming_events(
    city_slug: str = "minsk",
    days: int = 30,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """List upcoming city events with dates, venues, prices, and ticket links."""
    if not 1 <= days <= 365:
        raise ValueError("days must be between 1 and 365")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    return await _api_request(
        "GET",
        "/api/events",
        params={"city": city_slug, "days": days, "limit": limit},
    )


@server.tool()
async def get_personalized_recommendations(
    interests: list[str] | None = None,
    avoid: list[str] | None = None,
    city_slug: str = "minsk",
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Get recommendations using the signed-in DUO user's saved preferences and activity.

    Requires DUO_ACCESS_TOKEN in the MCP server environment. Couple preferences are
    combined by DUO's backend; private votes and activity are never exposed directly.
    """
    if not 1 <= limit <= 12:
        raise ValueError("limit must be between 1 and 12")
    return await _api_request(
        "POST",
        "/api/recommendations",
        payload={
            "city_slug": city_slug,
            "interests": interests or [],
            "avoid": avoid or [],
            "limit": limit,
        },
        authenticated=True,
    )



@server.tool()
async def plan_date(
    request: str,
    city_slug: str = "minsk",
    constraints: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a catalogue-grounded date itinerary using an LLM and DUO tools.

    Requires DUO_LLM_API_KEY. Optional constraints may include budget,
    duration, interests, accessibility needs, and things to avoid.
    """
    from ai_planner import DatePlanner

    planner = DatePlanner(_api_request)
    plan = await planner.plan(
        request,
        city_slug=city_slug,
        constraints=constraints,
    )
    return plan.model_dump(mode="json")


if __name__ == "__main__":
    server.run(transport="stdio")
