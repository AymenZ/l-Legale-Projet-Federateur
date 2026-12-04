# Seed de test

Données de développement : 3 utilisateurs (2 clients, 1 juriste listé), 4 articles, 2 contrats,
2 analyses, 3 verdicts de clauses et 4 citations. Mot de passe de tous les comptes : `Password123!`.

À lancer **après** `alembic upgrade head` (le schéma doit exister). Le script est rejouable.

```powershell
Get-Content backend/seed/seed.sql | docker exec -i federateur_postgres psql -U postgres -d federateur_db
```

(adapter `-U` et `-d` si tu as changé `POSTGRES_USER` / `POSTGRES_DB` dans `.env`)
