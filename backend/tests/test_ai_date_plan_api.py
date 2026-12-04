from types import SimpleNamespace

import pytest

from app.main import app


def test_ai_date_plan_requires_llm_configuration(client, monkeypatch):
    monkeypatch.delenv("DUO_LLM_API_KEY", raising=False)
    response = client.post(
        "/api/ai/date-plan",
        json={"request": "Спокойное свидание до 50 BYN", "city_slug": "minsk"},
    )
    assert response.status_code == 503
    assert "не настроен" in response.json()["detail"]


def test_ai_date_plan_returns_structured_plan(client, monkeypatch):
    import ai_planner

    class FakePlanner:
        def __init__(self, api_request, **kwargs):
            self.api_request = api_request

        async def plan(self, request, *, city_slug, constraints):
            assert request == "Романтический вечер"
            assert city_slug == "minsk"
            assert constraints["budget_limit"] == 80
            return SimpleNamespace(
                model_dump=lambda mode: {
                    "title": "Тихий вечер",
                    "summary": "Неспешный маршрут для двоих.",
                    "duration_minutes": 120,
                    "budget_estimate": "До 80 BYN",
                    "stops": [{
                        "place_slug": "quiet-cafe",
                        "name": "Quiet Cafe",
                        "reason": "Спокойная атмосфера.",
                        "estimated_minutes": 90,
                        "price_note": "Стоимость уточнить",
                    }],
                    "practical_notes": [],
                }
            )

    monkeypatch.setattr(ai_planner, "DatePlanner", FakePlanner)
    response = client.post(
        "/api/ai/date-plan",
        json={
            "request": "Романтический вечер",
            "city_slug": "minsk",
            "constraints": {"budget_limit": 80},
        },
    )
    assert response.status_code == 200
    assert response.json()["stops"][0]["place_slug"] == "quiet-cafe"


def test_ai_date_plan_rejects_empty_prompt(client):
    response = client.post(
        "/api/ai/date-plan",
        json={"request": "", "city_slug": "minsk"},
    )
    assert response.status_code == 422
