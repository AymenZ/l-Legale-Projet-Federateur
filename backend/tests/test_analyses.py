"""Analyses : synchrone (201), tâche de fond (202), persistance, pannes du service IA, partage et annotations."""
from sqlalchemy import func, select

from app.core.exceptions import AIServiceTimeoutError, AIServiceUnavailableError
from app.db.session import SessionLocal
from app.models import ClauseAnalysis, ClauseSource
from tests.conftest import CONTRACT_TEXT, approve_lawyer, auth_headers


def _analyze(client, h, **body):
    payload = {"title": "CDI test", "text": CONTRACT_TEXT, **body}
    return client.post("/api/v1/analyze", headers=h, json=payload)


def test_synchronous_analysis_is_persisted(client):
    h = auth_headers(client, "s1@test.fr")
    r = _analyze(client, h, synchronous=True)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "success" and body["global_risk_level"] == "eleve" and body["mode"] == "client"
    assert [c["status"] for c in body["clauses"]] == ["non_conforme", "conforme"]
    assert body["clauses"][0]["sources"][0]["article_ref"] == "L1221-19"
    assert len(body["clauses"][0]["sources"]) == 1  # L9999-99 inconnue du corpus : écartée
    assert body["verdict_counts"] == {"conforme": 1, "non_conforme": 1, "a_verifier": 0}
    assert body["source_backed_rate"] == 1.0
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ClauseAnalysis)) == 2
        assert db.scalar(select(func.count()).select_from(ClauseSource)) == 2


def test_background_analysis_returns_202_then_success(client):
    h = auth_headers(client, "s2@test.fr")
    r = _analyze(client, h)
    assert r.status_code == 202 and r.headers["Location"].endswith(r.json()["id"])
    # TestClient exécute la tâche de fond après la réponse : l'analyse est terminée ici
    detail = client.get(f"/api/v1/analyses/{r.json()['id']}", headers=h).json()
    assert detail["status"] == "success" and len(detail["clauses"]) == 2


def test_mode_follows_role(client, fake_ai):
    h = auth_headers(client, "law@test.fr", role="juriste")
    assert _analyze(client, h, synchronous=True).json()["mode"] == "pro"
    assert fake_ai.calls[-1][1] == "pro"


def test_reanalysing_same_text_reuses_contract(client):
    h = auth_headers(client, "s3@test.fr")
    a, b = _analyze(client, h, synchronous=True).json(), _analyze(client, h, synchronous=True).json()
    assert a["contract_id"] == b["contract_id"] and a["id"] != b["id"]


def test_ai_service_errors_are_mapped(client, fake_ai):
    h = auth_headers(client, "s4@test.fr")
    fake_ai.error = AIServiceUnavailableError("Le service d'analyse est indisponible.")
    assert _analyze(client, h, synchronous=True).status_code == 503
    fake_ai.error = AIServiceTimeoutError("Le service d'analyse a mis trop de temps à répondre.")
    r = _analyze(client, h, synchronous=True)
    assert r.status_code == 504
    history = client.get("/api/v1/analyses?status=failed", headers=h).json()
    assert history["total"] == 2  # les échecs sont enregistrés, avec leur message


def test_background_failure_is_recorded(client, fake_ai):
    h = auth_headers(client, "s5@test.fr")
    fake_ai.error = AIServiceUnavailableError("Le service d'analyse est indisponible.")
    aid = _analyze(client, h).json()["id"]
    detail = client.get(f"/api/v1/analyses/{aid}", headers=h).json()
    assert detail["status"] == "failed" and "indisponible" in detail["error_message"]


def test_synchronous_refused_for_long_text(client, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "ai_sync_max_chars", 60)
    h = auth_headers(client, "s6@test.fr")
    assert _analyze(client, h, synchronous=True).status_code == 422


def test_analyze_request_validation(client):
    h = auth_headers(client, "s7@test.fr")
    assert client.post("/api/v1/analyze", headers=h, json={}).status_code == 422
    assert client.post("/api/v1/analyze", headers=h, json={"text": CONTRACT_TEXT}).status_code == 422  # sans titre
    assert client.post("/api/v1/analyze", headers=h,
                       json={"contract_id": "00000000-0000-0000-0000-000000000000"}).status_code == 404


def test_history_filters_and_isolation(client):
    alice, bob = auth_headers(client, "alice@test.fr"), auth_headers(client, "bob@test.fr")
    aid = _analyze(client, alice, synchronous=True).json()["id"]
    assert client.get("/api/v1/analyses", headers=alice).json()["total"] == 1
    assert client.get("/api/v1/analyses?date_from=2000-01-01&date_to=2000-12-31", headers=alice).json()["total"] == 0
    assert client.get("/api/v1/analyses", headers=bob).json()["total"] == 0
    assert client.get(f"/api/v1/analyses/{aid}", headers=bob).status_code == 404


def test_share_and_annotate_flow(client):
    owner = auth_headers(client, "owner@test.fr")
    lawyer = auth_headers(client, "maitre@test.fr", role="juriste", specialty="Droit social")
    other_lawyer = auth_headers(client, "autre@test.fr", role="juriste")
    lawyer_id = client.get("/api/v1/users/me", headers=lawyer).json()["id"]
    aid = _analyze(client, owner, synchronous=True).json()["id"]

    # Juriste non validé : partage impossible, annuaire vide
    assert client.post(f"/api/v1/analyses/{aid}/shares", headers=owner, json={"lawyer_id": lawyer_id}).status_code == 404
    assert client.get("/api/v1/lawyers", headers=owner).json() == []

    approve_lawyer("maitre@test.fr")
    approve_lawyer("autre@test.fr", listed=False)
    directory = client.get("/api/v1/lawyers", headers=owner).json()
    assert [d["email"] for d in directory] == ["maitre@test.fr"]
    assert client.get("/api/v1/lawyers", headers=lawyer).status_code == 403  # annuaire réservé aux clients

    assert client.post(f"/api/v1/analyses/{aid}/shares", headers=owner, json={"lawyer_id": lawyer_id}).status_code == 201
    assert client.post(f"/api/v1/analyses/{aid}/shares", headers=owner, json={"lawyer_id": lawyer_id}).status_code == 409

    # Le juriste destinataire lit et annote ; un autre juriste ne voit rien
    assert client.get(f"/api/v1/analyses/{aid}", headers=lawyer).json()["access"] == "shared"
    assert client.get(f"/api/v1/analyses/{aid}", headers=owner).json()["access"] == "owner"
    assert client.get(f"/api/v1/analyses/{aid}", headers=other_lawyer).status_code == 404
    shared = client.get("/api/v1/lawyers/me/shared-analyses", headers=lawyer).json()
    assert shared["total"] == 1
    clause_id = client.get(f"/api/v1/analyses/{aid}", headers=lawyer).json()["clauses"][0]["id"]
    note = client.post(f"/api/v1/analyses/{aid}/annotations", headers=lawyer,
                       json={"body": "Je confirme : la période d'essai est excessive.", "clause_id": clause_id,
                             "decision": "valide"})
    assert note.status_code == 201
    assert client.post(f"/api/v1/analyses/{aid}/annotations", headers=other_lawyer,
                       json={"body": "Je ne devrais pas pouvoir écrire ici."}).status_code == 404
    assert client.post(f"/api/v1/analyses/{aid}/annotations", headers=owner,
                       json={"body": "Un client n'annote pas."}).status_code == 403
    notes = client.get(f"/api/v1/analyses/{aid}/annotations", headers=owner).json()
    assert notes[0]["decision"] == "valide" and notes[0]["author_name"]

    # Révocation : le juriste perd l'accès
    assert client.delete(f"/api/v1/analyses/{aid}/shares/{lawyer_id}", headers=owner).status_code == 204
    assert client.get(f"/api/v1/analyses/{aid}", headers=lawyer).status_code == 404
