from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from agenith.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_live_health(client: TestClient) -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch("agenith.health.checks.check_storage", return_value=False)
@patch("agenith.health.checks.check_redis", return_value=False)
@patch("agenith.health.checks.check_database", return_value=False)
def test_live_health_unaffected_by_dependency_failures(
    _mock_db, _mock_redis, _mock_storage, client: TestClient
) -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch("agenith.health.checks.check_storage", return_value=True)
@patch("agenith.health.checks.check_redis", return_value=True)
@patch("agenith.health.checks.check_database", return_value=True)
def test_ready_health_all_ok(_mock_db, _mock_redis, _mock_storage, client: TestClient) -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": "ok", "redis": "ok", "storage": "ok"}


@pytest.mark.parametrize("failing_dep", ["database", "redis", "storage"])
def test_ready_health_reports_failing_dependency(failing_dep: str, client: TestClient) -> None:
    patches = {
        "database": patch("agenith.health.checks.check_database", return_value=failing_dep != "database"),
        "redis": patch("agenith.health.checks.check_redis", return_value=failing_dep != "redis"),
        "storage": patch("agenith.health.checks.check_storage", return_value=failing_dep != "storage"),
    }
    with patches["database"], patches["redis"], patches["storage"]:
        response = client.get("/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"][failing_dep] == "error"
    for dep, value in body["checks"].items():
        if dep != failing_dep:
            assert value == "ok"
