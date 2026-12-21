"""Extraction du texte d'un contrat (PDF, DOCX ou texte collé)."""
import re
from pathlib import Path

MAX_CHARS = 60_000  # protège la mémoire et la latence


class InvalidInputError(ValueError):
    """Entrée inexploitable : vide, illisible ou format non supporté."""


def _clean(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(source: str | Path) -> str:
    """`source` : chemin d'un fichier .pdf / .docx / .txt, ou texte brut collé."""
    if isinstance(source, Path) or (isinstance(source, str) and len(source) < 260 and Path(source).is_file()):
        path = Path(source)
        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                from pypdf import PdfReader

                text = "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
            elif suffix == ".docx":
                import docx

                text = "\n".join(p.text for p in docx.Document(str(path)).paragraphs)
            elif suffix in {".txt", ".md"}:
                text = path.read_text(encoding="utf-8", errors="replace")
            else:
                raise InvalidInputError(f"Format non supporté : {suffix or 'sans extension'}")
        except InvalidInputError:
            raise
        except Exception as exc:  # fichier corrompu, PDF protégé, etc.
            raise InvalidInputError(f"Fichier illisible ({path.name}) : {exc}") from exc
    else:
        text = source
    return validate_text(text)


def validate_text(text: str) -> str:
    """Nettoie et valide un texte de contrat déjà extrait (texte collé, ou envoyé par le backend)."""
    text = _clean(text)
    if not text:
        raise InvalidInputError("Le contrat est vide ou ne contient aucun texte exploitable (PDF scanné ?).")
    if len(text) > MAX_CHARS:
        raise InvalidInputError(f"Contrat trop long ({len(text)} caractères, maximum {MAX_CHARS}).")
    return text
