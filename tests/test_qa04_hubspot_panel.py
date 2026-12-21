import pytest
import requests

from unittest.mock import MagicMock
from frontend.components import hubspot_live_panel as panel


@pytest.fixture
def setup_panel(monkeypatch):
    ui = MagicMock()

    ui.session_state = {
        "m5_base_url": "http://127.0.0.1:8000",
        "m5_admin_key": "mock-key"
    }

    ui.columns.side_effect = lambda n: [
        MagicMock() for _ in range(n)
    ]

    ui.tabs.side_effect = lambda labels: [
        MagicMock() for _ in labels
    ]

    ui.button.return_value = False
    ui.checkbox.return_value = False
    ui.radio.return_value = "companies"

    ui.selectbox.side_effect = (
        lambda label, options, **kw: options[0]
    )

    ui.text_input.side_effect = (
        lambda label, **kw: kw.get("value", "")
    )

    monkeypatch.setattr(panel, "st", ui)

    data = {
        "connected": True,
        "leads": [],
        "contacts": [],
        "status_code": 200,
        "lead_total": None,
        "writes": []
    }

    def request(method, url, **kwargs):
        assert url.startswith(
            "http://127.0.0.1:8000/"
        )

        assert kwargs["allow_redirects"] is False

        path = url.removeprefix(
            "http://127.0.0.1:8000"
        )

        if path.startswith("/api/hubspot/"):
            assert kwargs["headers"] == {
                "X-CRM-Admin-Key": "mock-key"
            }

        code = 200

        if path == "/api/hubspot/status":
            code = data["status_code"]
            body = {
                "connected": data["connected"],
                "portal_id": "qa-portal",
                "jobs": {"failed": 0}
            }

        elif path == "/api/leads" and method == "GET":
            body = {
                "items": data["leads"],
                "total": (
                    len(data["leads"])
                    if data["lead_total"] is None
                    else data["lead_total"]
                )
            }

        elif path == "/api/hubspot/records/contacts":
            body = data["contacts"]

        elif path == "/api/hubspot/jobs":
            body = []

        elif method in ("POST", "PATCH", "PUT"):
            data["writes"].append(
                (method, path, kwargs.get("json"))
            )

            body = {
                "status": "queued",
                "job_id": "mock-job"
            }

        else:
            pytest.fail(
                f"Unexpected mock request: {method} {path}"
            )

        response = MagicMock()
        response.status_code = code
        response.json.return_value = body
        return response

    transport = MagicMock(side_effect=request)

    monkeypatch.setattr(
        panel.requests, "request", transport
    )

    return ui, data, transport


def sample_lead():
    return {
        "lead_id": 1,
        "company_name": "QA Company",
        "contact_name": "QA Contact",
        "email": "qa@example.org",
        "phone": "1234567890"
    }


def sample_contact():
    return {
        "local_id": "qa-contact",
        "hubspot_id": "mock-123",
        "archived": False,
        "pending_fields": [],
        "properties": {
            "email": "qa@example.org",
            "firstname": "QA",
            "lastname": "Contact",
            "phone": "1234567890"
        }
    }


def test_unapproved_backend_blocked(setup_panel):
    ui, _, transport = setup_panel

    ui.session_state["m5_base_url"] = (
        "https://unapproved.example.org"
    )

    panel.render_hubspot_sync()

    ui.error.assert_called_with(
        "Please select an approved SalesGenie backend."
    )

    transport.assert_not_called()


def test_missing_admin_key_blocks_requests(setup_panel):
    ui, _, transport = setup_panel

    ui.session_state["m5_admin_key"] = ""

    panel.render_hubspot_sync()

    ui.info.assert_called_with(
        "Enter the CRM admin key in the existing sidebar."
    )

    transport.assert_not_called()


def test_disconnected_crm(setup_panel):
    ui, data, transport = setup_panel

    data["connected"] = False

    panel.render_hubspot_sync()

    ui.warning.assert_called_once()
    transport.assert_called_once()
    assert data["writes"] == []


@pytest.mark.parametrize("status", [401, 403, 503])
def test_backend_http_failure(setup_panel, status):
    ui, data, _ = setup_panel

    data["status_code"] = status

    panel.render_hubspot_sync()

    ui.error.assert_called_once()

    assert f"HTTP {status}" in (
        ui.error.call_args.args[0]
    )

    assert data["writes"] == []


def test_backend_timeout(setup_panel):
    ui, data, transport = setup_panel

    transport.side_effect = requests.Timeout(
        "Simulated backend timeout"
    )

    panel.render_hubspot_sync()

    ui.error.assert_called_once()
    assert "timeout" in ui.error.call_args.args[0]
    assert data["writes"] == []


def test_incomplete_lead_pagination(setup_panel):
    ui, data, _ = setup_panel

    data["lead_total"] = 10

    panel.render_hubspot_sync()

    ui.error.assert_called_once()

    assert "incomplete results" in (
        ui.error.call_args.args[0]
    )

    assert data["writes"] == []


def test_empty_connected_dashboard(setup_panel):
    ui, data, _ = setup_panel

    panel.render_hubspot_sync()

    ui.success.assert_called_once()
    ui.tabs.assert_called_once()

    ui.info.assert_any_call(
        "No confirmed, active contacts with email available."
    )

    ui.info.assert_any_call(
        "Create a lead with an email in Lead Management first."
    )

    ui.error.assert_not_called()
    assert data["writes"] == []


def test_confirmation_required_for_writes(setup_panel):
    ui, data, _ = setup_panel

    data["leads"] = [sample_lead()]
    data["contacts"] = [sample_contact()]

    panel.render_hubspot_sync()

    ui.button.assert_any_call(
        "Update matched lead", disabled=True
    )

    ui.button.assert_any_call(
        "Queue contact synchronization", disabled=True
    )

    ui.button.assert_any_call(
        "Queue HubSpot reconciliation", disabled=True
    )

    assert data["writes"] == []


def test_duplicate_email_import_blocked(setup_panel):
    ui, data, _ = setup_panel

    data["contacts"] = [sample_contact()]

    data["leads"] = [
        sample_lead(),
        {
            **sample_lead(),
            "lead_id": 2,
            "company_name": "Duplicate Company"
        }
    ]

    panel.render_hubspot_sync()

    ui.error.assert_any_call(
        "Multiple SalesGenie leads match this email. "
        "Resolve duplicates manually before importing."
    )

    assert data["writes"] == []


def test_archived_contact_not_importable(setup_panel):
    ui, data, _ = setup_panel

    contact = sample_contact()
    contact["archived"] = True

    data["contacts"] = [contact]

    panel.render_hubspot_sync()

    ui.info.assert_any_call(
        "No confirmed, active contacts with email available."
    )

    assert data["writes"] == []
