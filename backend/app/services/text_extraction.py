"""Extraction du texte d'un contrat déposé. Le type est vérifié sur le CONTENU (signature binaire),
pas seulement sur l'extension ou le Content-Type envoyés par le client."""
import io
import re

from app.core.config import settings
from app.core.exceptions import InvalidInputError

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"  # un .docx est une archive ZIP


def detect_type(filename: str, content: bytes) -> str:
    name = (filename or "").lower()
    if content.startswith(PDF_MAGIC) and name.endswith(".pdf"):
        return "pdf"
    if content.startswith(ZIP_MAGIC) and name.endswith(".docx"):
        return "docx"
    raise InvalidInputError("Format non supporté : seuls les fichiers PDF (texte) et DOCX sont acceptés.")


def clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract(kind: str, content: bytes) -> str:
    try:
        if kind == "pdf":
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(content))
            if reader.is_encrypted:
                raise InvalidInputError("PDF protégé par mot de passe : impossible de le lire.")
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        else:
            import docx

            document = docx.Document(io.BytesIO(content))
            text = "\n".join(p.text for p in document.paragraphs)
    except InvalidInputError:
        raise
    except Exception as exc:  # fichier corrompu : jamais d'erreur 500
        raise InvalidInputError("Fichier illisible ou corrompu.") from exc
    return validate_text(clean_text(text))


def validate_text(text: str) -> str:
    if len(text) < 50:
        raise InvalidInputError("Le contrat ne contient pas de texte exploitable (document vide ou scanné ?).")
    if len(text) > settings.max_contract_chars:
        raise InvalidInputError(
            f"Contrat trop long ({len(text)} caractères, maximum {settings.max_contract_chars})."
        )
    return text
