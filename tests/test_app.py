"""Smoke tests for application construction and dashboard delivery."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health_endpoint_uses_injected_settings() -> None:
    """The health route should report the version passed to create_app."""
    settings = Settings(app_name="Test Weather API", app_version="9.9.9")
    application = create_app(settings)

    with TestClient(application) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "9.9.9"}
    assert application.title == "Test Weather API"


def test_expected_api_routes_are_registered() -> None:
    """Core endpoints should be present in the generated OpenAPI schema."""
    application = create_app(Settings())

    paths = application.openapi()["paths"]

    assert "/health" in paths
    assert "/geocode" in paths
    assert "/weather" in paths
    assert "/insights" in paths


def test_dashboard_is_served_by_the_application() -> None:
    """The dashboard page should be available without a separate frontend server."""
    application = create_app(Settings())

    with TestClient(application) as client:
        response = client.get("/dashboard")

    assert response.status_code == 200
    assert "Weather Insights" in response.text
    assert "searchForm" in response.text
    assert "Temperature trend" in response.text
