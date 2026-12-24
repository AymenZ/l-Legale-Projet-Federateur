"""Dépôt de contrats : texte, fichier DOCX, contrôles de type et de taille, isolation entre utilisateurs."""
import io

import docx
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import ContractFile
from tests.conftest import CONTRACT_TEXT, auth_headers


def _docx_bytes(text: str) -> bytes:
    document = docx.Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_text_contract_crud(client):
    h = auth_headers(client, "c1@test.fr")
    r = client.post("/api/v1/contracts/text", headers=h, json={"title": "CDI test", "text": CONTRACT_TEXT})
    assert r.status_code == 201
    cid = r.json()["id"]
    assert client.post("/api/v1/contracts/text", headers=h, json={"title": "Doublon", "text": CONTRACT_TEXT}).status_code == 409
    listing = client.get("/api/v1/contracts", headers=h).json()
    assert listing["total"] == 1 and listing["items"][0]["id"] == cid
    assert "extracted_text" in client.get(f"/api/v1/contracts/{cid}", headers=h).json()
    assert client.delete(f"/api/v1/contracts/{cid}", headers=h).status_code == 204
    assert client.get(f"/api/v1/contracts/{cid}", headers=h).status_code == 404


def test_docx_upload_and_download(client):
    h = auth_headers(client, "c2@test.fr")
    content = _docx_bytes(CONTRACT_TEXT)
    r = client.post("/api/v1/contracts", headers=h, data={"title": "CDI Word"},
                    files={"file": ("contrat signé.docx", content, "application/octet-stream")})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["source_type"] == "docx" and body["file_size_bytes"] == len(content)
    dl = client.get(f"/api/v1/contracts/{body['id']}/file", headers=h)
    assert dl.status_code == 200 and dl.content == content
    assert "contrat%20sign%C3%A9.docx" in dl.headers["content-disposition"]
    # Le fichier est en base (le disque d'un hébergeur est effacé) et disparaît avec le contrat
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ContractFile)) == 1
    assert client.delete(f"/api/v1/contracts/{body['id']}", headers=h).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ContractFile)) == 0


def test_upload_rejects_spoofed_and_unsupported_files(client):
    h = auth_headers(client, "c3@test.fr")
    fake_pdf = client.post("/api/v1/contracts", headers=h, data={"title": "Faux PDF"},
                           files={"file": ("contrat.pdf", b"MZ\x90\x00 executable", "application/pdf")})
    assert fake_pdf.status_code == 422
    broken_pdf = client.post("/api/v1/contracts", headers=h, data={"title": "PDF cassé"},
                             files={"file": ("contrat.pdf", b"%PDF-1.4\n" + bytes(range(256)), "application/pdf")})
    assert broken_pdf.status_code == 422


def test_upload_size_limit(client, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    h = auth_headers(client, "c4@test.fr")
    big = b"PK\x03\x04" + b"0" * (2 * 1024 * 1024)
    r = client.post("/api/v1/contracts", headers=h, data={"title": "Trop gros"},
                    files={"file": ("contrat.docx", big, "application/octet-stream")})
    assert r.status_code == 413


def test_users_cannot_see_each_others_contracts(client):
    alice, bob = auth_headers(client, "alice@test.fr"), auth_headers(client, "bob@test.fr")
    cid = client.post("/api/v1/contracts/text", headers=alice, json={"title": "Privé", "text": CONTRACT_TEXT}).json()["id"]
    assert client.get(f"/api/v1/contracts/{cid}", headers=bob).status_code == 404  # 404, pas 403 : rien ne fuit
    assert client.delete(f"/api/v1/contracts/{cid}", headers=bob).status_code == 404
    assert client.get("/api/v1/contracts", headers=bob).json()["total"] == 0


def test_validation_errors_are_422(client):
    h = auth_headers(client, "c5@test.fr")
    r = client.post("/api/v1/contracts/text", headers=h, json={"title": "x", "text": "trop court"})
    assert r.status_code == 422 and r.json()["code"] == "validation_error"
