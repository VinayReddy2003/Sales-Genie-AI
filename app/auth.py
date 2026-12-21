"""Local demonstration authentication. No external CRM writes are enabled."""
import os
import secrets
import time
from dataclasses import dataclass
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth_rate_limit import (
    reserve_login_attempt,
    clear_successful_attempt,
    cleanup_expired_attempts,
)

from app.auth_models import AuthUser, AuthSession, GoogleAccessRequest

router = APIRouter(prefix='/api/auth', tags=['Authentication'])
bearer = HTTPBearer(auto_error=False)
passwords = PasswordHasher()
DUMMY_HASH = passwords.hash(secrets.token_urlsafe(32))
TTL = 3600
SESSION_COOKIE = 'salesgenie_session'


def set_session_cookie(response: Response, token: str, request: Request):
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=TTL,
        httponly=True,
        secure=request.url.scheme == 'https',
        samesite='lax',
        path='/',
    )


def clear_session_cookie(response: Response, request: Request):
    response.delete_cookie(
        key=SESSION_COOKIE,
        path='/',
        secure=request.url.scheme == 'https',
        httponly=True,
        samesite='lax',
    )

def signing_key():
    key = os.environ.get('SALESGENIE_JWT_SECRET', '')
    if len(key) < 32:
        raise RuntimeError('Set SALESGENIE_JWT_SECRET to a random secret of at least 32 characters.')
    return key

def unauthorized():
    return HTTPException(401, 'Invalid credentials or expired session', headers={'WWW-Authenticate': 'Bearer'})

class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr

@dataclass
class Identity:
    user: AuthUser
    jti: str

def identity(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
):
    # Prefer an explicitly supplied Bearer token. Never silently fall back
    # to a browser cookie when a supplied Bearer token is invalid.
    token = (
        credentials.credentials
        if credentials is not None
        else request.cookies.get(SESSION_COOKIE)
    )
    if not token:
        raise unauthorized()
    try:
        claims = jwt.decode(token, signing_key(), algorithms=['HS256'],
            issuer='salesgenie-local', audience='salesgenie-api',
            options={'require': ['sub', 'jti', 'iat', 'exp']})
        user_id = int(claims['sub'])
        jti = claims['jti']
        if not isinstance(jti, str):
            raise ValueError('Invalid session')
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized()
    session = db.get(AuthSession, jti)
    user = db.get(AuthUser, user_id)
    if not session or session.user_id != user_id or session.expires_at <= int(time.time()) or not user or not user.active:
        raise unauthorized()
    return Identity(user, jti)

def require_user(request: Request, who: Identity = Depends(identity)):
    path = request.url.path
    # Sales users can read/modify prospects, but cannot delete or run sensitive CRM operations.
    protected = (request.method == 'DELETE' or path.startswith('/api/crm/logs/')
        or (path.startswith('/api/crm/') and ('/sync/' in path or path.endswith('/sync'))))
    if protected and who.user.role != 'admin':
        raise HTTPException(403, 'Administrator access required')
    return who

def require_admin(who: Identity = Depends(identity)):
    if who.user.role != 'admin':
        raise HTTPException(403, 'Administrator access required')
    return who

def local_hubspot_disabled(who: Identity = Depends(require_admin)):
    # OAuth callbacks/webhooks need a separate, reviewed machine-authentication design.
    raise HTTPException(503, 'Live HubSpot integration disabled in the local authentication demo')

@router.post('/login')
def login(
    body: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    username = body.username.strip().lower()
    password = body.password.get_secret_value()

    cleanup_expired_attempts(db)

    reservation = reserve_login_attempt(
        db, request, username
    )

    if len(password) > 256:
        raise unauthorized()

    user = db.scalar(
        select(AuthUser).where(
            AuthUser.username == username
        )
    )

    try:
        valid = passwords.verify(
            user.password_hash if user else DUMMY_HASH,
            password,
        )
    except (VerificationError, InvalidHashError):
        valid = False

    if not valid or not user or not user.active:
        raise unauthorized()

    clear_successful_attempt(db, reservation)

    return create_session(db, user)


@router.post('/login/browser')
def browser_login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Authenticate the Streamlit browser without returning a JWT to it."""
    username = body.username.strip().lower()
    password = body.password.get_secret_value()

    cleanup_expired_attempts(db)
    reservation = reserve_login_attempt(db, request, username)

    if len(password) > 256:
        raise unauthorized()

    user = db.scalar(
        select(AuthUser).where(AuthUser.username == username)
    )

    try:
        valid = passwords.verify(
            user.password_hash if user else DUMMY_HASH,
            password,
        )
    except (VerificationError, InvalidHashError):
        valid = False

    if not valid or not user or not user.active:
        raise unauthorized()

    clear_successful_attempt(db, reservation)

    session_data = create_session(db, user)
    set_session_cookie(response, session_data['access_token'], request)

    # Deliberately do not return the JWT in the response body.
    return {
        'username': user.username,
        'role': user.role,
    }


def create_session(db: Session, user: AuthUser):
    if not user.active:
        raise unauthorized()
    now = int(time.time())
    jti = secrets.token_hex(32)
    token = jwt.encode({'sub': str(user.id), 'jti': jti, 'iat': now, 'exp': now + TTL,
        'iss': 'salesgenie-local', 'aud': 'salesgenie-api'}, signing_key(), algorithm='HS256')
    db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
    db.add(AuthSession(jti=jti, user_id=user.id, expires_at=now + TTL))
    db.commit()
    return {'access_token': token, 'token_type': 'bearer', 'expires_in': TTL,
            'username': user.username, 'role': user.role}

@router.get('/me')
def me(
    who: Identity = Depends(identity),
    db: Session = Depends(get_db),
):
    profile = {
        'username': who.user.username,
        'role': who.user.role,
    }

    google = db.scalar(
        select(GoogleAccessRequest).where(
            GoogleAccessRequest.user_id == who.user.id,
            GoogleAccessRequest.status == 'approved',
        )
    )

    if google is not None:
        profile.update({
            'display_name': google.name,
            'email': google.email,
            'authentication': 'Google',
        })

    return profile

@router.post('/logout')
def logout(
    request: Request,
    response: Response,
    who: Identity = Depends(identity),
    db: Session = Depends(get_db),
):
    db.execute(delete(AuthSession).where(AuthSession.jti == who.jti))
    db.commit()
    clear_session_cookie(response, request)
    return {'status': 'signed out'}
