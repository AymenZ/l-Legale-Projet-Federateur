"""API interne du service IA : jeton obligatoire, validation, erreurs (modèles simulés)."""
import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import settings
from app.service import AIService
from tests.test_pipeline import CONTRACT


@pytest.fixture
def client(monkeypatch, fake_models):
    # Pas de préchauffage : aucun modèle n'est chargé.
    monkeypatch.setattr(main, "AIService", lambda warm_up: AIService(warm_up=False))
    with TestClient(main.app) as c:
        yield c


def _analyze(client, token: str | None = settings.ai_service_token, text: str = CONTRACT):
    headers = {"X-Internal-Token": token} if token else {}
    return client.post("/api/v1/analyze", headers=headers, json={"text": text, "mode": "client"})


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_analyze_returns_a_valid_contract_analysis(client):
    r = _analyze(client)
    assert r.status_code == 200, r.text
    assert r.json()["clauses"][0]["status"] == "non_conforme"


@pytest.mark.parametrize("token", [None, "mauvais-jeton"])
def test_token_is_required(client, token):
    assert _analyze(client, token).status_code == 401


def test_short_or_unusable_text_is_422(client):
    assert _analyze(client, text="trop court").status_code == 422
    assert _analyze(client, text=" " * 60).status_code == 422


def test_unreachable_llm_is_503(client, fake_models):
    fake_models.answer = ConnectionError("Ollama arrêté")
    assert _analyze(client).status_code == 503
