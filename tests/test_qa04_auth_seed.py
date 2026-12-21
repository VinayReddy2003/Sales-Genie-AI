import sys
import runpy
import getpass
import secrets
import pytest

from unittest.mock import MagicMock
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import database
from app.auth import passwords
from app.auth_models import AuthUser


@pytest.fixture
def seed_setup(tmp_path, monkeypatch):
    engine = database.make_engine(
        f"sqlite:///{tmp_path / 'seed_test.db'}"
    )

    AuthUser.__table__.create(engine)

    monkeypatch.setattr(
        database, "get_engine", lambda: engine
    )

    prompt = MagicMock()
    monkeypatch.setattr(getpass, "getpass", prompt)

    def run_seed(username, role, entries):
        monkeypatch.setattr(
            sys, "argv",
            ["auth_seed.py", username, role]
        )

        prompt.reset_mock()
        prompt.side_effect = list(entries)

        runpy.run_module(
            "app.auth_seed", run_name="__main__"
        )

    yield engine, run_seed, prompt
    engine.dispose()


def users(engine):
    with Session(engine) as db:
        return db.scalars(select(AuthUser)).all()


@pytest.mark.parametrize("role", ["admin", "sales"])
def test_account_creation(seed_setup, role):
    engine, run_seed, _ = seed_setup
    pw = secrets.token_urlsafe(24)

    run_seed("  QA.User  ", role, [pw, pw])

    records = users(engine)

    assert len(records) == 1
    assert records[0].username == "qa.user"
    assert records[0].role == role
    assert records[0].active is True
    assert records[0].password_hash != pw

    assert passwords.verify(
        records[0].password_hash, pw
    )


@pytest.mark.parametrize("username", [
    "",
    "ab",
    "a" * 65,
    "qa user",
    "qa@user",
    "qa/user"
])
def test_invalid_username(seed_setup, username):
    engine, run_seed, prompt = seed_setup

    with pytest.raises(SystemExit, match="Use 3"):
        run_seed(username, "sales", [])

    prompt.assert_not_called()
    assert users(engine) == []


@pytest.mark.parametrize("length", [0, 11, 257])
def test_invalid_password_length(seed_setup, length):
    engine, run_seed, _ = seed_setup

    with pytest.raises(
        SystemExit, match="length is invalid"
    ):
        run_seed("qa_user", "sales", ["x" * length])

    assert users(engine) == []


@pytest.mark.parametrize("length", [12, 256])
def test_valid_password_boundary(seed_setup, length):
    engine, run_seed, _ = seed_setup
    pw = "x" * length

    run_seed("qa_user", "sales", [pw, pw])

    records = users(engine)
    assert len(records) == 1

    assert passwords.verify(
        records[0].password_hash, pw
    )


def test_password_confirmation_mismatch(seed_setup):
    engine, run_seed, _ = seed_setup

    with pytest.raises(
        SystemExit, match="Passwords do not match"
    ):
        run_seed(
            "qa_user", "sales",
            ["mock-password-one", "mock-password-two"]
        )

    assert users(engine) == []


def test_duplicate_account_rejected(seed_setup):
    engine, run_seed, _ = seed_setup
    pw = secrets.token_urlsafe(24)

    run_seed("qa_user", "sales", [pw, pw])

    original = users(engine)[0].password_hash

    with pytest.raises(
        SystemExit, match="Account already exists"
    ):
        run_seed(
            "QA_USER", "admin",
            ["another-password", "another-password"]
        )

    records = users(engine)

    assert len(records) == 1
    assert records[0].role == "sales"
    assert records[0].password_hash == original


@pytest.mark.parametrize("role", ["owner", "manager"])
def test_invalid_role(seed_setup, role):
    engine, run_seed, prompt = seed_setup

    with pytest.raises(SystemExit) as exc:
        run_seed("qa_user", role, [])

    assert exc.value.code == 2
    prompt.assert_not_called()
    assert users(engine) == []
