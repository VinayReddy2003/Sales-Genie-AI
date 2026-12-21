import time
import httpx
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock
from cryptography.fernet import Fernet
from sqlalchemy.orm import sessionmaker

from app.integrations.hubspot import oauth
from app.integrations.hubspot.models import (
    Base, Connection, make_engine
)


@pytest.fixture
def oauth_setup(tmp_path, monkeypatch):
    engine = make_engine(
        f"sqlite:///{tmp_path / 'oauth_test.db'}"
    )
    Base.metadata.create_all(engine)

    session = sessionmaker(
        engine, expire_on_commit=False
    )

    settings = SimpleNamespace(
        client_id="mock-client",
        client_secret="mock-secret",
        redirect_uri="http://localhost:8000/callback",
        allowed_portal="12345",
        encryption_key=Fernet.generate_key().decode()
    )

    monkeypatch.setattr(oauth, "Session", session)
    monkeypatch.setattr(oauth, "settings", settings)

    exchange = MagicMock(return_value={
        "hub_id": 12345,
        "access_token": "mock-access",
        "refresh_token": "mock-refresh",
        "expires_in": 3600,
        "scopes": list(oauth.SCOPES)
    })

    monkeypatch.setattr(oauth, "exchange", exchange)

    yield session, exchange
    engine.dispose()


def test_install_valid_account(oauth_setup):
    session, exchange = oauth_setup

    assert oauth.install("mock-code") == "12345"

    with session() as db:
        row = db.get(Connection, "12345")

        assert row is not None
        assert row.access_token != "mock-access"
        assert row.refresh_token != "mock-refresh"
        assert oauth.decrypt(row.access_token) == "mock-access"
        assert oauth.decrypt(row.refresh_token) == "mock-refresh"
        assert row.expires_at > time.time()


@pytest.mark.parametrize("failure, exception, message", [
    ("missing_portal", RuntimeError, "omitted hub_id"),
    ("wrong_portal", ValueError, "account is not allowed"),
    ("missing_scopes", ValueError, "Missing required CRM scopes")
])
def test_install_rejected(
    oauth_setup, failure, exception, message
):
    session, exchange = oauth_setup
    data = exchange.return_value

    if failure == "missing_portal":
        data.pop("hub_id")
    elif failure == "wrong_portal":
        data["hub_id"] = 99999
    else:
        data["scopes"] = []

    with pytest.raises(exception, match=message):
        oauth.install("mock-code")

    with session() as db:
        assert db.query(Connection).count() == 0


def test_reinstall_updates_existing_account(oauth_setup):
    session, exchange = oauth_setup

    oauth.install("first-code")

    exchange.return_value["access_token"] = "new-access"
    oauth.install("second-code")

    with session() as db:
        assert db.query(Connection).count() == 1
        row = db.get(Connection, "12345")
        assert oauth.decrypt(row.access_token) == "new-access"


def test_missing_connection(oauth_setup):
    with pytest.raises(
        RuntimeError, match="HubSpot is not connected"
    ):
        oauth.access_token("12345")


def test_cached_token_reused(oauth_setup):
    session, exchange = oauth_setup

    oauth.install("mock-code")
    exchange.reset_mock()

    assert oauth.access_token("12345") == "mock-access"
    exchange.assert_not_called()


@pytest.mark.parametrize("force", [True, False])
def test_token_refresh_and_rotation(oauth_setup, force):
    session, exchange = oauth_setup

    oauth.install("mock-code")

    if not force:
        with session.begin() as db:
            row = db.get(Connection, "12345")
            row.expires_at = time.time() - 1

    exchange.return_value.update({
        "access_token": "rotated-access",
        "refresh_token": "rotated-refresh"
    })
    exchange.reset_mock()

    assert oauth.access_token(
        "12345", force=force
    ) == "rotated-access"

    exchange.assert_called_once_with(
        grant_type="refresh_token",
        refresh_token="mock-refresh"
    )

    with session() as db:
        row = db.get(Connection, "12345")
        assert oauth.decrypt(row.refresh_token) == (
            "rotated-refresh"
        )


def test_refresh_preserves_existing_refresh_token(
    oauth_setup
):
    session, exchange = oauth_setup

    oauth.install("mock-code")

    exchange.return_value.pop("refresh_token")
    exchange.return_value["access_token"] = "new-access"

    assert oauth.access_token(
        "12345", force=True
    ) == "new-access"

    with session() as db:
        row = db.get(Connection, "12345")
        assert oauth.decrypt(row.refresh_token) == (
            "mock-refresh"
        )


def test_refresh_wrong_portal_rolls_back(oauth_setup):
    session, exchange = oauth_setup

    oauth.install("mock-code")

    exchange.return_value.update({
        "hub_id": 99999,
        "access_token": "wrong-access"
    })

    with pytest.raises(
        RuntimeError, match="OAuth portal mismatch"
    ):
        oauth.access_token("12345", force=True)

    with session() as db:
        row = db.get(Connection, "12345")
        assert oauth.decrypt(row.access_token) == (
            "mock-access"
        )


def test_refresh_failure_preserves_tokens(oauth_setup):
    session, exchange = oauth_setup

    oauth.install("mock-code")
    exchange.side_effect = RuntimeError("Mock OAuth failure")

    with pytest.raises(
        RuntimeError, match="Mock OAuth failure"
    ):
        oauth.access_token("12345", force=True)

    with session() as db:
        row = db.get(Connection, "12345")
        assert oauth.decrypt(row.access_token) == (
            "mock-access"
        )
        assert oauth.decrypt(row.refresh_token) == (
            "mock-refresh"
        )


@pytest.mark.parametrize("status", [400, 401, 429, 503])
def test_oauth_exchange_http_failure(
    monkeypatch, status
):
    transport = MagicMock()
    transport.post.return_value = httpx.Response(status)

    factory = MagicMock()
    factory.return_value.__enter__.return_value = transport

    monkeypatch.setattr(oauth.httpx, "Client", factory)

    monkeypatch.setattr(oauth, "settings", SimpleNamespace(
        client_id="mock-client",
        client_secret="mock-secret"
    ))

    with pytest.raises(
        RuntimeError,
        match=f"OAuth token request failed HTTP {status}"
    ):
        oauth.exchange(
            grant_type="authorization_code",
            code="mock-code"
        )

    transport.post.assert_called_once()


def test_oauth_exchange_success(monkeypatch):
    transport = MagicMock()
    transport.post.return_value = httpx.Response(
        200, json={"access_token": "mock-access"}
    )

    factory = MagicMock()
    factory.return_value.__enter__.return_value = transport

    monkeypatch.setattr(oauth.httpx, "Client", factory)

    monkeypatch.setattr(oauth, "settings", SimpleNamespace(
        client_id="mock-client",
        client_secret="mock-secret"
    ))

    assert oauth.exchange(
        grant_type="authorization_code",
        code="mock-code"
    ) == {"access_token": "mock-access"}
