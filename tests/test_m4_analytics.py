def test_empty_analytics(client):
    r = client.get("/api/analytics/summary")
    assert r.status_code == 200
    data = r.json()
    assert data["total_leads"] == 0
    assert data["conversion_rate"] is None
    assert data["average_engagement"] is None


def test_analytics_summary(client):
    for i, stage in enumerate(["New", "Contacted", "Qualified", "Converted"]):
        r = client.post("/api/leads", json={
            "company_name": f"Analytics Company {i}",
            "industry": "Technology",
            "lead_status": stage,
            "engagement_score": 80
        })
        assert r.status_code == 201, r.text

    r = client.get("/api/analytics/summary")
    assert r.status_code == 200
    data = r.json()
    assert data["total_leads"] == 4
    assert data["active_leads"] == 4
    assert data["qualified_leads"] == 1
    assert data["converted_leads"] == 1
    assert data["conversion_rate"] == 25
    assert data["average_engagement"] == 80
    assert data["industry_distribution"]["Technology"] == 4
    assert all(data["pipeline_distribution"][s] == 1
               for s in ["New", "Contacted", "Qualified", "Converted"])


def test_active_filter(client):
    for i, active in enumerate([True, False]):
        r = client.post("/api/leads", json={
            "company_name": f"Filter Company {i}",
            "is_active": active
        })
        assert r.status_code == 201, r.text

    r = client.get("/api/analytics/summary?active_only=true")
    assert r.status_code == 200
    assert r.json()["total_leads"] == 1
    assert r.json()["active_leads"] == 1


def test_analytics_requires_authentication(client):
    client.headers.pop("Authorization", None)
    r = client.get("/api/analytics/summary")
    assert r.status_code == 401
