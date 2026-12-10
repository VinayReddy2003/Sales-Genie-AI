import os
import sys
import time
import json
import tempfile
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))

label = sys.argv[1] if len(sys.argv) > 1 else "Before"

with tempfile.TemporaryDirectory() as tmp:
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp}/benchmark.db"
    os.environ["LLM_PROVIDER"] = "mock"
    os.environ["LLM_API_KEY"] = ""
    os.environ["CRM_LIVE_SYNC_ENABLED"] = "false"
    os.environ["CRM_ADMIN_KEY"] = "aiml-local-only"
    os.environ["SALESFORCE_ACCESS_TOKEN"] = ""
    os.environ["HUBSPOT_ACCESS_TOKEN"] = ""

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        check=True
    )

    import numpy as np
    from fastapi.testclient import TestClient
    from app.main import app

    results = []

    with TestClient(app) as client:
        response = client.post("/api/leads", json={
            "company_name": "M4 Performance Test",
            "industry": "Technology",
            "email": "benchmark@example.org",
            "engagement_score": 80,
            "lead_status": "Qualified"
        })

        assert response.status_code == 201, response.text
        lead_id = response.json()["lead_id"]

        routes = {
            "Lead Intelligence": (
                "POST",
                f"/api/intelligence/{lead_id}/analyze"
            ),
            "Lead Scoring": (
                "POST",
                f"/api/scoring/{lead_id}/score"
            ),
            "Latest Score": (
                "GET",
                f"/api/scoring/{lead_id}"
            )
        }

        def request(method, path):
            response = client.request(method, path)
            expected = 201 if method == "POST" else 200
            assert response.status_code == expected, response.text

            if path.endswith("/score"):
                assert response.json()["prediction_mode"] == "demo_ml"

            return response

        for _ in range(100):
            request(*routes["Lead Intelligence"])
            request(*routes["Lead Scoring"])

        for name, (method, path) in routes.items():
            times = []

            for _ in range(5):
                request(method, path)

            for _ in range(50):
                start = time.perf_counter()
                request(method, path)
                times.append(
                    (time.perf_counter() - start) * 1000
                )

            metrics = {
                "endpoint": name,
                "requests": 50,
                "average_ms": round(float(np.mean(times)), 4),
                "median_ms": round(float(np.median(times)), 4),
                "p95_ms": round(float(np.percentile(times, 95)), 4),
                "max_ms": round(float(np.max(times)), 4)
            }

            results.append(metrics)
            print(json.dumps(metrics, indent=2))

    output = root / "aiml_reports" / f"M4_API_Performance_{label}.json"

    output.write_text(
        json.dumps(results, indent=2)
    )

    print("Benchmark saved:", output)
