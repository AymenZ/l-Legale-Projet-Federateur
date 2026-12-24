"""Stockage des fichiers déposés, hors du dépôt Git (dossier backend/storage/uploads, ignoré).

Les fichiers sont renommés avec un identifiant aléatoire : le nom fourni par l'utilisateur n'est
jamais utilisé comme chemin (pas de traversée de répertoire), il est seulement conservé en base."""
import uuid
from pathlib import Path

from app.core.config import settings


def save(user_id: uuid.UUID, kind: str, content: bytes) -> str:
    folder = settings.upload_dir / str(user_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{uuid.uuid4().hex}.{kind}"
    path.write_bytes(content)
    return str(path.relative_to(settings.upload_dir).as_posix())


def resolve(relative_path: str) -> Path:
    base = settings.upload_dir.resolve()
    path = (base / relative_path).resolve()
    if base not in path.parents:  # défense en profondeur : le chemin doit rester dans le dossier
        raise ValueError("chemin de fichier invalide")
    return path


def delete(relative_path: str | None) -> None:
    if relative_path:
        try:
            resolve(relative_path).unlink(missing_ok=True)
        except ValueError:
            pass
