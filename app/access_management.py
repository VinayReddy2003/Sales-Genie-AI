"""Administrator-controlled Google account access."""

import secrets
import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete, update
from sqlalchemy.orm import Session

from app.auth import Identity, require_admin, passwords
from app.auth_models import (
    AuthUser,
    AuthSession,
    GoogleAccessRequest,
    GoogleLoginHandoff,
)
from app.database import get_db


router = APIRouter(
    prefix="/api/access",
    tags=["Access Management"],
    dependencies=[Depends(require_admin)],
)


def serialize_request(item):
    return {
        "id": item.id,
        "email": item.email,
        "name": item.name,
        "status": item.status,
        "user_id": item.user_id,
        "requested_at": item.requested_at,
        "reviewed_at": item.reviewed_at,
        "reviewed_by": item.reviewed_by,
    }


def transition(db, request_id, allowed, status, admin_id):
    result = db.execute(
        update(GoogleAccessRequest)
        .where(
            GoogleAccessRequest.id == request_id,
            GoogleAccessRequest.status.in_(allowed),
        )
        .values(
            status=status,
            reviewed_at=int(time.time()),
            reviewed_by=admin_id,
        )
    )

    if result.rowcount != 1:
        db.rollback()

        if db.get(GoogleAccessRequest, request_id) is None:
            raise HTTPException(404, "Access request not found")

        raise HTTPException(409, "Invalid status transition")

    return db.get(GoogleAccessRequest, request_id)


@router.get("/requests")
def list_requests(db: Session = Depends(get_db)):
    items = db.scalars(
        select(GoogleAccessRequest).order_by(
            GoogleAccessRequest.requested_at.desc()
        )
    ).all()

    return {
        "items": [serialize_request(item) for item in items]
    }


@router.post("/requests/{request_id}/approve")
def approve_request(
    request_id: int,
    admin: Identity = Depends(require_admin),
    db: Session = Depends(get_db),
):
    item = transition(
        db, request_id,
        ["pending", "rejected", "revoked"],
        "approved", admin.user.id,
    )

    if item.user_id is None:
        user = AuthUser(
            username="google_" + secrets.token_hex(20),
            password_hash=passwords.hash(
                secrets.token_urlsafe(48)
            ),
            role="sales",
            active=True,
        )

        db.add(user)
        db.flush()
        item.user_id = user.id

    else:
        user = db.get(AuthUser, item.user_id)

        if user is None or user.role != "sales":
            db.rollback()
            raise HTTPException(409, "Invalid linked account")

        user.active = True

    db.commit()
    db.refresh(item)

    return serialize_request(item)


@router.post("/requests/{request_id}/reject")
def reject_request(
    request_id: int,
    admin: Identity = Depends(require_admin),
    db: Session = Depends(get_db),
):
    item = transition(
        db, request_id,
        ["pending"],
        "rejected", admin.user.id,
    )

    db.commit()
    db.refresh(item)

    return serialize_request(item)


@router.post("/requests/{request_id}/revoke")
def revoke_request(
    request_id: int,
    admin: Identity = Depends(require_admin),
    db: Session = Depends(get_db),
):
    item = transition(
        db, request_id,
        ["approved"],
        "revoked", admin.user.id,
    )

    user = db.get(AuthUser, item.user_id)

    if user is None or user.role != "sales":
        db.rollback()
        raise HTTPException(409, "Invalid linked account")

    user.active = False

    db.execute(
        delete(GoogleLoginHandoff).where(
            GoogleLoginHandoff.user_id == user.id
        )
    )


    db.execute(
        delete(AuthSession).where(
            AuthSession.user_id == user.id
        )
    )

    db.commit()
    db.refresh(item)

    return serialize_request(item)
