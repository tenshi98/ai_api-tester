"""Pruebas de integración del tester de APIs."""
import pytest
from fastapi.testclient import TestClient

from server.application import app
from server.config import Settings
from server.dependencies import get_api_tester_service
from server.services.api_tester import (
    ApiRequestError,
    ApiTestError,
    ApiTestResult,
    ApiTesterService,
)


class FakeOllamaClient:
    """Doble del cliente de Ollama."""

    def generate(self, prompt: str, fallback: str) -> str:
        return "validación simulada"


class FakeApiTesterService:
    """Doble del tester con resultado o error configurables."""

    def __init__(self, result: ApiTestResult | None = None, error: Exception | None = None) -> None:
        self._result = result
        self._error = error

    def test(self, api_url: str, method: str, headers: str, payload: str, expected_fields: str) -> ApiTestResult:
        if self._error is not None:
            raise self._error
        assert self._result is not None
        return self._result


@pytest.fixture(autouse=True)
def _clear_dependency_overrides():
    yield
    app.dependency_overrides.clear()


def build_client(service: FakeApiTesterService) -> TestClient:
    app.dependency_overrides[get_api_tester_service] = lambda: service
    return TestClient(app)


FORM_DATA = {
    "api_url": "https://jsonplaceholder.typicode.com/posts/1",
    "method": "GET",
    "expected_fields": "userId, id, title, body",
}


def test_homepage_returns_html() -> None:
    with build_client(FakeApiTesterService(ApiTestResult(200, 12.5, "ok"))) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_static_assets_are_served() -> None:
    with build_client(FakeApiTesterService(ApiTestResult(200, 12.5, "ok"))) as client:
        assert client.get("/static/style.css").status_code == 200
        assert client.get("/static/script.js").status_code == 200


def test_api_test_returns_result() -> None:
    result = ApiTestResult(status_code=200, response_time_ms=42.5, validation="todo correcto")
    with build_client(FakeApiTesterService(result)) as client:
        response = client.post("/test_api/", data=FORM_DATA)
    assert response.status_code == 200
    assert response.json() == {
        "status_code": 200,
        "response_time_ms": 42.5,
        "validation": "todo correcto",
    }


def test_api_test_handles_external_failure() -> None:
    error = ApiRequestError("timeout")
    with build_client(FakeApiTesterService(error=error)) as client:
        response = client.post("/test_api/", data=FORM_DATA)
    assert response.status_code == 502
    assert "timeout" in response.json()["detail"]


def test_api_test_rejects_invalid_input() -> None:
    error = ApiTestError("Invalid JSON in headers")
    with build_client(FakeApiTesterService(error=error)) as client:
        response = client.post("/test_api/", data=FORM_DATA)
    assert response.status_code == 400
    assert "Invalid JSON" in response.json()["detail"]


def test_api_test_requires_url() -> None:
    with build_client(FakeApiTesterService(ApiTestResult(200, 1.0, "ok"))) as client:
        response = client.post("/test_api/", data={})
    assert response.status_code == 422


def test_service_rejects_private_urls() -> None:
    service = ApiTesterService(FakeOllamaClient(), Settings(allow_private_urls=False))
    with pytest.raises(ApiTestError):
        service.test("http://127.0.0.1:8000", "GET", "", "", "")


def test_service_rejects_invalid_json() -> None:
    service = ApiTesterService(FakeOllamaClient(), Settings(allow_private_urls=False))
    with pytest.raises(ApiTestError):
        service.test("http://127.0.0.1:8000", "GET", "{invalid", "", "")


def test_service_rejects_unsupported_method() -> None:
    service = ApiTesterService(FakeOllamaClient(), Settings(allow_private_urls=False))
    with pytest.raises(ApiTestError):
        service.test("http://127.0.0.1:8000", "PUT", "", "", "")
