import secrets
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.auth import passwords
from app.auth_models import (
    AuthUser,
    AuthSession,
    GoogleAccessRequest,
)
from app.database import Base, get_db, make_engine


@pytest.fixture
def access_client(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "SALESGENIE_JWT_SECRET",
        secrets.token_hex(32),
    )

    engine = make_engine(
        f"sqlite:///{tmp_path / 'access.db'}"
    )
    Base.metadata.create_all(engine)

    password = secrets.token_urlsafe(24)

    with Session(engine) as db:
        for role in ("admin", "sales"):
            db.add(AuthUser(
                username=role,
                password_hash=passwords.hash(password),
                role=role,
                active=True,
            ))

        db.add(GoogleAccessRequest(
            google_subject="test-google-subject",
            email="qa@example.com",
            name="QA Test User",
            status="pending",
            requested_at=int(time.time()),
        ))

        db.commit()

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override

    try:
        with TestClient(app) as client:
            headers = {}

            for role in ("admin", "sales"):
                response = client.post(
                    "/api/auth/login",
                    json={
                        "username": role,
                        "password": password,
                    },
                )
                assert response.status_code == 200

                headers[role] = {
                    "Authorization": "Bearer " +
                    response.json()["access_token"]
                }

            yield client, headers, engine

    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


@pytest.mark.parametrize("method,path", [
    ("GET", "/api/access/requests"),
    ("POST", "/api/access/requests/1/approve"),
    ("POST", "/api/access/requests/1/reject"),
    ("POST", "/api/access/requests/1/revoke"),
])
def test_anonymous_access_denied(
    access_client, method, path
):
    client, _, _ = access_client
    assert client.request(
        method, path
    ).status_code == 401


@pytest.mark.parametrize("method,path", [
    ("GET", "/api/access/requests"),
    ("POST", "/api/access/requests/1/approve"),
    ("POST", "/api/access/requests/1/reject"),
    ("POST", "/api/access/requests/1/revoke"),
])
def test_sales_user_access_denied(
    access_client, method, path
):
    client, headers, _ = access_client

    assert client.request(
        method,
        path,
        headers=headers["sales"],
    ).status_code == 403


def test_admin_can_view_requests(access_client):
    client, headers, _ = access_client

    response = client.get(
        "/api/access/requests",
        headers=headers["admin"],
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["status"] == "pending"


def test_admin_can_approve(access_client):
    client, headers, engine = access_client

    response = client.post(
        "/api/access/requests/1/approve",
        headers=headers["admin"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approved"

    with Session(engine) as db:
        user = db.get(
            AuthUser, response.json()["user_id"]
        )

        assert user.active is True
        assert user.role == "sales"


def test_admin_can_reject(access_client):
    client, headers, _ = access_client

    response = client.post(
        "/api/access/requests/1/reject",
        headers=headers["admin"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["user_id"] is None


def test_duplicate_approval_denied(access_client):
    client, headers, _ = access_client
    path = "/api/access/requests/1/approve"

    assert client.post(
        path, headers=headers["admin"]
    ).status_code == 200

    assert client.post(
        path, headers=headers["admin"]
    ).status_code == 409


def test_missing_request(access_client):
    client, headers, _ = access_client

    assert client.post(
        "/api/access/requests/999/approve",
        headers=headers["admin"],
    ).status_code == 404


def test_revoke_invalidates_session(access_client):
    import jwt
    from app.auth import signing_key

    client, headers, engine = access_client

    response = client.post(
        "/api/access/requests/1/approve",
        headers=headers["admin"],
    )
    assert response.status_code == 200

    user_id = response.json()["user_id"]
    jti = secrets.token_hex(32)
    now = int(time.time())

    with Session(engine) as db:
        db.add(AuthSession(
            jti=jti,
            user_id=user_id,
            expires_at=now + 3600,
        ))
        db.commit()

    token = jwt.encode({
        "sub": str(user_id),
        "jti": jti,
        "iat": now,
        "exp": now + 3600,
        "iss": "salesgenie-local",
        "aud": "salesgenie-api",
    }, signing_key(), algorithm="HS256")

    google_headers = {
        "Authorization": "Bearer " + token
    }

    assert client.get(
        "/api/auth/me",
        headers=google_headers,
    ).status_code == 200

    response = client.post(
        "/api/access/requests/1/revoke",
        headers=headers["admin"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "revoked"

    assert client.get(
        "/api/auth/me",
        headers=google_headers,
    ).status_code == 401

    with Session(engine) as db:
        assert db.get(AuthUser, user_id).active is False
        assert db.get(AuthSession, jti) is None


def test_admin_can_reapprove(access_client):
    client, headers, _ = access_client

    first = client.post(
        "/api/access/requests/1/approve",
        headers=headers["admin"],
    )

    assert first.status_code == 200

    assert client.post(
        "/api/access/requests/1/revoke",
        headers=headers["admin"],
    ).status_code == 200

    second = client.post(
        "/api/access/requests/1/approve",
        headers=headers["admin"],
    )

    assert second.status_code == 200
    assert second.json()["status"] == "approved"
    assert second.json()["user_id"] == first.json()["user_id"]
