from pathlib import Path
import pytest

from frontend.components.crm_state import (
    LEAD_STATE_KEYS,
    LIVE_CONFIRMATION_KEYS,
    update_crm_context,
    reset_live_confirmation,
)


@pytest.fixture
def state():
    data = {
        "m5_context": (1, "salesforce"),
        "m5_admin_key": "test-key",
        "salesgenie_token": "test-token",
    }

    for key in LEAD_STATE_KEYS:
        data[key] = "previous-lead-data"

    data["m5_ack_live"] = True
    data["m5_confirm_phrase"] = "LIVE SYNC"

    return data


def test_lead_change_clears_old_data(state):
    update_crm_context(state, 2, "salesforce")

    for key in LEAD_STATE_KEYS:
        assert key not in state

    assert state["m5_context"] == (2, "salesforce")


def test_lead_change_resets_confirmation(state):
    update_crm_context(state, 2, "salesforce")

    for key in LIVE_CONFIRMATION_KEYS:
        assert key not in state


def test_provider_change_preserves_local_history(state):
    update_crm_context(state, 1, "hubspot")

    assert "m5_interactions" in state
    assert "m5_activities" in state
    assert "m5_last_sync" not in state
    assert state["m5_context"] == (1, "hubspot")


def test_provider_change_resets_confirmation(state):
    update_crm_context(state, 1, "hubspot")

    for key in LIVE_CONFIRMATION_KEYS:
        assert key not in state


def test_same_context_preserves_state(state):
    original = state.copy()

    update_crm_context(state, 1, "salesforce")

    assert state == original


def test_credentials_preserved(state):
    update_crm_context(state, 2, "hubspot")

    assert state["m5_admin_key"] == "test-key"
    assert state["salesgenie_token"] == "test-token"


def test_initial_context_clears_unscoped_data(state):
    state.pop("m5_context")

    update_crm_context(state, 1, "salesforce")

    for key in LEAD_STATE_KEYS:
        assert key not in state

    for key in LIVE_CONFIRMATION_KEYS:
        assert key not in state


def test_switching_back_does_not_restore_old_data(state):
    update_crm_context(state, 2, "salesforce")
    update_crm_context(state, 1, "salesforce")

    for key in LEAD_STATE_KEYS:
        assert key not in state


def test_operation_change_resets_confirmation(state):
    reset_live_confirmation(state)

    for key in LIVE_CONFIRMATION_KEYS:
        assert key not in state

    assert "m5_interactions" in state


def test_empty_session():
    state = {}

    update_crm_context(state, 1, "salesforce")

    assert state == {
        "m5_context": (1, "salesforce")
    }


def test_reset_is_idempotent(state):
    reset_live_confirmation(state)
    reset_live_confirmation(state)

    for key in LIVE_CONFIRMATION_KEYS:
        assert key not in state


@pytest.fixture
def crm_page(monkeypatch):
    from unittest.mock import Mock
    from streamlit.testing.v1 import AppTest
    from frontend.components import api

    response = Mock()
    response.status_code = 200
    response.json.return_value = [{
        "interaction_id": 101,
        "meeting_type": "Demo",
        "summary": "Test lead conversation",
    }]

    request = Mock(return_value=response)
    monkeypatch.setattr(api, "request_api", request)

    at = AppTest.from_file(
        Path(__file__).resolve().parents[1] / "frontend/pages/05_CRM_Integration.py",
        default_timeout=15,
    )

    at.session_state["salesgenie_user_role"] = "admin"
    at.run()

    assert not at.exception
    return at, request, response


def test_page_lead_switch(crm_page):
    at, request, response = crm_page

    at.button(key="refresh_interactions").click().run()
    assert not at.exception
    assert at.session_state["m5_interactions"]

    at.number_input(key="m5_lead_id").set_value(2).run()

    assert not at.exception
    assert "m5_interactions" not in at.session_state


def test_page_failed_refresh(crm_page):
    at, request, response = crm_page

    at.button(key="refresh_interactions").click().run()
    assert at.session_state["m5_interactions"]

    response.status_code = 503
    response.json.return_value = {
        "detail": "Service unavailable"
    }

    at.button(key="refresh_interactions").click().run()

    assert not at.exception
    assert "m5_interactions" not in at.session_state


def test_page_provider_resets_confirmation(crm_page):
    at, request, response = crm_page

    at.checkbox(key="m5_ack_live").check().run()
    at.text_input(key="m5_confirm_phrase").set_value(
        "LIVE SYNC"
    ).run()

    at.selectbox(key="m5_provider").select("hubspot").run()

    assert not at.exception
    assert not at.checkbox(key="m5_ack_live").value
    assert at.text_input(key="m5_confirm_phrase").value == ""


def test_page_operation_resets_confirmation(crm_page):
    at, request, response = crm_page

    at.checkbox(key="m5_ack_live").check().run()
    at.text_input(key="m5_confirm_phrase").set_value(
        "LIVE SYNC"
    ).run()

    at.selectbox(key="m5_live_kind").select(
        "CRM activity"
    ).run()

    assert not at.exception
    assert not at.checkbox(key="m5_ack_live").value
    assert at.text_input(key="m5_confirm_phrase").value == ""
