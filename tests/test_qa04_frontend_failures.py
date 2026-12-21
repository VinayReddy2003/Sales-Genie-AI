import pytest

from unittest.mock import MagicMock, Mock

from frontend.components import (
    api,
    session_auth,
    google_signin,
    browser_login,
    style
)


class StopExecution(Exception):
    pass


class RerunExecution(Exception):
    pass


@pytest.fixture
def ui(monkeypatch):
    fake = MagicMock()

    fake.session_state = {
        "salesgenie_token": "mock-session"
    }

    fake.query_params = {}
    fake.context.cookies = {}

    fake.columns.side_effect = lambda spec: [
        MagicMock()
        for _ in range(
            spec if isinstance(spec, int) else len(spec)
        )
    ]

    fake.button.return_value = False
    fake.stop.side_effect = StopExecution
    fake.rerun.side_effect = RerunExecution

    for module in [
        api,
        session_auth,
        google_signin,
        browser_login,
        style
    ]:
        monkeypatch.setattr(module, "st", fake)

    return fake


@pytest.mark.parametrize("user, label", [
    (
        {"username": "admin", "role": "admin"},
        "Administrator"
    ),
    (
        {"username": "sales", "role": "sales"},
        "Sales User"
    ),
    (
        {
            "username": "google-user",
            "display_name": "QA Google User",
            "email": "qa@example.org",
            "authentication": "Google",
            "role": "sales"
        },
        "Sales User"
    ),
    (
        {
            "username": "google-user",
            "authentication": "Google",
            "role": "sales"
        },
        "Sales User"
    )
])
def test_account_profile_and_role(ui, user, label):
    session_auth.account_sidebar(user)

    ui.caption.assert_any_call(label)
    ui.success.assert_called_with("Active")

    if user["role"] == "admin":
        ui.page_link.assert_called_once()
    else:
        ui.page_link.assert_not_called()

    if user.get("authentication") == "Google":
        ui.text.assert_any_call(
            user.get("email") or "Not available"
        )
        ui.text.assert_any_call("Google")
    else:
        ui.text.assert_any_call(user["username"])


@pytest.mark.parametrize("status", [
    200, 401, 503
])
def test_logout_recovery(ui, monkeypatch, status):
    ui.button.return_value = True

    backend = Mock()

    if status != 200:
        backend.side_effect = api.ApiError(
            f"HTTP {status}: Mock response",
            status_code=status
        )

    monkeypatch.setattr(
        session_auth, "call", backend
    )

    user = {
        "username": "qa-user",
        "role": "sales"
    }

    if status == 503:
        with pytest.raises(StopExecution):
            session_auth.account_sidebar(user)

        ui.error.assert_called_with(
            "Sign out failed. Try again."
        )

        assert ui.session_state[
            "salesgenie_token"
        ] == "mock-session"

        ui.rerun.assert_not_called()

    else:
        with pytest.raises(RerunExecution):
            session_auth.account_sidebar(user)

        assert ui.session_state == {}
        ui.rerun.assert_called_once()

    backend.assert_called_once_with(
        "POST", "/api/auth/logout"
    )


def test_login_page_components(ui):
    session_auth.login_page()

    markdown = " ".join(
        str(c.args[0])
        for c in ui.markdown.call_args_list
        if c.args
    )

    assert "stSidebar" in markdown
    assert "Continue with Google" in markdown
    assert "SalesGenie AI" in markdown

    ui.iframe.assert_called_once()

    html = ui.iframe.call_args.args[0]

    assert "/api/auth/login/browser" in html
    assert 'credentials: "include"' in html
    assert 'redirect: "error"' in html


@pytest.mark.parametrize("status, method, message", [
    (
        "pending",
        "warning",
        "Your access request is pending approval."
    ),
    (
        "rejected",
        "error",
        "Your access request has been rejected."
    ),
    (
        "revoked",
        "error",
        "Your access has been revoked."
    ),
    (
        "cancelled",
        "info",
        "Google sign-in was cancelled."
    ),
    (
        "unknown",
        "error",
        "Google authentication failed. Please try again."
    )
])
def test_google_status_messages(
    ui, status, method, message
):
    ui.query_params["google_status"] = status

    google_signin.handle_google_signin()

    assert "google_status" not in ui.query_params

    getattr(ui, method).assert_any_call(message)

    ui.iframe.assert_not_called()


def test_google_approved_browser_exchange(ui):
    ui.query_params["google_status"] = "approved"

    google_signin.handle_google_signin()

    assert "google_status" not in ui.query_params

    ui.iframe.assert_called_once()

    html = ui.iframe.call_args.args[0]

    assert "/api/auth/google/exchange/browser" in html
    assert 'credentials: "include"' in html
    assert 'redirect: "error"' in html
    assert "Too many attempts" in html
    assert "Unable to complete Google sign-in" in html


def test_google_missing_status(ui):
    google_signin.handle_google_signin()

    ui.iframe.assert_not_called()
    ui.error.assert_not_called()
    ui.warning.assert_not_called()


def test_cookie_access_failure(ui):
    ui.session_state.clear()

    ui.context.cookies = MagicMock()

    ui.context.cookies.get.side_effect = (
        RuntimeError("Cookie access unavailable")
    )

    assert api.get_session_token() is None
    assert api.auth_headers() == {}


def test_missing_authentication_headers(ui):
    ui.session_state.clear()

    assert api.get_session_token() is None
    assert api.auth_headers() == {}


def test_api_validation_error_message(monkeypatch):
    response = Mock()

    response.ok = False
    response.status_code = 422
    response.headers = {}

    response.json.return_value = {
        "detail": [
            {
                "loc": ["body", "email"],
                "msg": "Invalid email"
            },
            {
                "loc": ["body", "engagement_score"],
                "msg": "Invalid score"
            }
        ]
    }

    monkeypatch.setattr(
        api, "request_api",
        Mock(return_value=response)
    )

    with pytest.raises(api.ApiError) as exc:
        api.call("POST", "/api/leads")

    assert exc.value.status_code == 422
    assert "body.email: Invalid email" in str(exc.value)
    assert "Invalid score" in str(exc.value)


def test_api_non_json_failure(monkeypatch):
    response = Mock()

    response.ok = False
    response.status_code = 502
    response.headers = {}
    response.text = "A" * 500

    response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    monkeypatch.setattr(
        api, "request_api",
        Mock(return_value=response)
    )

    with pytest.raises(api.ApiError) as exc:
        api.call("GET", "/api/leads")

    assert exc.value.status_code == 502
    assert str(exc.value) == "HTTP 502: " + "A" * 240


def test_api_empty_success_response(monkeypatch):
    response = Mock()

    response.ok = True
    response.status_code = 204
    response.content = b""

    monkeypatch.setattr(
        api, "request_api",
        Mock(return_value=response)
    )

    assert api.call("DELETE", "/api/leads/1") is None

    response.json.assert_not_called()
