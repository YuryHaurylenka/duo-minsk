from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.models.entities import City
from app.auth import require_user, require_match_user, AuthUser


USER_ID = uuid4()


def city_fixture(*, active=True):
    return City(
        slug="minsk",
        name="Minsk",
        name_localized="Минск",
        country_code="BY",
        country_name="Belarus",
        country_name_localized="Беларусь",
        timezone="Europe/Minsk",
        currency_code="BYN",
        default_language="ru",
        is_active=active,
    )


def make_client(db):
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[require_user] = lambda: AuthUser(
        id=USER_ID, email="catalog-contract@example.com"
    )
    app.dependency_overrides[require_match_user] = lambda: AuthUser(
        id=USER_ID, email="catalog-contract@example.com"
    )
    return TestClient(app)


def test_places_reject_unknown_city_without_querying_catalog():
    db = MagicMock()
    db.get.return_value = None
    client = make_client(db)
    try:
        response = client.get("/api/places?city=unknown")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["detail"] == "Город пока недоступен"
    db.scalars.assert_not_called()


def test_places_reject_limit_above_public_api_contract():
    db = MagicMock()
    client = make_client(db)
    try:
        response = client.get("/api/places?limit=251")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422
    db.get.assert_not_called()
    db.scalars.assert_not_called()


def test_events_reject_unknown_city_without_querying_events():
    db = MagicMock()
    db.get.return_value = None
    client = make_client(db)
    try:
        response = client.get("/api/events?city=unknown")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["detail"] == "Город пока недоступен"
    db.scalars.assert_not_called()


def test_events_contract_returns_source_and_verification_metadata():
    db = MagicMock()
    db.get.return_value = city_fixture()
    verified_at = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    event = SimpleNamespace(
        id=uuid4(),
        city_slug="minsk",
        title="Winter market",
        description="Seasonal event",
        category="Культура",
        venue="Upper Town",
        address="Минск",
        starts_at=datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc),
        ends_at=None,
        price_min=None,
        price_max=None,
        currency="BYN",
        image_url=None,
        ticket_url=None,
        source_url="https://example.test/event",
        status="scheduled",
        last_verified_at=verified_at,
    )
    db.scalars.return_value.all.return_value = [event]
    client = make_client(db)
    try:
        response = client.get("/api/events?city=minsk&day=2026-12-10")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["title"] == "Winter market"
    assert payload[0]["status"] == "scheduled"
    assert payload[0]["source_url"] == "https://example.test/event"
    assert datetime.fromisoformat(payload[0]["last_verified_at"].replace("Z", "+00:00")) == verified_at
    query = db.scalars.call_args.args[0]
    compiled = query.compile()
    bounds = [value for value in compiled.params.values() if isinstance(value, datetime)]
    assert any(value.astimezone(timezone.utc).isoformat() == "2026-12-09T21:00:00+00:00" for value in bounds)
    assert any(value.astimezone(timezone.utc).isoformat() == "2026-12-10T21:00:00+00:00" for value in bounds)
