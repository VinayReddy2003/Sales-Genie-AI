import pytest

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi import HTTPException
from sqlalchemy import select

from app.main import app
from app.database import get_db
from app.models import Lead
from app.models.crm_sync_log import CRMSyncLog
from app.routers import module5


PROVIDERS = ["salesforce", "hubspot"]
HEADERS = {"X-CRM-Admin-Key": "qa-mock-key"}
LIVE = {"dry_run": False, "confirm_live": True}


def database():
    return contextmanager(
        app.dependency_overrides[get_db]
    )()


@pytest.fixture
def setup_crm(client, created, monkeypatch):
    lid = created["lead_id"]

    settings = SimpleNamespace(
        crm_live_sync_enabled=True,
        crm_admin_key="qa-mock-key",
    )

    monkeypatch.setattr(
        module5, "get_settings", lambda: settings
    )

    writer = MagicMock(
        return_value={"id": "mock-activity-id"}
    )

    monkeypatch.setattr(
        module5, "_provider_write", writer
    )

    with database() as db:
        for provider in PROVIDERS:
            db.add(CRMSyncLog(
                lead_id=lid,
                provider=provider,
                operation="create",
                status="synced",
                remote_id="mock-contact-id",
                message="QA fixture"
            ))
        db.commit()

    return lid, writer


@pytest.fixture
def activity(client, setup_crm):
    lid, _ = setup_crm

    response = client.post(
        f"/api/crm/activities/{lid}",
        json={
            "kind": "task",
            "subject": "QA follow-up",
            "description": "Test activity",
            "due_date": "2026-12-31"
        }
    )

    assert response.status_code == 201
    return response.json()["activity_id"]


def audit_status(lid, provider, operation):
    with database() as db:
        rows = db.scalars(
            select(CRMSyncLog)
            .where(
                CRMSyncLog.lead_id == lid,
                CRMSyncLog.provider == provider,
                CRMSyncLog.operation == operation
            )
            .order_by(CRMSyncLog.log_id)
        ).all()

        return [row.status for row in rows]


@pytest.mark.parametrize("provider", PROVIDERS)
def test_activity_dry_run(
    client, setup_crm, activity, provider
):
    lid, writer = setup_crm

    response = client.post(
        f"/api/crm/activities/{activity}/sync/{provider}",
        json={"dry_run": True}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "dry_run"

    if provider == "salesforce":
        assert data["payload"]["WhoId"] == "mock-contact-id"
        assert data["payload"]["ActivityDate"] == "2026-12-31"
    else:
        assert data["payload"]["associations"][0]["to"]["id"] == (
            "mock-contact-id"
        )

    writer.assert_not_called()

    assert audit_status(
        lid, provider, f"activity:{activity}"
    ) == ["dry_run"]


@pytest.mark.parametrize("provider", PROVIDERS)
def test_activity_duplicate_prevention(
    client, setup_crm, activity, provider
):
    lid, writer = setup_crm

    url = f"/api/crm/activities/{activity}/sync/{provider}"

    first = client.post(url, json=LIVE, headers=HEADERS)

    assert first.status_code == 200
    assert first.json()["status"] == "synced"
    assert first.json()["remote_id"] == "mock-activity-id"

    second = client.post(url, json=LIVE, headers=HEADERS)

    assert second.status_code == 409
    writer.assert_called_once()

    assert audit_status(
        lid, provider, f"activity:{activity}"
    ) == ["synced"]


@pytest.mark.parametrize("failure", [
    "missing_id", "provider_error"
])
def test_activity_failure_audit(
    client, setup_crm, activity, failure
):
    lid, writer = setup_crm

    if failure == "missing_id":
        writer.return_value = {}
    else:
        writer.side_effect = HTTPException(
            502, "Simulated provider failure"
        )

    response = client.post(
        f"/api/crm/activities/{activity}/sync/hubspot",
        json=LIVE,
        headers=HEADERS
    )

    assert response.status_code == 502
    writer.assert_called_once()

    assert audit_status(
        lid, "hubspot", f"activity:{activity}"
    ) == ["failed"]


@pytest.mark.parametrize("provider", PROVIDERS)
def test_stage_dry_run(client, setup_crm, provider):
    lid, writer = setup_crm

    response = client.post(
        f"/api/crm/deal-stages/{lid}/sync/{provider}",
        json={"dry_run": True}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "dry_run"

    if provider == "salesforce":
        assert data["payload"] == {
            "Status": "Open - Not Contacted"
        }
    else:
        assert data["payload"] == {
            "properties": {"lifecyclestage": "lead"}
        }

    writer.assert_not_called()

    assert audit_status(
        lid, provider, "stage"
    ) == ["dry_run"]


@pytest.mark.parametrize("provider", PROVIDERS)
def test_stage_success(client, setup_crm, provider):
    lid, writer = setup_crm
    writer.return_value = {}

    response = client.post(
        f"/api/crm/deal-stages/{lid}/sync/{provider}",
        json=LIVE,
        headers=HEADERS
    )

    assert response.status_code == 200
    assert response.json()["status"] == "synced"
    assert response.json()["remote_id"] == "mock-contact-id"

    writer.assert_called_once()
    assert writer.call_args.args[1] == "PATCH"

    assert audit_status(
        lid, provider, "stage"
    ) == ["synced"]


@pytest.mark.parametrize("provider", PROVIDERS)
def test_stage_failure(client, setup_crm, provider):
    lid, writer = setup_crm

    writer.side_effect = HTTPException(
        502, "Simulated CRM failure"
    )

    response = client.post(
        f"/api/crm/deal-stages/{lid}/sync/{provider}",
        json=LIVE,
        headers=HEADERS
    )

    assert response.status_code == 502
    writer.assert_called_once()

    assert audit_status(
        lid, provider, "stage"
    ) == ["failed"]


@pytest.mark.parametrize("operation", [
    "activity", "stage"
])
def test_inactive_lead_protection(
    client, setup_crm, activity, operation
):
    lid, writer = setup_crm

    with database() as db:
        lead = db.get(Lead, lid)
        lead.is_active = False
        db.commit()

    if operation == "activity":
        url = f"/api/crm/activities/{activity}/sync/hubspot"
    else:
        url = f"/api/crm/deal-stages/{lid}/sync/hubspot"

    response = client.post(
        url, json={"dry_run": True}
    )

    assert response.status_code == 409
    writer.assert_not_called()


def test_missing_activity(client):
    response = client.post(
        "/api/crm/activities/999999999/sync/hubspot",
        json={"dry_run": True}
    )

    assert response.status_code == 404


def test_missing_remote_stage_mapping(client, created):
    lid = created["lead_id"]

    response = client.post(
        f"/api/crm/deal-stages/{lid}/sync/hubspot",
        json={"dry_run": True}
    )

    assert response.status_code == 409
