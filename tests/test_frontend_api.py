from unittest.mock import Mock

import pytest
import requests

from frontend.components import api


@pytest.fixture
def transport(monkeypatch):
    monkeypatch.setattr(
        api, "API_URL", "http://backend:8000"
    )
    monkeypatch.setattr(
        api, "auth_headers",
        lambda: {"Authorization": "Bearer test-token"}
    )

    response = Mock()
    response.ok = True
    response.status_code = 200
    response.content = b'{"status":"ok"}'
    response.json.return_value = {"status": "ok"}
    response.headers = {}

    request = Mock(return_value=response)
    monkeypatch.setattr(api.requests, "request", request)

    return request, response


@pytest.mark.parametrize("path,timeout", [
    ("/health", 25),
    ("/api/leads", 25),
    ("/api/outreach/generate", 120),
])
def test_default_timeouts(transport, path, timeout):
    request, _ = transport

    api.request_api("GET", path)

    assert request.call_args.args == (
        "GET", "http://backend:8000" + path
    )
    assert request.call_args.kwargs["timeout"] == timeout


@pytest.mark.parametrize("timeout", [5, 20])
def test_custom_timeouts(transport, timeout):
    request, _ = transport

    api.request_api("GET", "/health", timeout=timeout)

    assert request.call_args.kwargs["timeout"] == timeout


def test_authentication_and_crm_headers(transport):
    request, _ = transport

    api.request_api(
        "POST",
        "/api/crm/sync/salesforce/1",
        headers={"X-CRM-Admin-Key": "test-key"},
        json={"dry_run": True},
        allow_redirects=True,
    )

    kwargs = request.call_args.kwargs

    assert kwargs["headers"]["Authorization"] == (
        "Bearer test-token"
    )
    assert kwargs["headers"]["X-CRM-Admin-Key"] == "test-key"
    assert kwargs["allow_redirects"] is False
    assert kwargs["json"] == {"dry_run": True}


@pytest.mark.parametrize("path", [
    "https://example.com",
    "//example.com",
    "api/leads",
])
def test_invalid_paths(transport, path):
    request, _ = transport

    with pytest.raises(ValueError):
        api.request_api("GET", path)

    request.assert_not_called()


def test_raw_response_preserved(transport):
    _, response = transport
    response.status_code = 403

    assert api.request_api("GET", "/health") is response


def test_successful_call(transport):
    assert api.call("GET", "/health") == {"status": "ok"}


def test_rate_limit_response(transport):
    _, response = transport

    response.ok = False
    response.status_code = 429
    response.headers = {"Retry-After": "60"}
    response.json.return_value = {
        "detail": "Too many requests"
    }

    with pytest.raises(api.ApiError) as exc:
        api.call("GET", "/health")

    assert exc.value.status_code == 429
    assert exc.value.retry_after == "60"


def test_backend_unavailable(transport):
    request, _ = transport
    request.side_effect = requests.ConnectionError("Offline")

    with pytest.raises(api.ApiError) as exc:
        api.call("GET", "/health")

    assert "Backend unavailable" in str(exc.value)
    assert "run_backend.bat" not in str(exc.value)
