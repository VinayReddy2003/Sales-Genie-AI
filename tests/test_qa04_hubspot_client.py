import httpx
import pytest

from unittest.mock import MagicMock, call
from app.integrations.hubspot import client as hubspot


@pytest.fixture
def setup_client(monkeypatch):
    token = MagicMock(return_value="mock-token")
    monkeypatch.setattr(hubspot, "access_token", token)

    transport = MagicMock()
    factory = MagicMock()
    factory.return_value.__enter__.return_value = transport

    monkeypatch.setattr(hubspot.httpx, "Client", factory)

    client = hubspot.HubSpotClient("qa-test-portal")
    return client, transport, token


def test_token_refresh_after_401(setup_client):
    client, transport, token = setup_client

    transport.request.side_effect = [
        httpx.Response(401),
        httpx.Response(200, json={"id": "123"})
    ]

    result = client.request("GET", "/test")

    assert result == {"id": "123"}
    assert transport.request.call_count == 2
    assert token.call_args_list == [
        call("qa-test-portal", force=False),
        call("qa-test-portal", force=True)
    ]


def test_repeated_401_stops_retrying(setup_client):
    client, transport, token = setup_client

    transport.request.return_value = httpx.Response(
        401, json={"message": "Unauthorized"}
    )

    with pytest.raises(hubspot.CRMError) as exc:
        client.request("GET", "/test")

    assert exc.value.status == 401
    assert transport.request.call_count == 2


@pytest.mark.parametrize("status", [207, 429, 503])
def test_provider_error_status(setup_client, status):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        status,
        headers={"Retry-After": "5"},
        json={
            "category": "TEST_ERROR",
            "message": "Simulated failure",
            "errors": [{
                "code": "TEST",
                "context": {},
                "message": "Mock error"
            }],
            "correlationId": "qa-test"
        }
    )

    with pytest.raises(hubspot.CRMError) as exc:
        client.request("POST", "/test")

    assert exc.value.status == status
    assert exc.value.retry_after == 5
    transport.request.assert_called_once()


def test_invalid_error_response(setup_client):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        500,
        content=b"Invalid response",
        headers={"Retry-After": "invalid"}
    )

    with pytest.raises(hubspot.CRMError) as exc:
        client.request("GET", "/test")

    assert exc.value.status == 500
    assert exc.value.retry_after == 0


def test_empty_success_response(setup_client):
    client, transport, _ = setup_client
    transport.request.return_value = httpx.Response(204)

    assert client.request("PATCH", "/test") == {}


def test_missing_remote_record(setup_client):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(404)

    assert client.get("contacts", "missing-id") is None


def test_record_permission_error(setup_client):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(403)

    with pytest.raises(hubspot.CRMError) as exc:
        client.get("contacts", "123")

    assert exc.value.status == 403


@pytest.mark.parametrize("cursor", [None, "next-page"])
def test_record_pagination(setup_client, cursor):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        200, json={"results": [{"id": "123"}]}
    )

    result = client.page("contacts", after=cursor)

    assert result["results"][0]["id"] == "123"

    params = transport.request.call_args.kwargs["params"]

    assert params["limit"] == 100

    if cursor is None:
        assert "after" not in params
    else:
        assert params["after"] == cursor


def test_update_record(setup_client):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        200, json={"id": "123"}
    )

    result = client.update(
        "contacts", "123", {"firstname": "QA"}
    )

    assert result["id"] == "123"

    args = transport.request.call_args.args
    kwargs = transport.request.call_args.kwargs

    assert args[0] == "PATCH"
    assert args[1].endswith("/contacts/123")
    assert kwargs["json"] == {
        "properties": {"firstname": "QA"}
    }


def test_confirmed_upsert(setup_client):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        200,
        json={
            "status": "COMPLETE",
            "results": [{"id": "123"}]
        }
    )

    result = client.upsert(
        "contacts", "qa-local-id", {"firstname": "QA"}
    )

    assert result["id"] == "123"

    body = transport.request.call_args.kwargs["json"]
    assert body["inputs"][0]["id"] == "qa-local-id"


@pytest.mark.parametrize("payload", [
    {"errors": [{"message": "Failure"}]},
    {"results": []},
    {"results": [{}]},
    {"status": "PENDING", "results": [{"id": "123"}]}
])
def test_unconfirmed_upsert_rejected(setup_client, payload):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        200, json=payload
    )

    with pytest.raises(
        RuntimeError,
        match="HubSpot did not confirm upsert"
    ):
        client.upsert("contacts", "qa-local-id", {})


@pytest.mark.parametrize(
    "unique, property_type, valid",
    [
        (True, "string", True),
        (False, "string", False),
        (True, "number", False)
    ]
)
def test_external_id_property(
    setup_client, unique, property_type, valid
):
    client, transport, _ = setup_client

    transport.request.return_value = httpx.Response(
        200,
        json={
            "hasUniqueValue": unique,
            "type": property_type
        }
    )

    if valid:
        assert client.validate_property("contacts") is None
    else:
        with pytest.raises(
            RuntimeError,
            match="External ID property must be unique text"
        ):
            client.validate_property("contacts")
