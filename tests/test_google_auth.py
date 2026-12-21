import secrets
import time
from types import SimpleNamespace
from urllib.parse import urlsplit, parse_qs

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.main import app
from app.database import Base, get_db, make_engine
from app.auth import passwords
from app.auth_models import (
    AuthUser,
    GoogleAccessRequest,
    GoogleOAuthState,
    GoogleLoginHandoff,
)
from app import google_auth as oauth


@pytest.fixture
def google_client(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "SALESGENIE_JWT_SECRET",
        secrets.token_hex(32),
    )

    settings = SimpleNamespace(
        google_client_id="test-client-id",
        google_client_secret="test-client-secret",
        google_redirect_uri=(
            "http://localhost:8000/api/auth/google/callback"
        ),
        google_frontend_url="http://localhost:8501",
    )

    monkeypatch.setattr(
        oauth, "get_settings", lambda: settings
    )

    engine = make_engine(
        f"sqlite:///{tmp_path / 'google.db'}"
    )
    Base.metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override

    try:
        with TestClient(
            app,
            base_url="http://localhost:8000",
            follow_redirects=False,
        ) as client:
            yield client, engine, settings
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def test_google_not_configured(google_client):
    client, _, settings = google_client
    settings.google_client_id = ""

    response = client.get("/api/auth/google/start")
    assert response.status_code == 503


def test_google_start_redirect(google_client):
    client, engine, _ = google_client

    response = client.get("/api/auth/google/start")

    assert response.status_code == 302

    url = urlsplit(response.headers["location"])
    params = parse_qs(url.query)

    assert url.hostname == "accounts.google.com"
    assert params["response_type"] == ["code"]
    assert params["code_challenge_method"] == ["S256"]
    assert params["scope"] == ["openid email profile"]
    assert "state" in params
    assert "nonce" in params
    assert "HttpOnly" in response.headers["set-cookie"]

    with Session(engine) as db:
        saved = db.get(
            GoogleOAuthState,
            oauth.digest(params["state"][0]),
        )

        assert saved is not None
        assert saved.expires_at > int(time.time())


def test_callback_without_state(google_client):
    client, _, _ = google_client

    response = client.get(
        "/api/auth/google/callback?code=fake"
    )

    assert response.status_code == 303
    assert "invalid_state" in response.headers["location"]


def test_callback_wrong_state(google_client):
    client, _, _ = google_client

    client.get("/api/auth/google/start")

    response = client.get(
        "/api/auth/google/callback",
        params={"code": "fake", "state": "wrong"},
    )

    assert response.status_code == 303
    assert "invalid_state" in response.headers["location"]


def test_invalid_handoff(google_client):
    client, _, _ = google_client

    response = client.post(
        "/api/auth/google/exchange",
        json={"handoff": secrets.token_urlsafe(48)},
    )

    assert response.status_code == 401


def simulate_google_login(
    client, monkeypatch, **overrides
):
    response = client.get("/api/auth/google/start")
    assert response.status_code == 302

    params = parse_qs(
        urlsplit(response.headers["location"]).query
    )

    claims = {
        "sub": "google-test-user-001",
        "email": "qa@example.com",
        "email_verified": True,
        "name": "QA Test User",
        "nonce": params["nonce"][0],
    }

    claims.update(overrides)

    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"id_token": "mock-id-token"}

    monkeypatch.setattr(
        oauth.requests,
        "post",
        lambda *args, **kwargs: MockResponse(),
    )

    monkeypatch.setattr(
        oauth.id_token,
        "verify_oauth2_token",
        lambda *args, **kwargs: claims,
    )

    return client.get(
        "/api/auth/google/callback",
        params={
            "code": "mock-code",
            "state": params["state"][0],
        },
    )


def test_new_google_user_pending(
    google_client, monkeypatch
):
    client, engine, _ = google_client

    response = simulate_google_login(
        client, monkeypatch
    )

    assert response.status_code == 303
    assert "google_status=pending" in response.headers["location"]

    with Session(engine) as db:
        item = db.scalar(select(GoogleAccessRequest))

        assert item.status == "pending"
        assert item.user_id is None
        assert item.email == "qa@example.com"
        assert db.scalar(select(AuthUser)) is None
        assert db.scalar(select(GoogleLoginHandoff)) is None


@pytest.mark.parametrize("claims", [
    {"email_verified": False},
    {"nonce": "incorrect-nonce"},
    {"sub": ""},
    {"email": ""},
])
def test_invalid_google_identity(
    google_client, monkeypatch, claims
):
    client, engine, _ = google_client

    response = simulate_google_login(
        client, monkeypatch, **claims
    )

    assert response.status_code == 303
    assert "invalid_identity" in response.headers["location"]

    with Session(engine) as db:
        assert db.scalar(select(GoogleAccessRequest)) is None


def test_pending_user_cannot_sign_in(
    google_client, monkeypatch
):
    client, engine, _ = google_client

    simulate_google_login(client, monkeypatch)

    response = simulate_google_login(
        client, monkeypatch
    )

    assert "google_status=pending" in response.headers["location"]

    with Session(engine) as db:
        items = db.scalars(
            select(GoogleAccessRequest)
        ).all()

        assert len(items) == 1
        assert db.scalar(select(GoogleLoginHandoff)) is None


def approve_google_user(client, engine, monkeypatch):
    simulate_google_login(client, monkeypatch)

    password = secrets.token_urlsafe(24)

    with Session(engine) as db:
        db.add(AuthUser(
            username="admin",
            password_hash=passwords.hash(password),
            role="admin",
            active=True,
        ))
        db.commit()

        item = db.scalar(select(GoogleAccessRequest))
        request_id = item.id

    response = client.post(
        "/api/auth/login",
        json={
            "username": "admin",
            "password": password,
        },
    )

    assert response.status_code == 200

    headers = {
        "Authorization": "Bearer " +
        response.json()["access_token"]
    }

    response = client.post(
        f"/api/access/requests/{request_id}/approve",
        headers=headers,
    )

    assert response.status_code == 200

    return headers, request_id


def test_approved_google_user_login(
    google_client, monkeypatch
):
    client, engine, _ = google_client

    approve_google_user(client, engine, monkeypatch)

    response = simulate_google_login(
        client, monkeypatch
    )

    assert "google_status=approved" in response.headers["location"]

    handoff = client.cookies.get(oauth.HANDOFF_COOKIE)
    assert handoff

    response = client.post(
        "/api/auth/google/exchange",
        json={"handoff": handoff},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "sales"

    headers = {
        "Authorization": "Bearer " +
        response.json()["access_token"]
    }

    assert client.get(
        "/api/auth/me", headers=headers
    ).status_code == 200

    assert client.get(
        "/api/access/requests", headers=headers
    ).status_code == 403

    assert client.post(
        "/api/auth/google/exchange",
        json={"handoff": handoff},
    ).status_code == 401


def test_expired_google_handoff(
    google_client, monkeypatch
):
    client, engine, _ = google_client

    approve_google_user(client, engine, monkeypatch)
    simulate_google_login(client, monkeypatch)

    handoff = client.cookies.get(oauth.HANDOFF_COOKIE)
    assert handoff

    with Session(engine) as db:
        item = db.get(
            GoogleLoginHandoff,
            oauth.digest(handoff),
        )
        item.expires_at = int(time.time()) - 1
        db.commit()

    response = client.post(
        "/api/auth/google/exchange",
        json={"handoff": handoff},
    )

    assert response.status_code == 401


def test_revoked_google_handoff(
    google_client, monkeypatch
):
    client, engine, _ = google_client

    headers, request_id = approve_google_user(
        client, engine, monkeypatch
    )

    simulate_google_login(client, monkeypatch)

    handoff = client.cookies.get(oauth.HANDOFF_COOKIE)
    assert handoff

    response = client.post(
        f"/api/access/requests/{request_id}/revoke",
        headers=headers,
    )

    assert response.status_code == 200

    response = client.post(
        "/api/auth/google/exchange",
        json={"handoff": handoff},
    )

    assert response.status_code == 401

    with Session(engine) as db:
        assert db.get(
            GoogleLoginHandoff,
            oauth.digest(handoff),
        ) is None

    response = simulate_google_login(
        client, monkeypatch
    )

    assert "google_status=revoked" in response.headers["location"]


def test_google_callback_unicode_state(google_client):
    client, engine, settings = google_client
    client.get("/api/auth/google/start")

    response = client.get(
        "/api/auth/google/callback",
        params={"code": "invalid", "state": "invalid-é"},
    )

    assert response.status_code == 303
    assert "google_status=invalid_state" in response.headers["location"]


def test_google_callback_state_replay(google_client):
    client, engine, settings = google_client

    start = client.get("/api/auth/google/start")
    params = parse_qs(urlsplit(start.headers["location"]).query)
    state = params["state"][0]

    first = client.get(
        "/api/auth/google/callback",
        params={"state": state, "error": "access_denied"},
    )

    assert first.status_code == 303
    assert "google_status=cancelled" in first.headers["location"]

    client.cookies.set(
        oauth.STATE_COOKIE,
        state,
        path="/api/auth/google",
    )

    second = client.get(
        "/api/auth/google/callback",
        params={"state": state, "code": "replayed-code"},
    )

    assert second.status_code == 303
    assert "google_status=invalid_state" in second.headers["location"]


@pytest.mark.parametrize(
    "method,endpoint,expected,limit",
    [
        ("GET", "start", 302, 20),
        ("GET", "callback", 303, 30),
        ("POST", "exchange", 401, 30),
    ],
)
def test_google_request_rate_limit(
    google_client, monkeypatch, method, endpoint, expected, limit
):
    from app import auth_rate_limit

    client, _, _ = google_client

    settings = SimpleNamespace(
        google_start_limit=20,
        google_callback_limit=30,
        google_exchange_limit=30,
        google_window_seconds=60,
    )

    monkeypatch.setattr(
        auth_rate_limit, "get_settings", lambda: settings
    )

    current_time = int(time.time())

    monkeypatch.setattr(
        auth_rate_limit.time, "time", lambda: current_time
    )

    path = f"/api/auth/google/{endpoint}"

    kwargs = (
        {"json": {"handoff": secrets.token_urlsafe(48)}}
        if method == "POST" else {}
    )

    for _ in range(limit):
        response = client.request(method, path, **kwargs)
        assert response.status_code == expected

    blocked = client.request(method, path, **kwargs)

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) == 60

    monkeypatch.setattr(
        auth_rate_limit.time,
        "time",
        lambda: current_time + 61,
    )

    recovered = client.request(method, path, **kwargs)
    assert recovered.status_code == expected


def test_google_rate_limit_endpoint_isolation(
    google_client, monkeypatch
):
    from app import auth_rate_limit

    client, _, _ = google_client

    settings = SimpleNamespace(
        google_start_limit=2,
        google_callback_limit=2,
        google_exchange_limit=2,
        google_window_seconds=60,
    )

    monkeypatch.setattr(
        auth_rate_limit, "get_settings", lambda: settings
    )

    for _ in range(2):
        assert client.get(
            "/api/auth/google/start"
        ).status_code == 302

    assert client.get(
        "/api/auth/google/start"
    ).status_code == 429

    assert client.get(
        "/api/auth/google/callback"
    ).status_code == 303

    assert client.post(
        "/api/auth/google/exchange",
        json={"handoff": secrets.token_urlsafe(48)},
    ).status_code == 401



BROWSER_EXCHANGE = "/api/auth/google/exchange/browser"
BROWSER_ORIGIN = {"Origin": "http://localhost:8501"}


def test_google_browser_session_lifecycle(
    google_client, monkeypatch
):
    client, engine, _ = google_client
    approve_google_user(client, engine, monkeypatch)
    simulate_google_login(client, monkeypatch)

    response = client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    )

    assert response.status_code == 200
    assert response.json()["role"] == "sales"
    assert "access_token" not in response.json()

    cookie = client.cookies.get("salesgenie_session")
    assert cookie
    assert not client.cookies.get(oauth.HANDOFF_COOKIE)

    cookie_headers = response.headers.get_list("set-cookie")
    session_header = next(
        h for h in cookie_headers
        if h.startswith("salesgenie_session=")
    )

    assert "httponly" in session_header.lower()
    assert "samesite=lax" in session_header.lower()
    assert "max-age=3600" in session_header.lower()

    for _ in range(2):
        profile = client.get("/api/auth/me")
        assert profile.status_code == 200
        assert profile.json()["role"] == "sales"

    assert client.get("/api/access/requests").status_code == 403
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    assert client.get(
        "/api/auth/me",
        headers={"Cookie": "salesgenie_session=" + cookie},
    ).status_code == 401


def test_google_browser_handoff_replay(
    google_client, monkeypatch
):
    client, engine, _ = google_client
    approve_google_user(client, engine, monkeypatch)
    simulate_google_login(client, monkeypatch)

    handoff = client.cookies.get(oauth.HANDOFF_COOKIE)
    assert handoff

    assert client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    ).status_code == 200

    assert client.post(
        BROWSER_EXCHANGE,
        headers={
            **BROWSER_ORIGIN,
            "Cookie": oauth.HANDOFF_COOKIE + "=" + handoff,
        },
    ).status_code == 401


@pytest.mark.parametrize("headers", [
    {"Origin": "https://untrusted.example"},
    {},
])
def test_google_browser_origin_rejected(
    google_client, monkeypatch, headers
):
    client, engine, _ = google_client
    approve_google_user(client, engine, monkeypatch)
    simulate_google_login(client, monkeypatch)

    assert client.post(
        BROWSER_EXCHANGE, headers=headers
    ).status_code == 403

    assert not client.cookies.get("salesgenie_session")

    assert client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    ).status_code == 200


def test_google_browser_missing_handoff(google_client):
    client, _, _ = google_client

    assert client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    ).status_code == 401


def test_google_browser_expired_handoff(
    google_client, monkeypatch
):
    client, engine, _ = google_client
    approve_google_user(client, engine, monkeypatch)
    simulate_google_login(client, monkeypatch)

    handoff = client.cookies.get(oauth.HANDOFF_COOKIE)

    with Session(engine) as db:
        item = db.get(
            GoogleLoginHandoff, oauth.digest(handoff)
        )
        item.expires_at = int(time.time()) - 1
        db.commit()

    assert client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    ).status_code == 401

    assert not client.cookies.get("salesgenie_session")


def test_google_browser_revoked_handoff(
    google_client, monkeypatch
):
    client, engine, _ = google_client

    headers, request_id = approve_google_user(
        client, engine, monkeypatch
    )

    simulate_google_login(client, monkeypatch)

    assert client.post(
        f"/api/access/requests/{request_id}/revoke",
        headers=headers,
    ).status_code == 200

    assert client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    ).status_code == 401

    assert not client.cookies.get("salesgenie_session")


def test_google_browser_shared_rate_limit(
    google_client, monkeypatch
):
    from app import auth_rate_limit

    client, _, _ = google_client

    settings = SimpleNamespace(
        google_start_limit=20,
        google_callback_limit=30,
        google_exchange_limit=2,
        google_window_seconds=60,
    )

    monkeypatch.setattr(
        auth_rate_limit, "get_settings", lambda: settings
    )

    assert client.post(
        "/api/auth/google/exchange",
        json={"handoff": secrets.token_urlsafe(48)},
    ).status_code == 401

    assert client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    ).status_code == 401

    blocked = client.post(
        BROWSER_EXCHANGE, headers=BROWSER_ORIGIN
    )

    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
