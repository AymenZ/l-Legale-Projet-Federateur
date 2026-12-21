"""Administration (RBAC, validation des juristes, statistiques, audit) et suppression de compte (RGPD)."""
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import Contract
from tests.conftest import CONTRACT_TEXT, PASSWORD, auth_headers, login, make_admin, register


def _admin_headers(client):
    register(client, "admin@test.fr")
    make_admin("admin@test.fr")
    return {"Authorization": f"Bearer {login(client, 'admin@test.fr').json()['access_token']}"}


def test_admin_routes_are_forbidden_to_others(client):
    h = auth_headers(client, "client@test.fr")
    for url in ("/api/v1/admin/users", "/api/v1/admin/stats", "/api/v1/admin/audit-logs"):
        assert client.get(url, headers=h).status_code == 403
    assert client.get("/api/v1/admin/users").status_code == 401


def test_lawyer_approval_flow(client):
    admin = _admin_headers(client)
    lawyer = auth_headers(client, "maitre@test.fr", role="juriste")
    profile = client.get("/api/v1/lawyers/me/profile", headers=lawyer).json()
    assert profile["status"] == "pending"
    # En attente : ne peut pas s'inscrire à l'annuaire ni consulter les analyses partagées
    assert client.patch("/api/v1/lawyers/me/profile", headers=lawyer, json={"is_listed": True}).status_code == 409
    assert client.get("/api/v1/lawyers/me/shared-analyses", headers=lawyer).status_code == 403

    pending = client.get("/api/v1/admin/users?lawyer_status=pending", headers=admin).json()
    assert pending["total"] == 1
    uid = pending["items"][0]["id"]
    assert client.post(f"/api/v1/admin/lawyers/{uid}/review", headers=admin,
                       json={"decision": "approve"}).json()["lawyer_profile"]["status"] == "approved"
    assert client.patch("/api/v1/lawyers/me/profile", headers=lawyer, json={"is_listed": True}).status_code == 200
    assert client.get("/api/v1/lawyers/me/shared-analyses", headers=lawyer).status_code == 200


def test_deactivation_blocks_access_immediately(client):
    admin = _admin_headers(client)
    user = auth_headers(client, "bad@test.fr")
    uid = client.get("/api/v1/users/me", headers=user).json()["id"]
    assert client.patch(f"/api/v1/admin/users/{uid}", headers=admin, json={"is_active": False}).status_code == 200
    assert client.get("/api/v1/users/me", headers=user).status_code == 401  # token encore valide, mais compte désactivé
    assert login(client, "bad@test.fr").status_code == 403


def test_admin_cannot_lock_himself_out(client):
    admin = _admin_headers(client)
    me = client.get("/api/v1/users/me", headers=admin).json()["id"]
    assert client.patch(f"/api/v1/admin/users/{me}", headers=admin, json={"is_active": False}).status_code == 403
    assert client.patch(f"/api/v1/admin/users/{me}", headers=admin, json={"role": "client"}).status_code == 403


def test_stats_and_audit_log(client):
    admin = _admin_headers(client)
    h = auth_headers(client, "user@test.fr")
    client.post("/api/v1/analyze", headers=h, json={"title": "CDI", "text": CONTRACT_TEXT, "synchronous": True})
    stats = client.get("/api/v1/admin/stats", headers=admin).json()
    assert stats["users_by_role"] == {"admin": 1, "client": 1}
    assert stats["analyses_by_status"] == {"success": 1} and stats["clause_verdicts"]["non_conforme"] == 1
    actions = [e["action"] for e in client.get("/api/v1/admin/audit-logs?size=100", headers=admin).json()["items"]]
    assert {"user.register", "auth.login", "contract.create", "analysis.start"} <= set(actions)


def test_account_deletion_removes_everything(client):
    h = auth_headers(client, "gdpr@test.fr")
    client.post("/api/v1/contracts/text", headers=h, json={"title": "CDI", "text": CONTRACT_TEXT})
    assert client.request("DELETE", "/api/v1/users/me", headers=h, json={"password": "MauvaisMotDePasse1"}).status_code == 401
    assert client.request("DELETE", "/api/v1/users/me", headers=h, json={"password": PASSWORD}).status_code == 204
    assert login(client, "gdpr@test.fr").status_code == 401
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Contract)) == 0
