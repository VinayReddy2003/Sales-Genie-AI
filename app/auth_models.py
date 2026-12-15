from sqlalchemy import Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class AuthUser(Base):
    __tablename__ = 'auth_users'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

class AuthSession(Base):
    __tablename__ = 'auth_sessions'
    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('auth_users.id', ondelete='CASCADE'), nullable=False)
    expires_at: Mapped[int] = mapped_column(Integer, nullable=False)


class GoogleAccessRequest(Base):
    __tablename__ = 'google_access_requests'

    id: Mapped[int] = mapped_column(primary_key=True)
    google_subject: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(320), nullable=False
    )
    name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(16), default='pending', nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey('auth_users.id', ondelete='SET NULL'),
        unique=True, nullable=True
    )
    requested_at: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    reviewed_at: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    reviewed_by: Mapped[int | None] = mapped_column(
        ForeignKey('auth_users.id', ondelete='SET NULL'),
        nullable=True
    )


class GoogleOAuthState(Base):
    __tablename__ = 'google_oauth_states'

    state_hash: Mapped[str] = mapped_column(
        String(64), primary_key=True
    )
    nonce: Mapped[str] = mapped_column(
        String(128), nullable=False
    )
    code_verifier: Mapped[str] = mapped_column(
        String(128), nullable=False
    )
    expires_at: Mapped[int] = mapped_column(
        Integer, nullable=False
    )


class GoogleLoginHandoff(Base):
    __tablename__ = 'google_login_handoffs'

    token_hash: Mapped[str] = mapped_column(
        String(64), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey('auth_users.id', ondelete='CASCADE'),
        nullable=False
    )
    expires_at: Mapped[int] = mapped_column(
        Integer, nullable=False
    )


class LoginRateLimit(Base):
    __tablename__ = 'login_rate_limits'

    key: Mapped[str] = mapped_column(
        String(80), primary_key=True
    )
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    expires_at: Mapped[int] = mapped_column(
        Integer, nullable=False, index=True
    )
