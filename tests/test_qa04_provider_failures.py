import httpx
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock
from fastapi import HTTPException

from app.routers import module5
from app.schemas.crm import CRMProvider


@pytest.fixture
def provider_setup(monkeypatch):
    settings = SimpleNamespace(
        hubspot_access_token="mock-test-token",
        salesforce_access_token="mock-test-token",
        salesforce_instance_url="https://demo.my.salesforce.com",
        salesforce_api_version="v60.0",
        crm_live_sync_enabled=True,
        crm_admin_key="mock-admin-key",
    )

    monkeypatch.setattr(
        module5, "get_settings", lambda: settings
    )

    transport = MagicMock()
    factory = MagicMock()
    factory.return_value.__enter__.return_value = transport

    monkeypatch.setattr(httpx, "Client", factory)

    return settings, transport


@pytest.mark.parametrize("status", [
    400, 401, 403, 429, 500, 503
])
def test_provider_http_failure(provider_setup, status):
    _, transport = provider_setup

    transport.request.return_value = httpx.Response(
        status, json={"message": "Simulated failure"}
    )

    with pytest.raises(HTTPException) as exc:
        module5._provider_write(
            CRMProvider.hubspot,
            "POST",
            "/crm/v3/objects/notes",
            {},
        )

    assert exc.value.status_code == 502
    assert exc.value.detail == (
        "CRM provider did not confirm write"
    )


@pytest.mark.parametrize("error", [
    httpx.ConnectError("Simulated connection failure"),
    httpx.ReadTimeout("Simulated timeout"),
])
def test_provider_network_failure(provider_setup, error):
    _, transport = provider_setup
    transport.request.side_effect = error

    with pytest.raises(HTTPException) as exc:
        module5._provider_write(
            CRMProvider.hubspot,
            "POST",
            "/crm/v3/objects/notes",
            {},
        )

    assert exc.value.status_code == 502
    assert exc.value.detail == "CRM provider request failed"


def test_invalid_provider_json(provider_setup):
    _, transport = provider_setup

    transport.request.return_value = httpx.Response(
        200, content=b"invalid JSON"
    )

    with pytest.raises(HTTPException) as exc:
        module5._provider_write(
            CRMProvider.hubspot,
            "POST",
            "/crm/v3/objects/notes",
            {},
        )

    assert exc.value.status_code == 502
    assert exc.value.detail == (
        "CRM provider returned invalid response"
    )


def test_missing_provider_credentials(provider_setup):
    settings, transport = provider_setup
    settings.hubspot_access_token = ""

    with pytest.raises(HTTPException) as exc:
        module5._provider_write(
            CRMProvider.hubspot,
            "POST",
            "/crm/v3/objects/notes",
            {},
        )

    assert exc.value.status_code == 503
    transport.request.assert_not_called()


def test_empty_success_response(provider_setup):
    _, transport = provider_setup
    transport.request.return_value = httpx.Response(204)

    result = module5._provider_write(
        CRMProvider.hubspot,
        "PATCH",
        "/crm/v3/objects/contacts/test-id",
        {},
    )

    assert result == {}


@pytest.mark.parametrize("provider", [
    CRMProvider.salesforce,
    CRMProvider.hubspot,
])
def test_provider_success(provider_setup, provider):
    _, transport = provider_setup

    transport.request.return_value = httpx.Response(
        201, json={"id": "mock-record-id"}
    )

    result = module5._provider_write(
        provider, "POST", "/test", {}
    )

    assert result["id"] == "mock-record-id"


def test_live_confirmation_required(provider_setup):
    with pytest.raises(HTTPException) as exc:
        module5._live_guard(False, False, None)

    assert exc.value.status_code == 400


@pytest.mark.parametrize("key", [None, "", "wrong-key"])
def test_invalid_admin_key(provider_setup, key):
    with pytest.raises(HTTPException) as exc:
        module5._live_guard(False, True, key)

    assert exc.value.status_code == 403


def test_dry_run_bypasses_live_guard(provider_setup):
    settings, transport = provider_setup
    settings.crm_live_sync_enabled = False

    assert module5._live_guard(True, False, None) is None
    transport.request.assert_not_called()


def test_valid_admin_key(provider_setup):
    assert module5._live_guard(
        False, True, "mock-admin-key"
    ) is None
