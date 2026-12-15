"""Database-backed protection against repeated login attempts."""

import hashlib
import time

from fastapi import HTTPException, Request
from sqlalchemy import delete, case, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.orm import Session

from app.auth_models import LoginRateLimit
from app.config import get_settings


def bucket_key(scope: str, value: str) -> str:
    digest = hashlib.sha256(value.encode()).hexdigest()
    return f"{scope}:{digest}"


def reserve_bucket(db: Session, key: str, limit: int,
                   now: int, window: int):
    table = LoginRateLimit.__table__
    dialect = db.get_bind().dialect.name

    if dialect == "sqlite":
        insert = sqlite_insert
    elif dialect == "postgresql":
        insert = postgres_insert
    else:
        raise RuntimeError("Unsupported rate-limit database")

    expired = table.c.expires_at <= now

    stmt = insert(table).values(
        key=key,
        attempts=1,
        expires_at=now + window,
    )

    stmt = stmt.on_conflict_do_update(
        index_elements=[table.c.key],
        set_={
            "attempts": case(
                (expired, 1),
                else_=table.c.attempts + 1,
            ),
            "expires_at": case(
                (expired, now + window),
                else_=table.c.expires_at,
            ),
        },
        where=expired | (table.c.attempts < limit),
    ).returning(table.c.expires_at, table.c.attempts)

    return db.execute(stmt).one_or_none()


def reserve_login_attempt(db: Session, request: Request,
                          username: str) -> dict:
    settings = get_settings()
    now = int(time.time())
    window = settings.login_window_seconds

    client = request.client.host if request.client else "unknown"

    account_key = bucket_key("account", username)
    client_key = bucket_key("client", client)

    buckets = [
        (client_key, settings.login_client_limit),
        (account_key, settings.login_account_limit),
    ]

    reservations = {}

    for key, limit in buckets:
        reserved = reserve_bucket(
            db, key, limit, now, window
        )

        if reserved is None:
            record = db.get(LoginRateLimit, key)
            retry_after = max(
                1, record.expires_at - now
            ) if record else window

            db.rollback()

            raise HTTPException(
                status_code=429,
                detail="Too many login attempts. Try again later.",
                headers={"Retry-After": str(retry_after)},
            )

        reservations[key] = tuple(reserved)

    db.commit()

    return {
        "account_key": account_key,
        "client_key": client_key,
        "reservations": reservations,
    }


def clear_successful_attempt(db: Session, reservation: dict):
    table = LoginRateLimit.__table__

    client_key = reservation["client_key"]
    account_key = reservation["account_key"]

    client_expiry, _ = reservation["reservations"][client_key]
    account_expiry, _ = (
        reservation["reservations"][account_key]
    )

    db.execute(
        update(table)
        .where(
            table.c.key == client_key,
            table.c.expires_at == client_expiry,
            table.c.attempts > 0,
        )
        .values(attempts=table.c.attempts - 1)
    )

    db.execute(
        update(table)
        .where(
            table.c.key == account_key,
            table.c.expires_at == account_expiry,
            table.c.attempts > 0,
        )
        .values(attempts=table.c.attempts - 1)
    )


def cleanup_expired_attempts(db: Session):
    db.execute(
        delete(LoginRateLimit).where(
            LoginRateLimit.expires_at <= int(time.time())
        )
    )
    db.commit()


def reserve_google_request(
    db: Session, request: Request, endpoint: str
):
    settings = get_settings()

    limits = {
        "start": settings.google_start_limit,
        "callback": settings.google_callback_limit,
        "exchange": settings.google_exchange_limit,
    }

    cleanup_expired_attempts(db)

    now = int(time.time())
    window = settings.google_window_seconds
    client = request.client.host if request.client else "unknown"
    key = bucket_key(f"google-{endpoint}", client)

    reserved = reserve_bucket(
        db, key, limits[endpoint], now, window
    )

    if reserved is None:
        record = db.get(LoginRateLimit, key)
        retry_after = (
            max(1, record.expires_at - now)
            if record else window
        )

        db.rollback()

        raise HTTPException(
            status_code=429,
            detail="Too many Google sign-in requests. Try again later.",
            headers={
                "Retry-After": str(retry_after),
                "Cache-Control": "no-store",
            },
        )

    db.commit()
