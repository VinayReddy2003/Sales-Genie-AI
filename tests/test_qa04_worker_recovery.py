import time
import httpx
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.workers import sync_worker as worker
from app.integrations.hubspot.client import CRMError
from app.integrations.hubspot.models import (
    Base, Job, Record, ExternalMapping, make_engine
)


PORTAL = "qa-portal"


@pytest.fixture
def worker_setup(tmp_path, monkeypatch):
    engine = make_engine(
        f"sqlite:///{tmp_path / 'worker_test.db'}"
    )
    Base.metadata.create_all(engine)

    session = sessionmaker(
        engine, expire_on_commit=False
    )

    monkeypatch.setattr(worker, "Session", session)

    monkeypatch.setattr(
        worker, "settings",
        SimpleNamespace(allowed_portal=PORTAL)
    )

    preflight = MagicMock(return_value="mock-token")
    monkeypatch.setattr(
        worker, "access_token", preflight
    )

    fake_client = MagicMock()
    factory = MagicMock(return_value=fake_client)

    yield session, factory, fake_client, preflight
    engine.dispose()


def add_job(session, attempts=0):
    with session.begin() as db:
        db.add(Job(
            id="qa-job",
            portal_id=PORTAL,
            action="push",
            payload={
                "kind": "contacts",
                "local_id": "qa-contact"
            },
            status="pending",
            attempts=attempts,
            available_at=time.time()-10
        ))


def get_job(session):
    with session() as db:
        return db.get(Job, "qa-job")


def test_no_eligible_job(worker_setup):
    session, factory, _, preflight = worker_setup

    with session.begin() as db:
        for jid, portal, status, delay in [
            ("future", PORTAL, "pending", 3600),
            ("other", "another-portal", "pending", -10),
            ("completed", PORTAL, "done", -10),
        ]:
            db.add(Job(
                id=jid,
                portal_id=portal,
                action="push",
                payload={},
                status=status,
                available_at=time.time()+delay
            ))

    assert worker.process_one(factory) is False

    factory.assert_not_called()
    preflight.assert_not_called()


def test_worker_success(worker_setup, monkeypatch):
    session, factory, fake_client, preflight = worker_setup
    add_job(session)

    action = MagicMock()
    monkeypatch.setitem(worker.ACTIONS, "push", action)

    assert worker.process_one(factory) is True

    job = get_job(session)

    assert job.status == "done"
    assert job.error == ""
    assert job.attempts == 0

    action.assert_called_once()
    preflight.assert_called_once_with(PORTAL)


@pytest.mark.parametrize("error", [
    CRMError(401),
    CRMError(408),
    CRMError(409),
    CRMError(429, retry_after=120),
    CRMError(503),
    httpx.ReadTimeout("mock timeout"),
])
def test_retryable_failures(
    worker_setup, monkeypatch, error
):
    session, factory, _, _ = worker_setup
    add_job(session)

    action = MagicMock(side_effect=error)
    monkeypatch.setitem(worker.ACTIONS, "push", action)

    before = time.time()

    assert worker.process_one(factory) is True

    job = get_job(session)

    assert job.status == "pending"
    assert job.attempts == 1

    delay = max(
        10, getattr(error, "retry_after", 0)
    )

    assert job.available_at >= before + delay

    action.assert_called_once()

    # Job must not execute again before retry time.
    assert worker.process_one(factory) is False


@pytest.mark.parametrize("error", [
    CRMError(400),
    CRMError(403),
    CRMError(404),
    ValueError("mock invalid configuration"),
])
def test_permanent_failure(
    worker_setup, monkeypatch, error
):
    session, factory, _, _ = worker_setup
    add_job(session)

    monkeypatch.setitem(
        worker.ACTIONS, "push",
        MagicMock(side_effect=error)
    )

    assert worker.process_one(factory) is True

    job = get_job(session)

    assert job.status == "failed"
    assert job.attempts == 1


def test_retry_limit_exhausted(
    worker_setup, monkeypatch
):
    session, factory, _, _ = worker_setup

    add_job(session, attempts=7)

    monkeypatch.setitem(
        worker.ACTIONS, "push",
        MagicMock(side_effect=CRMError(503))
    )

    assert worker.process_one(factory) is True

    job = get_job(session)

    assert job.attempts == 8
    assert job.status == "failed"


def test_preflight_failure_is_safe(
    worker_setup, monkeypatch, caplog
):
    session, factory, _, preflight = worker_setup

    add_job(session)

    preflight.side_effect = RuntimeError(
        "mock-sensitive-token"
    )

    action = MagicMock()

    monkeypatch.setitem(worker.ACTIONS, "push", action)

    assert worker.process_one(factory) is True

    job = get_job(session)

    assert job.status == "pending"
    assert job.attempts == 1
    assert job.error == "RuntimeError"

    assert "mock-sensitive-token" not in caplog.text

    action.assert_not_called()
    factory.assert_not_called()


def test_failed_sync_recovers_without_losing_edits(
    worker_setup
):
    session, factory, fake_client, _ = worker_setup

    with session.begin() as db:
        db.add(Record(
            portal_id=PORTAL,
            kind="contacts",
            local_id="qa-contact",
            properties={"firstname": "Updated"},
            pending={"firstname": "Updated"}
        ))

        db.add(ExternalMapping(
            provider="hubspot",
            portal_id=PORTAL,
            kind="contacts",
            local_id="qa-contact",
            remote_id="remote-123"
        ))

    add_job(session)

    # Provider fails to confirm the expected record ID.
    fake_client.update.return_value = {
        "id": "incorrect-id"
    }

    assert worker.process_one(factory) is True

    with session.begin() as db:
        row = db.get(
            Record, (PORTAL, "contacts", "qa-contact")
        )
        job = db.get(Job, "qa-job")

        assert row.pending == {
            "firstname": "Updated"
        }
        assert job.status == "pending"
        assert job.attempts == 1

        # Make retry eligible without waiting.
        job.available_at = time.time()-1

    fake_client.update.return_value = {
        "id": "remote-123"
    }

    assert worker.process_one(factory) is True

    with session() as db:
        row = db.get(
            Record, (PORTAL, "contacts", "qa-contact")
        )
        job = db.get(Job, "qa-job")

        assert row.pending == {}
        assert job.status == "done"
        assert job.error == ""

        pulls = db.scalars(
            select(Job).where(Job.action == "pull")
        ).all()

        assert len(pulls) == 1
        assert pulls[0].payload["remote_id"] == "remote-123"

    assert fake_client.update.call_count == 2
