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
