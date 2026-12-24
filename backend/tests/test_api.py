"""Tests demandés pour l'audit de la séance 6 : santé, analyse nominale (IA simulée), rejet 422,
preuve que le mock remplace bien le service IA, contraintes des DTOs."""
import httpx
import pytest
from pydantic import ValidationError

from app.main import app
from app.schemas.analysis import AnalyzeRequest
from app.services.ai_client import AIResult
from tests.conftest import CONTRACT_TEXT, FAKE_RESULT, auth_headers

PUBLIC_ROUTES = {"/api/v1/health", "/api/v1/auth/register", "/api/v1/auth/token", "/api/v1/auth/refresh"}


def _payload(**changes) -> dict:
    return {"title": "CDI test", "text": CONTRACT_TEXT, "synchronous": True, **changes}


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "I-Légale API"}


def test_detailed_health_reports_dependencies(client):
    assert client.get("/api/v1/health").json() == {"status": "ok", "database": "ok", "ai_service": "ok"}


def test_analyze_nominal(client):
    headers = auth_headers(client, "nominal@test.fr")
    response = client.post("/api/v1/analyze", headers=headers, json=_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "success"
    assert body["global_risk_level"] == "eleve"
    assert body["latency_ms"] == 1234
    assert body["source_backed_rate"] == 1.0  # indice de confiance affiché par le frontend
    assert body["llm_model"] == "fake-llm"
    assert {"id", "clauses", "verdict_counts", "disclaimer"} <= body.keys()


@pytest.mark.parametrize("payload", [
    _payload(text="Court"),  # moins de 50 caractères
    _payload(text=None),  # ni texte, ni contrat
    _payload(title=None),  # texte sans titre
    {},
])
def test_analyze_validation_error(client, fake_ai, payload):
    headers = auth_headers(client, "invalide@test.fr")
    response = client.post("/api/v1/analyze", headers=headers, json=payload)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert fake_ai.calls == []  # rejeté avant tout appel à l'IA


def test_mock_ai_service(client, fake_ai, monkeypatch):
    """Le mock intercepte l'appel : aucune requête HTTP ne part, et le résultat est toujours le même."""
    def no_network(*args, **kwargs):
        raise AssertionError("appel réseau interdit pendant les tests")

    monkeypatch.setattr(httpx, "post", no_network)
    headers = auth_headers(client, "mock@test.fr")
    results = [client.post("/api/v1/analyze", headers=headers, json=_payload()).json() for _ in range(2)]

    assert len(fake_ai.calls) == 2
    verdicts = [[(c["status"], c["explanation"]) for c in r["clauses"]] for r in results]
    assert verdicts[0] == verdicts[1] == [(c["status"], c["explanation"]) for c in FAKE_RESULT["clauses"]]


@pytest.mark.parametrize("changes", [
    {"text": "x" * 49}, {"text": "x" * 60_001}, {"title": "ab"},
    {"contract_id": "00000000-0000-0000-0000-000000000000"},  # texte ET contrat
    {"contract_id": "pas-un-uuid", "text": None},
])
def test_dto_constraints(changes):
    AnalyzeRequest(**_payload())  # le cas valide passe
    with pytest.raises(ValidationError):
        AnalyzeRequest(**_payload(**changes))


@pytest.mark.parametrize("changes", [
    {"clauses": []}, {"global_risk_level": "enorme"}, {"mode": "autre"},
    {"clauses": [{**FAKE_RESULT["clauses"][0], "status": "peut-etre"}]},
])
def test_ai_response_contract(changes):
    AIResult.model_validate(FAKE_RESULT)
    with pytest.raises(ValidationError):
        AIResult.model_validate({**FAKE_RESULT, **changes})


def test_every_private_route_requires_a_token(client):
    """Parcourt le schéma OpenAPI : une nouvelle route oubliée sans authentification fait échouer ce test."""
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        if path in PUBLIC_ROUTES:
            continue
        url = path
        for name in ("analysis_id", "annotation_id", "contract_id", "lawyer_id", "user_id"):
            url = url.replace("{" + name + "}", "00000000-0000-0000-0000-000000000000")
        for method in operations:
            assert client.request(method.upper(), url).status_code == 401, f"{method.upper()} {path}"
            checked += 1
    assert checked > 30
