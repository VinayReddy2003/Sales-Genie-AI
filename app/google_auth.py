"""Google OAuth with administrator-controlled access."""

import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode, urlsplit

import requests
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pydantic import BaseModel, Field
from sqlalchemy import select, delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import create_session, unauthorized, set_session_cookie
from app.auth_rate_limit import reserve_google_request
from app.auth_models import (
    AuthUser,
    GoogleAccessRequest,
    GoogleOAuthState,
    GoogleLoginHandoff,
)
from app.config import get_settings
from app.database import get_db

router = APIRouter(
    prefix="/api/auth/google",
    tags=["Google Authentication"],
)

STATE_COOKIE = "salesgenie_google_state"
HANDOFF_COOKIE = "salesgenie_google_handoff"
STATE_TTL = 600
HANDOFF_TTL = 60


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def configuration():
    settings = get_settings()

    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(503, "Google Sign-In is not configured")

    backend = urlsplit(settings.google_redirect_uri)
    frontend = urlsplit(settings.google_frontend_url)

    if (
        backend.hostname != frontend.hostname
        or backend.scheme != frontend.scheme
        or backend.scheme not in ("http", "https")
        or (
            backend.scheme == "http"
            and backend.hostname != "localhost"
        )
    ):
        raise HTTPException(503, "Invalid Google OAuth configuration")

    return settings


def secure_cookie(settings):
    return settings.google_redirect_uri.startswith("https://")


def redirect_frontend(settings, status):
    response = RedirectResponse(
        settings.google_frontend_url.rstrip("/")
        + "/?"
        + urlencode({"google_status": status}),
        status_code=303,
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    response.delete_cookie(
        STATE_COOKIE,
        path="/api/auth/google",
    )

    response.delete_cookie(HANDOFF_COOKIE, path="/")

    return response


@router.get("/start")
def start(request: Request, db: Session = Depends(get_db)):
    settings = configuration()
    reserve_google_request(db, request, "start")

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    now = int(time.time())

    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).decode().rstrip("=")

    db.execute(
        delete(GoogleOAuthState).where(
            GoogleOAuthState.expires_at <= now
        )
    )

    db.add(GoogleOAuthState(
        state_hash=digest(state),
        nonce=nonce,
        code_verifier=verifier,
        expires_at=now + STATE_TTL,
    ))

    db.commit()

    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }

    response = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urlencode(params),
        status_code=302,
    )

    response.set_cookie(
        STATE_COOKIE,
        state,
        max_age=STATE_TTL,
        httponly=True,
        secure=secure_cookie(settings),
        samesite="lax",
        path="/api/auth/google",
    )

    response.delete_cookie(HANDOFF_COOKIE, path="/")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response


@router.get("/callback")
def callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    db: Session = Depends(get_db),
):
    settings = configuration()
    reserve_google_request(db, request, "callback")
    cookie_state = request.cookies.get(STATE_COOKIE, "")

    if (
        not state
        or not cookie_state
        or not secrets.compare_digest(state.encode(), cookie_state.encode())
    ):
        return redirect_frontend(settings, "invalid_state")

    saved = db.execute(
        delete(GoogleOAuthState)
        .where(
            GoogleOAuthState.state_hash == digest(state),
            GoogleOAuthState.expires_at > int(time.time()),
        )
        .returning(
            GoogleOAuthState.nonce,
            GoogleOAuthState.code_verifier,
        )
    ).first()

    db.commit()

    if saved is None:
        return redirect_frontend(settings, "invalid_state")

    if error or not code:
        return redirect_frontend(settings, "cancelled")

    try:
        token_response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": saved.code_verifier,
            },
            timeout=15,
            allow_redirects=False,
        )

        token_response.raise_for_status()

        claims = id_token.verify_oauth2_token(
            token_response.json()["id_token"],
            GoogleRequest(),
            settings.google_client_id,
        )

        subject = claims.get("sub")
        email = claims.get("email")
        nonce = claims.get("nonce")

        if (
            not isinstance(subject, str)
            or not subject
            or len(subject) > 255
            or not isinstance(email, str)
            or not email
            or len(email) > 320
            or claims.get("email_verified") is not True
            or not isinstance(nonce, str)
            or not secrets.compare_digest(nonce, saved.nonce)
        ):
            return redirect_frontend(settings, "invalid_identity")

        name = str(claims.get("name") or email)[:255]

    except Exception:
        return redirect_frontend(settings, "authentication_failed")

    item = db.scalar(
        select(GoogleAccessRequest).where(
            GoogleAccessRequest.google_subject == subject
        )
    )

    if item is None:
        item = GoogleAccessRequest(
            google_subject=subject,
            email=email,
            name=name,
            status="pending",
            requested_at=int(time.time()),
        )

        db.add(item)

        try:
            db.commit()
        except IntegrityError:
            db.rollback()

        return redirect_frontend(settings, "pending")

    if item.status != "approved":
        return redirect_frontend(settings, item.status)

    locked = db.execute(
        update(GoogleAccessRequest)
        .where(
            GoogleAccessRequest.id == item.id,
            GoogleAccessRequest.status == "approved",
        )
        .values(email=email, name=name)
    )

    if locked.rowcount != 1:
        db.rollback()
        return redirect_frontend(settings, "access_denied")

    db.refresh(item)

    user = db.get(AuthUser, item.user_id)

    if user is None or not user.active or user.role != "sales":
        db.rollback()
        return redirect_frontend(settings, "access_denied")

    handoff = secrets.token_urlsafe(48)
    now = int(time.time())

    db.execute(
        delete(GoogleLoginHandoff).where(
            GoogleLoginHandoff.expires_at <= now
        )
    )

    db.add(GoogleLoginHandoff(
        token_hash=digest(handoff),
        user_id=user.id,
        expires_at=now + HANDOFF_TTL,
    ))

    db.commit()

    response = redirect_frontend(settings, "approved")

    response.set_cookie(
        HANDOFF_COOKIE,
        handoff,
        max_age=HANDOFF_TTL,
        httponly=True,
        secure=secure_cookie(settings),
        samesite="lax",
        path="/",
    )

    return response


class ExchangeRequest(BaseModel):
    handoff: str = Field(min_length=32, max_length=128)


@router.post("/exchange")
def exchange(
    body: ExchangeRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return consume_google_handoff(body.handoff, request, db)


def consume_google_handoff(token, request, db):
    configuration()
    reserve_google_request(db, request, "exchange")

    if not 32 <= len(token) <= 128:
        raise unauthorized()

    token_hash = digest(token)
    handoff = db.get(GoogleLoginHandoff, token_hash)

    if handoff is None:
        raise unauthorized()

    user_id = handoff.user_id

    locked = db.execute(
        update(GoogleAccessRequest)
        .where(
            GoogleAccessRequest.user_id == user_id,
            GoogleAccessRequest.status == "approved",
        )
        .values(status="approved")
    )

    if locked.rowcount != 1:
        db.rollback()
        raise unauthorized()

    consumed = db.execute(
        delete(GoogleLoginHandoff)
        .where(
            GoogleLoginHandoff.token_hash == token_hash,
            GoogleLoginHandoff.expires_at > int(time.time()),
        )
        .returning(GoogleLoginHandoff.user_id)
    ).first()

    if consumed is None:
        db.rollback()
        raise unauthorized()

    user = db.get(AuthUser, user_id)

    if user is None or not user.active or user.role != "sales":
        db.rollback()
        raise unauthorized()

    return create_session(db, user)


@router.post("/exchange/browser")
def browser_exchange(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    settings = configuration()
    frontend = urlsplit(settings.google_frontend_url)
    allowed_origin = f"{frontend.scheme}://{frontend.netloc}"

    if request.headers.get("origin") != allowed_origin:
        raise HTTPException(403, "Invalid browser origin")

    session = consume_google_handoff(
        request.cookies.get(HANDOFF_COOKIE, ""),
        request,
        db,
    )

    set_session_cookie(
        response,
        session["access_token"],
        request,
    )

    response.delete_cookie(
        HANDOFF_COOKIE,
        path="/",
        httponly=True,
        secure=secure_cookie(settings),
        samesite="lax",
    )

    response.headers["Cache-Control"] = "no-store"

    return {
        "username": session["username"],
        "role": session["role"],
    }
