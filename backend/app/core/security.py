"""Primitives de sécurité : hachage des mots de passe, JWT d'accès, refresh tokens opaques."""
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import settings

# Argon2id pour tout nouveau mot de passe (recommandation OWASP) ; bcrypt accepté en lecture
# (comptes du seed) puis converti en Argon2 à la connexion suivante.
password_hash = PasswordHash((Argon2Hasher(), BcryptHasher()))

# Haché factice : vérifié quand l'e-mail n'existe pas, pour que le temps de réponse ne révèle pas
# si un compte existe (énumération d'utilisateurs).
_DUMMY_HASH = password_hash.hash("mot-de-passe-factice-pour-temps-constant")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> tuple[bool, str | None]:
    """Retourne (valide, nouveau_hash_si_à_mettre_à_jour)."""
    if hashed is None:
        password_hash.verify(password, _DUMMY_HASH)
        return False, None
    try:
        return password_hash.verify_and_update(password, hashed)
    except Exception:  # hash illisible : traité comme un échec, jamais comme une erreur 500
        return False, None


# --------------------------------------------------------------------------- JWT d'accès
ACCESS_TOKEN_TYPE = "access"  # noqa: S105 (type de token, pas un secret)


def create_access_token(user_id: uuid.UUID, role: str) -> tuple[str, int]:
    """JWT court signé (HS256). Retourne (token, durée de validité en secondes)."""
    now = datetime.now(UTC)
    expires = timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": ACCESS_TOKEN_TYPE,
        "iat": now,
        "exp": now + expires,
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, int(expires.total_seconds())


def decode_access_token(token: str) -> dict:
    """Lève jwt.InvalidTokenError si le token est invalide, expiré ou n'est pas un token d'accès.
    L'algorithme est imposé (pas de « alg: none » ni de confusion d'algorithme)."""
    payload = jwt.decode(
        token, settings.secret_key, algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "iat", "type"]},
    )
    if payload.get("type") != ACCESS_TOKEN_TYPE:
        raise jwt.InvalidTokenError("type de token inattendu")
    return payload


# --------------------------------------------------------------------------- refresh tokens
def new_refresh_token() -> str:
    """Token opaque aléatoire (512 bits). Seule son empreinte est stockée en base."""
    return secrets.token_urlsafe(64)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
