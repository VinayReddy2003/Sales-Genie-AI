from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from frontend.components import api, session_auth


class StopExecution(Exception):
    pass


@pytest.fixture
def ui(monkeypatch):
    fake = SimpleNamespace(
        session_state={},
        context=SimpleNamespace(cookies={}),
        navigation=Mock(),
        Page=Mock(),
        error=Mock(),
        stop=Mock(side_effect=StopExecution),
    )

    monkeypatch.setattr(api, "st", fake)
    monkeypatch.setattr(session_auth, "st", fake)
    return fake


@pytest.mark.parametrize("storage", ["cookie", "session"])
def test_valid_session_restored(ui, monkeypatch, storage):
    if storage == "cookie":
        ui.context.cookies["salesgenie_session"] = "test-token"
    else:
        ui.session_state["salesgenie_token"] = "test-token"

    profile = {"username": "admin", "role": "admin"}
    backend = Mock(return_value=profile)
    monkeypatch.setattr(session_auth, "call", backend)

    assert api.get_session_token() == "test-token"
    assert session_auth.require_login() == profile
    backend.assert_called_once_with("GET", "/api/auth/me")
    ui.navigation.assert_not_called()


def test_missing_session_requires_login(ui, monkeypatch):
    backend = Mock()
    monkeypatch.setattr(session_auth, "call", backend)

    with pytest.raises(StopExecution):
        session_auth.require_login()

    backend.assert_not_called()
    ui.navigation.assert_called_once()


def test_expired_cookie_requires_login(ui, monkeypatch):
    ui.context.cookies["salesgenie_session"] = "expired-token"

    monkeypatch.setattr(
        session_auth, "call",
        Mock(side_effect=api.ApiError(
            "HTTP 401: Expired session", status_code=401
        ))
    )

    with pytest.raises(StopExecution):
        session_auth.require_login()

    ui.navigation.assert_called_once()


def test_backend_failure_blocks_access(ui, monkeypatch):
    ui.context.cookies["salesgenie_session"] = "test-token"

    monkeypatch.setattr(
        session_auth, "call",
        Mock(side_effect=api.ApiError("Backend unavailable"))
    )

    with pytest.raises(StopExecution):
        session_auth.require_login()

    ui.error.assert_called_once()
    ui.navigation.assert_not_called()
