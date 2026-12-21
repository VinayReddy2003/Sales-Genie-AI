import json
import httpx
import pandas as pd
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock

from app.services import conversation_service
from app.ml import evaluate
from app.ml.train import train
from app.ml.preprocessing import FEATURES


TRANSCRIPT = (
    "Customer raised a budget concern. "
    "We will send a proposal."
)


@pytest.fixture
def ai_provider(monkeypatch):
    monkeypatch.setattr(
        conversation_service,
        "get_settings",
        lambda: SimpleNamespace(
            groq_api_key="mock-key",
            groq_model="mock-model"
        )
    )

    transport = MagicMock()
    factory = MagicMock()
    factory.return_value.__enter__.return_value = transport

    monkeypatch.setattr(httpx, "Client", factory)

    return transport


def ai_response(content):
    return httpx.Response(
        200,
        request=httpx.Request(
            "POST", "https://api.groq.com"
        ),
        json={
            "choices": [{
                "message": {"content": content}
            }]
        }
    )


def valid_summary():
    return {
        "summary": "Customer raised a budget concern.",
        "key_points": ["Budget concern"],
        "customer_concerns": ["Budget"],
        "action_items": [{
            "task": "Send proposal",
            "assignee": None,
            "due_date": None
        }],
        "next_steps": ["Send proposal"]
    }


def test_ai_markdown_json_recovery(ai_provider):
    content = (
        "```json\n"
        + json.dumps(valid_summary())
        + "\n```"
    )

    ai_provider.post.return_value = ai_response(content)

    result = conversation_service.summarize(
        TRANSCRIPT, "Discovery Call"
    )

    assert result["engine"] == "groq"
    assert result["action_items"][0]["assignee"] is None
    assert result["action_items"][0]["due_date"] is None


def test_ai_invalid_field_type_fallback(ai_provider):
    data = valid_summary()
    data["key_points"] = "Incorrect field type"

    ai_provider.post.return_value = ai_response(
        json.dumps(data)
    )

    result = conversation_service.summarize(
        TRANSCRIPT, "Discovery Call"
    )

    assert result["engine"] == "rule_based"
    assert result["customer_concerns"]


@pytest.mark.parametrize("failure", [
    "timeout", "http_error"
])
def test_ai_provider_failure_fallback(
    ai_provider, failure
):
    if failure == "timeout":
        ai_provider.post.side_effect = (
            httpx.ReadTimeout("Simulated timeout")
        )
    else:
        ai_provider.post.return_value = httpx.Response(
            503,
            request=httpx.Request(
                "POST", "https://api.groq.com"
            )
        )

    result = conversation_service.summarize(
        TRANSCRIPT, "Discovery Call"
    )

    assert result["engine"] == "rule_based"
    assert result["action_items"]
    assert result["customer_concerns"]


@pytest.mark.parametrize("scenario", [
    "missing_columns",
    "insufficient_rows",
    "single_class"
])
def test_invalid_training_data(tmp_path, scenario):
    if scenario == "missing_columns":
        frame = pd.DataFrame({"converted": [0, 1]})
        expected = "Training data missing"
    else:
        rows = 10 if scenario == "insufficient_rows" else 60

        frame = pd.DataFrame({
            name: [1] * rows for name in FEATURES
        })

        frame["converted"] = (
            [0] * rows if scenario == "single_class"
            else [i % 2 for i in range(rows)]
        )

        expected = "Need at least 50 rows"

    csv_path = tmp_path / "training.csv"
    model_path = tmp_path / "model.joblib"
    metrics_path = tmp_path / "metrics.json"

    frame.to_csv(csv_path, index=False)

    with pytest.raises(ValueError, match=expected):
        train(csv_path, model_path, metrics_path)

    assert not model_path.exists()
    assert not metrics_path.exists()


@pytest.mark.parametrize("scenario", [
    "missing_artifacts",
    "corrupted_metrics",
    "empty_metrics"
])
def test_model_status_safe_fallback(
    tmp_path, monkeypatch, scenario
):
    model_path = tmp_path / "model.joblib"
    metrics_path = tmp_path / "metrics.json"

    monkeypatch.setattr(
        evaluate,
        "get_settings",
        lambda: SimpleNamespace(
            model_path=str(model_path),
            metrics_path=str(metrics_path)
        )
    )

    if scenario != "missing_artifacts":
        model_path.write_bytes(b"test-placeholder")

        metrics_path.write_text(
            "invalid JSON"
            if scenario == "corrupted_metrics"
            else "{}"
        )

    result = evaluate.model_status()

    assert result["available"] is False
    assert result["mode"] == "heuristic_not_ml"
    assert result["metrics"] is None


def test_bulk_import_partial_recovery(client):
    rows = ["company_name,email,engagement_score"]

    for i in range(500):
        rows.append(
            f"QA Company {i},qa{i}@example.org,50"
        )

    rows.append(
        "Invalid Company,invalid-email,50"
    )

    rows.append(
        "QA Company 0,qa0@example.org,50"
    )

    rows.append(
        "Recovery Company,recovery@example.org,70"
    )

    content = "\n".join(rows).encode("utf-8")

    response = client.post(
        "/api/leads/import",
        params={"duplicate_policy": "reject"},
        files={
            "file": ("bulk.csv", content, "text/csv")
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["inserted"] == 501
    assert result["rejected"] == 2
    assert result["duplicate"] == 1

    assert {
        issue["reason_code"]
        for issue in result["issues"]
    } == {"INVALID_DATA", "DUPLICATE_LEAD"}

    saved = client.get(
        "/api/leads", params={"page_size": 100}
    ).json()

    assert saved["total"] == 501
