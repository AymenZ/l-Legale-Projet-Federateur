"""Crée (ou promeut) un compte administrateur. Les admins ne peuvent PAS être créés par l'API.

Usage (depuis backend/, venv activé) :
    python -m scripts.create_admin --email admin@ilegale.fr --name "Admin I-Légale"
Le mot de passe est demandé de façon masquée (jamais passé en argument ni affiché).
"""
import argparse
import getpass
import sys

from pydantic import ValidationError
from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User
from app.schemas.auth import check_password_policy
from app.services import audit_service


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", required=True)
    ap.add_argument("--name", required=True, help="Nom affiché")
    args = ap.parse_args()

    email = args.email.strip().lower()
    password = getpass.getpass("Mot de passe (10 caractères min., lettres et chiffres) : ")
    try:
        check_password_policy(password)
    except (ValueError, ValidationError) as exc:
        sys.exit(f"Mot de passe refusé : {exc}")
    if password != getpass.getpass("Confirmer le mot de passe : "):
        sys.exit("Les deux mots de passe ne correspondent pas.")

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, full_name=args.name.strip(), role="admin", hashed_password=hash_password(password))
            db.add(user)
            action = "créé"
        else:
            user.role, user.is_active, user.hashed_password = "admin", True, hash_password(password)
            action = "promu administrateur"
        db.flush()
        audit_service.record(db, "admin.created_by_script", target_type="user", target_id=user.id)
        db.commit()
    print(f"Compte {email} {action}.")


if __name__ == "__main__":
    main()
