import csv
import pytest

from types import SimpleNamespace
from fastapi import HTTPException
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base, make_engine
from app.models import Lead
from app.schemas.lead import LeadCreate, LeadUpdate
from app.services import lead_service
from app.routers import leads
from app.utils.validation import normalize_csv_row


@pytest.fixture
def db(tmp_path):
    engine = make_engine(
        f"sqlite:///{tmp_path / 'qa04_leads.db'}"
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


@pytest.mark.parametrize("value, expected", [
    ("true", True),
    ("YES", True),
    ("1", True),
    ("false", False),
    ("NO", False),
    ("0", False),
])
def test_csv_boolean_normalization(value, expected):
    result = normalize_csv_row({"is_active": value})
    assert result["is_active"] is expected


def test_csv_ignores_unrecognized_fields():
    result = normalize_csv_row({
        None: ["extra"],
        "unknown": "ignored",
        "Company Name": "  QA Company  ",
        "Phone": "   "
    })

    assert result == {
        "company_name": "QA Company",
        "phone": None
    }


def test_invalid_boolean_not_silently_converted():
    result = normalize_csv_row({"is_active": "maybe"})
    assert result["is_active"] == "maybe"


@pytest.mark.parametrize("content, message", [
    (b"", "CSV must have a header row"),
    (b"company_name\n\xff", "CSV must be encoded as UTF-8"),
])
def test_invalid_csv_file(client, content, message):
    response = client.post(
        "/api/leads/import",
        files={"file": ("leads.csv", content, "text/csv")}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == message
    assert client.get("/api/leads").json()["total"] == 0


def test_csv_size_limit(client, monkeypatch):
    monkeypatch.setattr(
        leads, "get_settings",
        lambda: SimpleNamespace(max_csv_bytes=20)
    )

    response = client.post(
        "/api/leads/import",
        files={
            "file": (
                "leads.csv",
                b"company_name\nVery Long Company Name",
                "text/csv"
            )
        }
    )

    assert response.status_code == 413
    assert client.get("/api/leads").json()["total"] == 0


def test_csv_blank_row_skipped(client):
    response = client.post(
        "/api/leads/import",
        files={
            "file": (
                "leads.csv",
                b"company_name,email\n , \nAlpha,a@example.org\n",
                "text/csv"
            )
        }
    )

    assert response.status_code == 200
    assert response.json()["skipped"] == 1
    assert response.json()["inserted"] == 1


def test_malformed_csv_field_limit(db):
    previous = csv.field_size_limit()

    try:
        csv.field_size_limit(32)

        with pytest.raises(HTTPException) as exc:
            lead_service.import_csv(
                db,
                b"company_name\n" + b"A" * 40,
                "reject"
            )

        assert exc.value.status_code == 400
        assert "Malformed CSV" in exc.value.detail
        assert db.scalars(select(Lead)).all() == []

    finally:
        csv.field_size_limit(previous)


@pytest.mark.parametrize("field", [
    "lead_status",
    "engagement_score",
    "is_active"
])
def test_required_field_cannot_be_null(
    client, created, field
):
    lid = created["lead_id"]

    response = client.patch(
        f"/api/leads/{lid}",
        json={field: None}
    )

    assert response.status_code == 422

    saved = client.get(f"/api/leads/{lid}").json()
    assert saved[field] == created[field]


def test_create_unique_conflict_rollback(db, monkeypatch):
    lead_service.create(
        db, LeadCreate(
            company_name="First",
            email="first@example.org"
        )
    )

    # Simulate duplicate precheck missing a conflict.
    monkeypatch.setattr(
        lead_service, "find_duplicate",
        lambda *args, **kwargs: None
    )

    with pytest.raises(HTTPException) as exc:
        lead_service.create(
            db, LeadCreate(
                company_name="Second",
                email="first@example.org"
            )
        )

    assert exc.value.status_code == 409

    rows = db.scalars(select(Lead)).all()
    assert len(rows) == 1

    recovered = lead_service.create(
        db, LeadCreate(
            company_name="Recovered",
            email="recovered@example.org"
        )
    )

    assert recovered.lead_id is not None


def test_update_unique_conflict_rollback(db, monkeypatch):
    first = lead_service.create(
        db, LeadCreate(
            company_name="First",
            email="first@example.org"
        )
    )

    second = lead_service.create(
        db, LeadCreate(
            company_name="Second",
            email="second@example.org"
        )
    )

    lid = second.lead_id
    first_email = first.email

    monkeypatch.setattr(
        lead_service, "find_duplicate",
        lambda *args, **kwargs: None
    )

    with pytest.raises(HTTPException) as exc:
        lead_service.update(
            db, lid,
            LeadUpdate(email=first_email)
        )

    assert exc.value.status_code == 409
    assert db.get(Lead, lid).email == "second@example.org"

    recovered = lead_service.update(
        db, lid, LeadUpdate(engagement_score=75)
    )

    assert recovered.engagement_score == 75


def fail_next_commit(db):
    def simulated_failure(session):
        raise IntegrityError(
            "simulated commit", {}, Exception("QA conflict")
        )

    event.listen(
        db, "before_commit", simulated_failure, once=True
    )


def test_csv_insert_failure_continues(db):
    fail_next_commit(db)

    report = lead_service.import_csv(
        db,
        b"company_name,email\n"
        b"Failed,failed@example.org\n"
        b"Recovered,recovered@example.org\n",
        "reject"
    )

    assert report.rejected == 1
    assert report.inserted == 1
    assert report.issues[0].reason_code == "UNIQUE_CONFLICT"

    rows = db.scalars(select(Lead)).all()
    assert len(rows) == 1
    assert rows[0].company_name == "Recovered"


def test_csv_update_failure_preserves_existing_data(db):
    original = lead_service.create(
        db, LeadCreate(
            company_name="Original",
            email="original@example.org",
            engagement_score=20
        )
    )

    lid = original.lead_id
    fail_next_commit(db)

    report = lead_service.import_csv(
        db,
        b"company_name,email,engagement_score\n"
        b"Original,original@example.org,90\n"
        b"Recovered,recovered@example.org,50\n",
        "update_existing"
    )

    assert report.duplicate == 1
    assert report.rejected == 1
    assert report.updated == 0
    assert report.inserted == 1
    assert report.issues[0].reason_code == "UNIQUE_CONFLICT"

    assert db.get(Lead, lid).engagement_score == 20
    assert len(db.scalars(select(Lead)).all()) == 2
