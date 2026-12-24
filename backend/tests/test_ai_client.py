"""Client HTTP du service IA : le vrai code est testé, seul le transport réseau (httpx) est simulé."""
import httpx
import pytest

from app.core.config import settings
from app.core.exceptions import AIServiceTimeoutError, AIServiceUnavailableError, InvalidInputError

# Importées ici, avant que la fixture `fake_ai` ne les remplace dans le module.
from app.services.ai_client import analyze, health
from tests.conftest import FAKE_RESULT


def _reply(monkeypatch, status: int = 200, **kwargs) -> list[dict]:
    """httpx.post renvoie une réponse fixe ; retourne la liste des appels reçus."""
    calls: list[dict] = []

    def fake_post(url, **options):
        calls.append({"url": url, **options})
        return httpx.Response(status, **kwargs)

    monkeypatch.setattr(httpx, "post", fake_post)
    return calls


def test_valid_response_is_parsed_and_authenticated(monkeypatch):
    calls = _reply(monkeypatch, json=FAKE_RESULT)
    result, raw = analyze("texte", "client", 5)
    assert result.clauses[0].status == "non_conforme" and raw == FAKE_RESULT
    assert calls[0]["url"] == f"{settings.ai_service_url}/api/v1/analyze"
    assert calls[0]["headers"]["X-Internal-Token"] == settings.ai_service_token
    assert calls[0]["json"] == {"text": "texte", "mode": "client"}


@pytest.mark.parametrize(("network_error", "expected"), [
    (httpx.ReadTimeout("trop lent"), AIServiceTimeoutError),
    (httpx.ConnectError("service arrêté"), AIServiceUnavailableError),
])
def test_network_errors_become_business_errors(monkeypatch, network_error, expected):
    def failing_post(*args, **kwargs):
        raise network_error

    monkeypatch.setattr(httpx, "post", failing_post)
    with pytest.raises(expected):
        analyze("texte", "client", 5)


@pytest.mark.parametrize(("status", "kwargs", "expected"), [
    (422, {"json": {"detail": "Aucune clause détectée."}}, InvalidInputError),
    (422, {"text": "erreur"}, InvalidInputError),
    (401, {"json": {"detail": "Jeton interne invalide."}}, AIServiceUnavailableError),
    (500, {"text": "erreur"}, AIServiceUnavailableError),
    (200, {"text": "pas du JSON"}, AIServiceUnavailableError),
    (200, {"json": {**FAKE_RESULT, "clauses": []}}, AIServiceUnavailableError),  # réponse hors contrat
])
def test_bad_responses_become_business_errors(monkeypatch, status, kwargs, expected):
    _reply(monkeypatch, status, **kwargs)
    with pytest.raises(expected):
        analyze("texte", "client", 5)


def test_health(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: httpx.Response(200))
    assert health() is True

    def refused(*args, **kwargs):
        raise httpx.ConnectError("service arrêté")

    monkeypatch.setattr(httpx, "get", refused)
    assert health() is False
