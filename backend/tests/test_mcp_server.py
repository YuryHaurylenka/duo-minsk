import asyncio
from unittest.mock import AsyncMock

import pytest

import mcp_server


def test_search_places_calls_only_the_duo_catalogue_api(monkeypatch):
    request = AsyncMock(return_value=[{"slug": "quiet-cafe"}])
    monkeypatch.setattr(mcp_server, "_api_request", request)

    result = asyncio.run(
        mcp_server.search_places(
            query="тихое кафе", city_slug="minsk", category="Кофейни",
            max_cost=40, limit=5,
        )
    )

    assert result == [{"slug": "quiet-cafe"}]
    request.assert_awaited_once_with(
        "GET",
        "/api/places",
        params={
            "q": "тихое кафе", "city": "minsk", "limit": 5,
            "category": "Кофейни", "max_cost": 40,
        },
    )


def test_search_places_rejects_empty_query_before_network(monkeypatch):
    request = AsyncMock()
    monkeypatch.setattr(mcp_server, "_api_request", request)

    with pytest.raises(ValueError, match="must not be empty"):
        asyncio.run(mcp_server.search_places(query="   "))

    request.assert_not_awaited()


def test_event_tool_validates_bounds(monkeypatch):
    request = AsyncMock()
    monkeypatch.setattr(mcp_server, "_api_request", request)

    with pytest.raises(ValueError, match="days must be between"):
        asyncio.run(mcp_server.list_upcoming_events(days=400))

    request.assert_not_awaited()


def test_personalized_recommendations_never_accepts_token_as_tool_input(monkeypatch):
    request = AsyncMock(return_value=[])
    monkeypatch.setattr(mcp_server, "_api_request", request)

    result = asyncio.run(
        mcp_server.get_personalized_recommendations(interests=["Кофейни"])
    )

    assert result == []
    request.assert_awaited_once()
    assert request.await_args.kwargs["authenticated"] is True
    assert "token" not in request.await_args.kwargs["payload"]


def test_authenticated_header_requires_environment_token(monkeypatch):
    monkeypatch.delenv("DUO_ACCESS_TOKEN", raising=False)

    with pytest.raises(ValueError, match="DUO_ACCESS_TOKEN"):
        mcp_server._headers(authenticated=True)


def test_authenticated_header_reads_token_only_from_environment(monkeypatch):
    monkeypatch.setenv("DUO_ACCESS_TOKEN", "test-token")

    assert mcp_server._headers(authenticated=True) == {
        "Accept": "application/json",
        "Authorization": "Bearer test-token",
    }
