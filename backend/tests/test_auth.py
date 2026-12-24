"""Inscription, connexion OAuth2, JWT, rotation des refresh tokens, déconnexion, force brute."""
from datetime import UTC, datetime, timedelta

import jwt
from starlette.requests import Request

from app.api.deps import client_ip
from app.core.config import settings
from tests.conftest import PASSWORD, login, register


def test_register_and_login_returns_tokens(client):
    r = register(client, "alice@test.fr")
    assert r.status_code == 201
    body = r.json()
    assert body["role"] == "client" and "password" not in str(body).lower()
    tokens = login(client, "alice@test.fr").json()
    assert tokens["token_type"] == "bearer" and tokens["expires_in"] == settings.access_token_expire_minutes * 60
    me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200 and me.json()["email"] == "alice@test.fr"


def test_email_is_case_insensitive_and_unique(client):
    assert register(client, "Bob@Test.fr").status_code == 201
    assert register(client, "bob@test.fr").status_code == 409
    assert login(client, "BOB@TEST.FR").status_code == 200


def test_password_policy(client):
    assert register(client, "weak@test.fr", password="court1").status_code == 422
    assert register(client, "weak@test.fr", password="seulementdeslettres").status_code == 422
    assert register(client, "weak@test.fr", password="weak123456789").status_code == 422  # contient l'e-mail


def test_admin_role_cannot_be_self_assigned(client):
    assert register(client, "evil@test.fr", role="admin").status_code == 422


def test_wrong_password_and_unknown_email_give_same_error(client):
    register(client, "carol@test.fr")
    a, b = login(client, "carol@test.fr", "MauvaisMotDePasse1"), login(client, "nobody@test.fr")
    assert a.status_code == b.status_code == 401
    assert a.json()["detail"] == b.json()["detail"]  # pas d'énumération des comptes


def test_brute_force_is_rate_limited(client):
    register(client, "dave@test.fr")
    for _ in range(settings.login_max_failures_per_account):
        assert login(client, "dave@test.fr", "MauvaisMotDePasse1").status_code == 401
    r = login(client, "dave@test.fr")  # même le bon mot de passe est refusé pendant le blocage
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_protected_route_requires_valid_token(client):
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get("/api/v1/users/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401
    expired = jwt.encode({"sub": "00000000-0000-0000-0000-000000000000", "type": "access", "iat": datetime.now(UTC),
                          "exp": datetime.now(UTC) - timedelta(minutes=1)}, settings.secret_key, "HS256")
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    forged = jwt.encode({"sub": "x", "type": "access", "iat": 0, "exp": 9999999999}, "autre-secret-" * 4, "HS256")
    assert client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_refresh_rotation_and_reuse_detection(client):
    register(client, "erin@test.fr")
    first = login(client, "erin@test.fr").json()
    second = client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert second.status_code == 200
    new = second.json()
    assert new["refresh_token"] != first["refresh_token"]
    # Réutiliser l'ancien refresh token = vol présumé : refus ET révocation de toute la session
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": first["refresh_token"]}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": new["refresh_token"]}).status_code == 401


def test_logout_revokes_refresh_token(client):
    register(client, "fred@test.fr")
    tokens = login(client, "fred@test.fr").json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}, headers=headers).status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401


def test_change_password_revokes_sessions(client):
    register(client, "gina@test.fr")
    tokens = login(client, "gina@test.fr").json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    r = client.post("/api/v1/users/me/password", headers=headers,
                    json={"current_password": PASSWORD, "new_password": "NouveauMotDePasse9"})
    assert r.status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    assert login(client, "gina@test.fr").status_code == 401
    assert login(client, "gina@test.fr", "NouveauMotDePasse9").status_code == 200


def test_client_ip_accepts_only_real_addresses():
    for host, expected in (("203.0.113.7", "203.0.113.7"), ("x" * 200, None), ("2001:db8::1", "2001:db8::1")):
        assert client_ip(Request({"type": "http", "client": (host, 0)})) == expected


def test_security_headers(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.headers["X-Content-Type-Options"] == "nosniff" and r.headers["X-Frame-Options"] == "DENY"


def test_refresh_token_cookie_flow(client):
    """Frontend : le refresh token voyage dans un cookie httpOnly, jamais lu par le JavaScript."""
    register(client, "henri@test.fr")
    r = login(client, "henri@test.fr")
    cookie = r.headers["set-cookie"]
    assert "ilegale_refresh=" in cookie and "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert "Path=/api/v1/auth" in cookie
    refreshed = client.post("/api/v1/auth/refresh")  # sans corps : le cookie suffit
    assert refreshed.status_code == 200
    headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.post("/api/v1/auth/refresh").status_code == 401  # cookie effacé, session révoquée
