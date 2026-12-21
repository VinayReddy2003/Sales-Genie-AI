from types import SimpleNamespace

import pytest
from app.services.recommendation_service import recommend


@pytest.mark.parametrize("email, phone", [
    (None, None),
    ("qa@example.com", None),
    (None, "1234567890"),
])
def test_converted_lead_handoff(email, phone):
    lead = SimpleNamespace(
        lead_status="Converted",
        email=email,
        phone=phone,
    )
    result = recommend(lead, 80, 1.0)

    assert result["recommended_action"] == (
        "Review conversion and coordinate handoff"
    )
    assert result["recommendation_priority"] == "Low"
    assert result["suggested_outreach_goal"] == "Follow-up"


@pytest.mark.parametrize("probability", [0.0, 0.30, 0.54])
def test_qualified_low_probability(probability):
    lead = SimpleNamespace(
        lead_status="Qualified",
        email="qa@example.com",
        phone=None,
    )
    result = recommend(lead, 80, probability)

    assert result["recommended_action"] == (
        "Reassess qualification and follow up"
    )
    assert result["suggested_outreach_goal"] == "Follow-up"


@pytest.mark.parametrize("probability", [0.55, 0.80, None])
def test_qualified_discovery_call(probability):
    lead = SimpleNamespace(
        lead_status="Qualified",
        email="qa@example.com",
        phone=None,
    )
    result = recommend(lead, 80, probability)

    assert result["recommended_action"] == (
        "Schedule a discovery call"
    )


def test_converted_lead_api_without_contact(client):
    response = client.post("/api/leads", json={
        "company_name": "QA Converted Test",
        "lead_status": "Converted",
    })
    assert response.status_code == 201

    lead_id = response.json()["lead_id"]
    response = client.post(f"/api/scoring/{lead_id}/score")

    assert response.status_code == 201
    assert response.json()["recommended_action"] == (
        "Review conversion and coordinate handoff"
    )
