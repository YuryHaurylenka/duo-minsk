from sqlalchemy.exc import SQLAlchemyError
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app


def test_health():
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness_checks_database_and_reports_active_cities():
    class ReadyDatabase:
        def execute(self, statement):
            assert str(statement) == "SELECT 1"

        def scalar(self, statement):
            return 2

    def override_db():
        yield ReadyDatabase()

    app.dependency_overrides[get_db] = override_db
    try:
        response = TestClient(app).get("/api/health/ready")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "ok",
        "active_cities": 2,
    }


def test_readiness_returns_503_when_database_is_unavailable():
    class UnavailableDatabase:
        def execute(self, statement):
            raise SQLAlchemyError("database unavailable")

    def override_db():
        yield UnavailableDatabase()

    app.dependency_overrides[get_db] = override_db
    try:
        response = TestClient(app).get("/api/health/ready")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_liveness_does_not_depend_on_database():
    def unavailable_db():
        raise AssertionError("liveness must not request a database session")
        yield  # pragma: no cover

    app.dependency_overrides[get_db] = unavailable_db
    try:
        response = TestClient(app).get("/api/health")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_vite_assets_are_served(monkeypatch):
    """Vite bundles must be served as static files, not routed into the API."""
    from pathlib import Path

    assets_dir = Path(__file__).resolve().parents[2] / "public" / "assets"
    asset = next(assets_dir.iterdir())
    monkeypatch.chdir(assets_dir.parents[1])
    response = TestClient(app).get(f"/assets/{asset.name}")

    assert response.status_code == 200
    assert response.content
