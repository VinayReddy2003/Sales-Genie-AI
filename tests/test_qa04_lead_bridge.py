import pytest

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.database import Base, make_engine
from app.models import Lead
from app.workers import lead_hubspot_bridge as bridge
from app.integrations.hubspot import models as crm


PORTAL = "qa-portal"
EMAIL = "qa@example.org"


@pytest.fixture
def setup_bridge(tmp_path, monkeypatch):
    local_engine = make_engine(
        f"sqlite:///{tmp_path / 'local.db'}"
    )

    crm_engine = crm.make_engine(
        f"sqlite:///{tmp_path / 'crm.db'}"
    )

    Base.metadata.create_all(local_engine)
    crm.Base.metadata.create_all(crm_engine)

    local = sessionmaker(
        local_engine, expire_on_commit=False
    )

    remote = sessionmaker(
        crm_engine, expire_on_commit=False
    )

    monkeypatch.setattr(bridge, "CRM", remote)

    with remote.begin() as db:
        db.add(crm.Connection(
            portal_id=PORTAL,
            access_token="mock-access",
            refresh_token="mock-refresh",
            expires_at=9999999999
        ))

    yield local, remote

    local_engine.dispose()
    crm_engine.dispose()


def add_lead(
    local, email=EMAIL,
    name="QA Contact", active=True
):
    with local.begin() as db:
        row = Lead(
            company_name="QA Company",
            contact_name=name,
            email=email,
            phone="1234567890",
            is_active=active
        )

        db.add(row)
        db.flush()
        return row.lead_id


def add_remote(
    remote, rid, email=EMAIL,
    name="QA", archived=False,
    pending=None
):
    with remote.begin() as db:
        db.add(crm.Record(
            portal_id=PORTAL,
            kind="contacts",
            local_id=rid,
            properties={
                "email": email,
                "firstname": name,
                "lastname": "Contact",
                "phone": "1234567890"
            },
            archived=archived,
            pending=pending or {}
        ))

        db.add(crm.ExternalMapping(
            provider="hubspot",
            portal_id=PORTAL,
            kind="contacts",
            local_id=rid,
            remote_id="remote-" + rid
        ))


def take_baseline(local):
    records, _ = bridge.crm_snapshot(PORTAL)

    with local.begin() as db:
        bridge.baseline(db, PORTAL, records)


def state_for(local, lid):
    with local() as db:
        return db.scalar(
            select(bridge.BridgeState).where(
                bridge.BridgeState.lead_id == lid,
                bridge.BridgeState.portal == PORTAL
            )
        )


def jobs(remote):
    with remote() as db:
        return db.scalars(select(crm.Job)).all()


def leads(local):
    with local() as db:
        return db.scalars(select(Lead)).all()


def test_missing_crm_connection(setup_bridge):
    with pytest.raises(
        RuntimeError, match="Connect HubSpot first"
    ):
        bridge.crm_snapshot("unknown-portal")


def test_baseline_required(setup_bridge):
    local, remote = setup_bridge

    with pytest.raises(
        RuntimeError, match="Run baseline first"
    ):
        bridge.cycle(local, PORTAL)

    assert jobs(remote) == []


def test_historical_records_excluded(setup_bridge):
    local, remote = setup_bridge

    lid = add_lead(local)

    add_remote(
        remote, "historical",
        email="historical@example.org"
    )

    take_baseline(local)

    bridge.cycle(local, PORTAL)

    assert state_for(local, lid).data["excluded"]
    assert len(leads(local)) == 1
    assert jobs(remote) == []


def test_baseline_cannot_be_reset(setup_bridge):
    local, _ = setup_bridge

    take_baseline(local)

    with pytest.raises(
        RuntimeError, match="Baseline already exists"
    ):
        take_baseline(local)


def test_new_local_lead_queued_once(setup_bridge):
    local, remote = setup_bridge

    take_baseline(local)
    lid = add_lead(local)

    bridge.cycle(local, PORTAL)

    state = state_for(local, lid)

    assert state.data == {"initial": True}
    assert state.record_id.startswith("sg-auto-")
    assert jobs(remote) == []

    bridge.cycle(local, PORTAL)

    state = state_for(local, lid)
    assert state.data["awaiting"] is True

    queued = jobs(remote)

    assert len(queued) == 1
    assert queued[0].action == "push"
    assert queued[0].payload["local_id"] == state.record_id

    bridge.cycle(local, PORTAL)

    assert len(jobs(remote)) == 1


@pytest.fixture
def linked(setup_bridge):
    local, remote = setup_bridge

    take_baseline(local)
    lid = add_lead(local)

    bridge.cycle(local, PORTAL)
    bridge.cycle(local, PORTAL)

    rid = state_for(local, lid).record_id

    # Simulate confirmation by the external CRM.
    with remote.begin() as db:
        row = db.get(
            crm.Record, (PORTAL, "contacts", rid)
        )

        row.pending = {}

        db.add(crm.ExternalMapping(
            provider="hubspot",
            portal_id=PORTAL,
            kind="contacts",
            local_id=rid,
            remote_id="mock-remote-id"
        ))

        for job in db.scalars(select(crm.Job)):
            job.status = "done"

    bridge.cycle(local, PORTAL)

    assert "awaiting" not in state_for(
        local, lid
    ).data

    return local, remote, lid, rid


def edit_local(local, lid, name):
    with local.begin() as db:
        db.get(Lead, lid).contact_name = name


def edit_remote(remote, rid, name):
    with remote.begin() as db:
        row = db.get(
            crm.Record, (PORTAL, "contacts", rid)
        )

        row.properties = {
            **row.properties,
            "firstname": name
        }


def test_local_edit_queues_delta(linked):
    local, remote, lid, rid = linked

    edit_local(local, lid, "Updated Contact")

    bridge.cycle(local, PORTAL)

    with remote() as db:
        row = db.get(
            crm.Record, (PORTAL, "contacts", rid)
        )

        assert row.pending["firstname"] == "Updated"

    assert len(jobs(remote)) == 2
    assert state_for(local, lid).data["awaiting"]


def test_remote_edit_updates_local_lead(linked):
    local, remote, lid, rid = linked

    edit_remote(remote, rid, "Remote")

    bridge.cycle(local, PORTAL)

    with local() as db:
        assert db.get(
            Lead, lid
        ).contact_name == "Remote Contact"

    # Inbound changes must not create outbound jobs.
    assert len(jobs(remote)) == 1


def test_concurrent_edits_not_overwritten(linked):
    local, remote, lid, rid = linked

    edit_local(local, lid, "Local Contact")
    edit_remote(remote, rid, "Remote")

    bridge.cycle(local, PORTAL)

    with local() as db:
        assert db.get(
            Lead, lid
        ).contact_name == "Local Contact"

    with remote() as db:
        row = db.get(
            crm.Record, (PORTAL, "contacts", rid)
        )

        assert row.properties["firstname"] == "Remote"

    assert len(jobs(remote)) == 1


def test_matching_edits_need_no_write(linked):
    local, remote, lid, rid = linked

    edit_local(local, lid, "Matching Contact")
    edit_remote(remote, rid, "Matching")

    bridge.cycle(local, PORTAL)

    data = state_for(local, lid).data

    assert data["local"] == data["remote"]
    assert len(jobs(remote)) == 1


def test_new_remote_contact_imported_once(setup_bridge):
    local, remote = setup_bridge

    take_baseline(local)

    add_remote(remote, "new-contact")

    bridge.cycle(local, PORTAL)
    bridge.cycle(local, PORTAL)

    records = leads(local)

    assert len(records) == 1
    assert records[0].email == EMAIL
    assert records[0].source == "HubSpot"
    assert jobs(remote) == []


def test_ambiguous_remote_email_not_imported(setup_bridge):
    local, remote = setup_bridge

    take_baseline(local)

    add_remote(remote, "duplicate-one")
    add_remote(remote, "duplicate-two")

    bridge.cycle(local, PORTAL)

    assert leads(local) == []
    assert jobs(remote) == []


def test_existing_remote_identity_not_auto_linked(
    setup_bridge
):
    local, remote = setup_bridge

    add_remote(remote, "existing-contact")
    take_baseline(local)

    lid = add_lead(local)

    bridge.cycle(local, PORTAL)

    assert state_for(local, lid) is None
    assert len(leads(local)) == 1
    assert jobs(remote) == []


@pytest.mark.parametrize("email, active", [
    (None, True),
    (EMAIL, False),
])
def test_ineligible_local_lead(
    setup_bridge, email, active
):
    local, remote = setup_bridge

    take_baseline(local)

    lid = add_lead(
        local, email=email, active=active
    )

    bridge.cycle(local, PORTAL)

    assert state_for(local, lid) is None
    assert jobs(remote) == []


@pytest.mark.parametrize("scenario", [
    "archived",
    "pending",
    "existing_new",
    "missing_existing",
])
def test_unsafe_outbound_write_blocked(
    setup_bridge, scenario
):
    _, remote = setup_bridge

    rid = "test-contact"

    if scenario == "archived":
        add_remote(remote, rid, archived=True)
    elif scenario == "pending":
        add_remote(
            remote, rid,
            pending={"firstname": "Pending"}
        )
    elif scenario == "existing_new":
        add_remote(remote, rid)

    result = bridge.send(
        PORTAL,
        rid,
        {
            "email": EMAIL,
            "contact_name": "QA Contact",
            "phone": "1234567890"
        },
        new=scenario == "existing_new"
    )

    assert result is False
    assert jobs(remote) == []


@pytest.mark.parametrize("value", [
    "",
    "invalid-email",
    "qa@company.invalid"
])
def test_invalid_email_rejected(value):
    assert bridge.email(value) == ""
