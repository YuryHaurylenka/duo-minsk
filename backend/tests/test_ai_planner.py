import asyncio
import json

import pytest

from ai_planner import DatePlan, DatePlanner, PlannerConfigurationError


def test_planner_executes_catalogue_tool_and_rejects_ungrounded_stops():
    calls = []

    async def api_request(method, path, *, params=None, **kwargs):
        calls.append((method, path, params))
        return [{"slug": "quiet-cafe", "name": "Quiet Cafe", "price": "20 BYN"}]

    planner = DatePlanner(api_request, api_key="test-key")
    replies = iter([
        {
            "tool_calls": [{
                "id": "call_1",
                "function": {
                    "name": "search_places",
                    "arguments": json.dumps({"query": "тихое кафе", "limit": 5}),
                },
            }]
        },
        {
            "content": json.dumps({
                "title": "Спокойный вечер",
                "summary": "Начните с кофе и разговора.",
                "duration_minutes": 90,
                "budget_estimate": "Около 20 BYN",
                "stops": [{
                    "place_slug": "quiet-cafe",
                    "name": "Quiet Cafe",
                    "reason": "Тихая атмосфера для общения.",
                    "estimated_minutes": 90,
                    "price_note": "Около 20 BYN",
                }],
                "practical_notes": [],
            }, ensure_ascii=False)
        },
    ])

    async def complete(_messages):
        return next(replies)

    planner._complete = complete
    plan = asyncio.run(planner.plan("Спокойное свидание до 30 BYN"))

    assert isinstance(plan, DatePlan)
    assert plan.stops[0].place_slug == "quiet-cafe"
    assert calls == [("GET", "/api/places", {"q": "тихое кафе", "city": "minsk", "limit": 5})]


def test_planner_rejects_model_invented_place():
    planner = DatePlanner(lambda *args, **kwargs: None, api_key="test-key")
    plan = DatePlan.model_validate({
        "title": "Вечер",
        "summary": "Описание",
        "duration_minutes": 60,
        "budget_estimate": "Неизвестно",
        "stops": [{
            "place_slug": "made-up",
            "name": "Invented Venue",
            "reason": "Подходит",
            "estimated_minutes": 60,
        }],
    })
    with pytest.raises(RuntimeError, match="unverified place"):
        planner._validate_grounding(plan, [])


def test_planner_requires_provider_key():
    planner = DatePlanner(lambda *args, **kwargs: None, api_key="")
    with pytest.raises(PlannerConfigurationError, match="DUO_LLM_API_KEY"):
        asyncio.run(planner.plan("Свидание"))


def test_planner_can_return_no_stops_when_catalogue_has_no_match():
    planner = DatePlanner(lambda *args, **kwargs: None, api_key="test-key")

    async def complete(_messages):
        return {
            "content": json.dumps({
                "title": "Пока без подходящих мест",
                "summary": "По заданным ограничениям в каталоге не нашлось подходящих вариантов.",
                "duration_minutes": 60,
                "budget_estimate": "Не удалось оценить",
                "stops": [],
                "practical_notes": ["Попробуйте расширить бюджет или изменить интересы."],
            }, ensure_ascii=False)
        }

    planner._complete = complete
    plan = asyncio.run(planner.plan("Тихое место без физической нагрузки"))

    assert plan.stops == []
    assert "не нашлось" in plan.summary
