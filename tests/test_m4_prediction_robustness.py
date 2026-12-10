from types import SimpleNamespace

import numpy as np
import pytest

from app.ml import predict as service


@pytest.fixture
def lead():
    return SimpleNamespace(
        lead_status="Qualified",
        engagement_score=80,
        industry="Technology",
        company_size="51-200",
        email="test@example.com",
        phone=None,
        contact_name="Test Contact"
    )


@pytest.fixture(autouse=True)
def settings(monkeypatch, tmp_path):
    monkeypatch.setattr(
        service, "get_settings",
        lambda: SimpleNamespace(
            model_path=str(tmp_path / "model.joblib")
        )
    )

    monkeypatch.setattr(
        service, "lead_features", lambda lead: None
    )


def assert_fallback(result):
    probability, mode, version = result

    assert 0 <= probability <= 1
    assert mode == "heuristic_not_ml"
    assert version == "heuristic-v1"


def test_missing_model(lead):
    assert_fallback(service.predict(lead))


def test_corrupted_model(lead):
    path = service.get_settings().model_path

    with open(path, "wb") as f:
        f.write(b"invalid model artifact")

    assert_fallback(service.predict(lead))


def test_model_inference_failure(lead, monkeypatch):
    class BrokenModel:
        def predict_proba(self, features):
            raise ValueError("Invalid model input")

    monkeypatch.setattr(
        service, "load_model",
        lambda path: BrokenModel()
    )

    assert_fallback(service.predict(lead))


@pytest.mark.parametrize(
    "probability",
    [float("nan"), float("inf"), -0.2, 1.5]
)
def test_invalid_probability(
    lead, monkeypatch, probability
):
    model = SimpleNamespace(
        predict_proba=lambda features:
            np.array([[0.5, probability]])
    )

    monkeypatch.setattr(
        service, "load_model", lambda path: model
    )

    assert_fallback(service.predict(lead))


def test_valid_probability(lead, monkeypatch):
    model = SimpleNamespace(
        predict_proba=lambda features:
            np.array([[0.25, 0.75]])
    )

    monkeypatch.setattr(
        service, "load_model", lambda path: model
    )

    assert service.predict(lead) == (
        0.75, "demo_ml", "demo-logreg-v1"
    )


def test_converted_lead(lead):
    lead.lead_status = "Converted"

    assert service.predict(lead) == (
        1.0, "observed_converted",
        "observed-status-v1"
    )
