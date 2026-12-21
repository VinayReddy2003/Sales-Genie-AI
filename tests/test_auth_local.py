import secrets
import pytest
import jwt
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.database import Base, get_db, make_engine
from app.auth import passwords
from app.auth_models import AuthUser
from app import models

@pytest.fixture
def auth_client(tmp_path, monkeypatch):
    monkeypatch.setenv('SALESGENIE_JWT_SECRET', secrets.token_hex(32))
    engine = make_engine(f'sqlite:///{tmp_path / "auth.db"}')
    Base.metadata.create_all(engine)
    password = secrets.token_urlsafe(20)
    with Session(engine) as db:
        for role in ('admin','sales'):
            db.add(AuthUser(username=role, password_hash=passwords.hash(password), role=role, active=True))
        db.commit()
    def override():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            yield client, password
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

def login(client, password, username='admin'):
    response = client.post('/api/auth/login',json={'username':username,'password':password})
    assert response.status_code == 200, response.text
    return {'Authorization':'Bearer '+response.json()['access_token']}

@pytest.mark.parametrize('method,path', [('GET','/api/leads'),('POST','/api/leads'),('GET','/api/scoring/model/status'),('GET','/api/crm/mappings/hubspot'),('GET','/api/interactions?lead_id=1'),('GET','/api/hubspot/status')])
def test_anonymous_denied(auth_client, method, path):
    client,_ = auth_client
    assert client.request(method,path,json={} if method=='POST' else None).status_code == 401

def test_login_and_logout(auth_client):
    client,pw = auth_client
    assert client.post('/api/auth/login',json={'username':'admin','password':'incorrect'}).status_code == 401
    assert client.post('/api/auth/login',json={'username':'missing','password':'incorrect'}).status_code == 401
    h = login(client,pw)
    assert client.get('/api/auth/me',headers=h).json()['role'] == 'admin'
    assert client.get('/api/leads',headers=h).status_code == 200
    assert client.post('/api/auth/logout',headers=h).status_code == 200
    assert client.get('/api/leads',headers=h).status_code == 401

def test_sales_and_admin_permissions(auth_client):
    client,pw = auth_client
    sales = login(client,pw,'sales')
    admin = login(client,pw)
    response = client.post('/api/leads',headers=sales,json={'company_name':'Auth QA Demo'})
    assert response.status_code == 201, response.text
    lid = response.json()['lead_id']
    assert client.delete(f'/api/leads/{lid}',headers=sales).status_code == 403
    assert client.get('/api/hubspot/status',headers=sales).status_code == 403
    assert client.get('/api/hubspot/status',headers=admin).status_code == 503
    assert client.delete(f'/api/leads/{lid}',headers=admin).status_code == 204

def test_invalid_token(auth_client):
    client,_ = auth_client
    assert client.get('/api/leads',headers={'Authorization':'Bearer invalid'}).status_code == 401


def test_login_account_rate_limit(auth_client):
    client, pw = auth_client

    for _ in range(5):
        response = client.post(
            '/api/auth/login',
            json={'username': 'admin', 'password': 'wrong'},
        )
        assert response.status_code == 401

    response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': pw},
    )

    assert response.status_code == 429
    assert int(response.headers['Retry-After']) > 0


def test_successful_login_preserves_failed_attempts(auth_client):
    client, pw = auth_client

    for _ in range(4):
        response = client.post(
            '/api/auth/login',
            json={'username': 'admin', 'password': 'wrong'},
        )
        assert response.status_code == 401

    for _ in range(3):
        login(client, pw)

    response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'wrong'},
    )
    assert response.status_code == 401

    response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': pw},
    )
    assert response.status_code == 429


def test_unknown_username_rate_limit(auth_client):
    client, _ = auth_client

    for _ in range(5):
        response = client.post(
            '/api/auth/login',
            json={'username': 'unknown-user', 'password': 'wrong'},
        )
        assert response.status_code == 401

    response = client.post(
        '/api/auth/login',
        json={'username': 'unknown-user', 'password': 'wrong'},
    )
    assert response.status_code == 429


def test_rate_limit_username_normalization(auth_client):
    client, _ = auth_client

    for username in ['admin', 'ADMIN', 'Admin', ' admin ', 'ADMIN ']:
        response = client.post(
            '/api/auth/login',
            json={'username': username, 'password': 'wrong'},
        )
        assert response.status_code == 401

    response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'wrong'},
    )
    assert response.status_code == 429


def test_rate_limit_expiration(auth_client, monkeypatch):
    from app import auth_rate_limit

    client, pw = auth_client
    current_time = auth_rate_limit.time.time()

    for _ in range(5):
        response = client.post(
            '/api/auth/login',
            json={'username': 'admin', 'password': 'wrong'},
        )
        assert response.status_code == 401

    monkeypatch.setattr(
        auth_rate_limit.time,
        'time',
        lambda: current_time + 901,
    )

    login(client, pw)


def test_rate_limit_client_address(auth_client):
    client, _ = auth_client

    for i in range(30):
        response = client.post(
            '/api/auth/login',
            json={
                'username': f'unknown-user-{i}',
                'password': 'wrong',
            },
        )
        assert response.status_code == 401

    response = client.post(
        '/api/auth/login',
        json={'username': 'another-user', 'password': 'wrong'},
    )
    assert response.status_code == 429


def test_concurrent_login_rate_limit(auth_client):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    client, _ = auth_client
    workers = 10
    barrier = Barrier(workers)

    def attempt(_):
        barrier.wait(timeout=15)

        response = client.post(
            '/api/auth/login',
            json={
                'username': 'admin',
                'password': 'wrong',
            },
        )

        return response.status_code

    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(attempt, range(workers)))

    print(f"\nConcurrent responses: {results}")
    print(f"HTTP 401: {results.count(401)}")
    print(f"HTTP 429: {results.count(429)}")

    assert results.count(401) == 5
    assert results.count(429) == 5


def test_successful_logins_do_not_exhaust_client_limit(auth_client):
    client, pw = auth_client

    for _ in range(35):
        response = client.post(
            '/api/auth/login',
            json={'username': 'admin', 'password': pw},
        )
        assert response.status_code == 200


def test_success_preserves_newer_attempt(tmp_path):
    from starlette.requests import Request
    from app.auth_rate_limit import (
        reserve_login_attempt,
        clear_successful_attempt,
        bucket_key,
    )
    from app.auth_models import LoginRateLimit

    engine = make_engine(
        f'sqlite:///{tmp_path / "rate_limit.db"}'
    )
    Base.metadata.create_all(engine)

    request = Request({
        'type': 'http',
        'client': ('127.0.0.1', 12345),
        'headers': [],
    })

    try:
        with Session(engine) as db:
            first = reserve_login_attempt(
                db, request, 'admin'
            )

        with Session(engine) as db:
            reserve_login_attempt(
                db, request, 'admin'
            )

        with Session(engine) as db:
            clear_successful_attempt(db, first)
            db.commit()

        with Session(engine) as db:
            account = db.get(
                LoginRateLimit,
                bucket_key('account', 'admin'),
            )
            client = db.get(
                LoginRateLimit,
                bucket_key('client', '127.0.0.1'),
            )

            assert account.attempts == 1
            assert client.attempts == 1

    finally:
        engine.dispose()


SENSITIVE_ENDPOINTS = [
    ("DELETE", "/api/leads/{lead_id}", "/api/leads/1"),
    ("POST", "/api/crm/sync/{provider}/{lead_id}",
     "/api/crm/sync/hubspot/1"),
    ("GET", "/api/crm/logs/{lead_id}", "/api/crm/logs/1"),
    ("POST", "/api/crm/activities/{activity_id}/sync/{provider}",
     "/api/crm/activities/1/sync/hubspot"),
    ("POST", "/api/crm/deal-stages/{lead_id}/sync/{provider}",
     "/api/crm/deal-stages/1/sync/hubspot"),
]


@pytest.mark.parametrize("method,template,path", SENSITIVE_ENDPOINTS)
def test_sensitive_endpoint_permissions(auth_client, method, template, path):
    client, pw = auth_client
    sales = login(client, pw, "sales")

    kwargs = {"json": {"dry_run": True}} if method == "POST" else {}

    anonymous = client.request(method, path, **kwargs)
    assert anonymous.status_code == 401

    denied = client.request(method, path, headers=sales, **kwargs)
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Administrator access required"


@pytest.mark.parametrize("method,template,path", SENSITIVE_ENDPOINTS)
def test_explicit_admin_dependency(method, template, path):
    from fastapi.routing import APIRoute
    from app.auth import require_admin
    from app.routers import leads, crm, module5

    registered_routes = [
        route
        for router in (leads.router, crm.router, module5.router)
        for route in router.routes
    ]

    routes = [
        route for route in registered_routes
        if isinstance(route, APIRoute)
        and route.path == template
        and method in route.methods
    ]

    assert len(routes) == 1
    assert any(
        dependency.call is require_admin
        for dependency in routes[0].dependant.dependencies
    )


def test_admin_and_sales_shared_lead_access(auth_client):
    client, pw = auth_client
    sales = login(client, pw, "sales")
    admin = login(client, pw)

    created = client.post(
        "/api/leads",
        headers=sales,
        json={"company_name": "Role Permission QA Demo"},
    )
    assert created.status_code == 201
    lead_id = created.json()["lead_id"]

    for headers in (sales, admin):
        assert client.get(
            f"/api/leads/{lead_id}", headers=headers
        ).status_code == 200

        assert client.get(
            "/api/analytics/summary", headers=headers
        ).status_code == 200

    updated = client.patch(
        f"/api/leads/{lead_id}",
        headers=sales,
        json={"company_name": "Updated QA Demo"},
    )
    assert updated.status_code == 200

    assert client.delete(
        f"/api/leads/{lead_id}", headers=sales
    ).status_code == 403

    assert client.get(
        f"/api/leads/{lead_id}", headers=admin
    ).status_code == 200

    assert client.delete(
        f"/api/leads/{lead_id}", headers=admin
    ).status_code == 204

def test_browser_login_sets_http_only_cookie_and_authenticates(auth_client):
    client, password = auth_client

    response = client.post(
        '/api/auth/login/browser',
        json={'username': 'admin', 'password': password},
    )

    assert response.status_code == 200
    assert response.json() == {'username': 'admin', 'role': 'admin'}
    assert 'access_token' not in response.json()

    cookie = response.headers.get('set-cookie', '').lower()
    assert 'salesgenie_session=' in cookie
    assert 'httponly' in cookie
    assert 'samesite=lax' in cookie

    # TestClient retains the cookie, simulating a subsequent browser request.
    profile = client.get('/api/auth/me')
    assert profile.status_code == 200
    assert profile.json()['username'] == 'admin'


def test_browser_login_rejects_invalid_credentials(auth_client):
    client, _ = auth_client

    response = client.post(
        '/api/auth/login/browser',
        json={'username': 'admin', 'password': 'incorrect'},
    )

    assert response.status_code == 401
    assert 'salesgenie_session' not in client.cookies


def test_browser_cookie_logout_invalidates_session(auth_client):
    client, password = auth_client

    login_response = client.post(
        '/api/auth/login/browser',
        json={'username': 'admin', 'password': password},
    )
    assert login_response.status_code == 200
    assert client.get('/api/auth/me').status_code == 200

    logout_response = client.post('/api/auth/logout')
    assert logout_response.status_code == 200

    cleared_cookie = logout_response.headers.get('set-cookie', '').lower()
    assert 'salesgenie_session=' in cleared_cookie
    assert 'max-age=0' in cleared_cookie or 'expires=' in cleared_cookie

    assert client.get('/api/auth/me').status_code == 401


def test_invalid_bearer_does_not_fall_back_to_valid_cookie(auth_client):
    client, password = auth_client

    response = client.post(
        '/api/auth/login/browser',
        json={'username': 'admin', 'password': password},
    )
    assert response.status_code == 200

    response = client.get(
        '/api/auth/me',
        headers={'Authorization': 'Bearer invalid'},
    )
    assert response.status_code == 401

    # Cookie-only authentication should still work.
    assert client.get('/api/auth/me').status_code == 200
