"""DTOs d'authentification. La politique de mot de passe est appliquée ici (422 si non respectée)."""
import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


def check_password_policy(password: str) -> str:
    if len(password) < 10:
        raise ValueError("le mot de passe doit contenir au moins 10 caractères")
    if not re.search(r"[A-Za-zÀ-ÿ]", password) or not re.search(r"\d", password):
        raise ValueError("le mot de passe doit contenir au moins une lettre et un chiffre")
    return password


class RegisterRequest(BaseModel):
    """Inscription publique : client ou juriste. Un juriste reste « en attente » jusqu'à validation par
    un admin. Le rôle admin ne peut PAS être demandé ici (créé uniquement par script)."""
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: Literal["client", "juriste"] = "client"
    specialty: str | None = Field(default=None, max_length=150, description="Juriste uniquement")
    city: str | None = Field(default=None, max_length=100, description="Juriste uniquement")

    _password_policy = field_validator("password")(check_password_policy)

    @field_validator("full_name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("nom trop court")
        return v

    @model_validator(mode="after")
    def _password_not_email(self):
        local = self.email.split("@")[0].lower()
        if len(local) >= 4 and local in self.password.lower():
            raise ValueError("le mot de passe ne doit pas contenir l'adresse e-mail")
        return self


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int = Field(description="Durée de validité du token d'accès, en secondes")


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=200)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)

    _password_policy = field_validator("new_password")(check_password_policy)


class AccountDeleteRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128, description="Confirmation par le mot de passe")
