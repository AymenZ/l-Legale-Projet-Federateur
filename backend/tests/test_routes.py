"""Routes de gestion : profil, sessions, suppression d'analyse, partages, modification des annotations."""
from tests.conftest import CONTRACT_TEXT, approve_lawyer, auth_headers, login, make_admin

UNKNOWN_ID = "00000000-0000-0000-0000-000000000000"


def _me(client, headers) -> str:
    return client.get("/api/v1/users/me", headers=headers).json()["id"]


def _analysis(client, headers) -> str:
    response = client.post("/api/v1/analyze", headers=headers,
                           json={"title": "CDI test", "text": CONTRACT_TEXT, "synchronous": True})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_update_my_profile(client):
    h = auth_headers(client, "profil@test.fr")
    r = client.patch("/api/v1/users/me", headers=h, json={"full_name": "  Sarah   Ben Ali "})
    assert r.status_code == 200 and r.json()["full_name"] == "Sarah Ben Ali"
    assert client.patch("/api/v1/users/me", headers=h, json={"full_name": "x"}).status_code == 422
    assert "password" not in r.text  # ni mot de passe ni haché dans la réponse


def test_logout_all_revokes_every_session(client):
    h = auth_headers(client, "sessions@test.fr")
    tokens = [login(client, "sessions@test.fr").json()["refresh_token"] for _ in range(2)]
    assert client.post("/api/v1/auth/logout-all", headers=h).status_code == 204
    for token in tokens:
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": token}).status_code == 401


def test_admin_reads_user_detail(client):
    admin = auth_headers(client, "admin@test.fr")
    make_admin()
    user_id = _me(client, auth_headers(client, "detail@test.fr"))
    r = client.get(f"/api/v1/admin/users/{user_id}", headers=admin)
    assert r.status_code == 200 and r.json()["email"] == "detail@test.fr"
    assert client.get(f"/api/v1/admin/users/{UNKNOWN_ID}", headers=admin).status_code == 404


def test_delete_analysis_is_reserved_to_its_owner(client):
    owner, other = auth_headers(client, "proprio@test.fr"), auth_headers(client, "tiers@test.fr")
    aid = _analysis(client, owner)
    assert client.delete(f"/api/v1/analyses/{aid}", headers=other).status_code == 404
    assert client.delete(f"/api/v1/analyses/{aid}", headers=owner).status_code == 204
    assert client.get(f"/api/v1/analyses/{aid}", headers=owner).status_code == 404


def test_list_shares_and_edit_annotations(client):
    owner = auth_headers(client, "client@test.fr")
    lawyer = auth_headers(client, "maitre@test.fr", role="juriste")
    second = auth_headers(client, "confrere@test.fr", role="juriste")
    approve_lawyer("maitre@test.fr")
    approve_lawyer("confrere@test.fr")
    aid = _analysis(client, owner)
    shares = f"/api/v1/analyses/{aid}/shares"

    assert client.get(shares, headers=owner).json() == []
    for h in (lawyer, second):
        assert client.post(shares, headers=owner, json={"lawyer_id": _me(client, h)}).status_code == 201
    assert [s["lawyer_email"] for s in client.get(shares, headers=owner).json()] == ["maitre@test.fr",
                                                                                      "confrere@test.fr"]
    assert client.get(shares, headers=lawyer).status_code == 404  # seul le propriétaire voit les partages

    note_id = client.post(f"/api/v1/analyses/{aid}/annotations", headers=lawyer,
                          json={"body": "Premier avis sur le contrat.", "decision": "valide"}).json()["id"]
    note = f"/api/v1/annotations/{note_id}"
    changed = client.patch(note, headers=lawyer, json={"body": "Avis corrigé après relecture."}).json()
    assert changed["body"] == "Avis corrigé après relecture." and changed["decision"] == "valide"
    assert client.patch(note, headers=lawyer, json={"decision": None}).json()["decision"] is None

    # Un confrère qui voit l'analyse ne touche pas à l'annotation d'un autre
    assert client.patch(note, headers=second, json={"body": "Je réécris son avis."}).status_code == 403
    assert client.delete(note, headers=second).status_code == 403
    assert client.delete(note, headers=lawyer).status_code == 204
    assert client.get(f"/api/v1/analyses/{aid}/annotations", headers=owner).json() == []
