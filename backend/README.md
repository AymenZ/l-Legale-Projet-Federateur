# Backend I-Légale — API REST (FastAPI)

API principale : comptes et authentification, contrats, analyses IA, collaboration client ↔ juriste,
administration. L'analyse elle-même est déléguée au **service IA** (`ai-service/`), appelé en HTTP.

```text
Frontend ──HTTPS/JSON──▶ backend (port 8000) ──HTTP + jeton interne──▶ ai-service (port 8001)
                              │                                             │
                              └──────────── PostgreSQL 16 + pgvector ◀──────┘
```

## Arborescence

```text
backend/
├── app/
│   ├── main.py                  # application FastAPI : middlewares (CORS, en-têtes de sécurité), erreurs, routes
│   ├── core/
│   │   ├── config.py            # configuration lue depuis ../.env (aucun secret dans le code)
│   │   ├── security.py          # hachage Argon2id, JWT d'accès, refresh tokens
│   │   └── exceptions.py        # erreurs métier -> codes HTTP (404, 409, 413, 422, 429, 503, 504)
│   ├── db/
│   │   ├── base.py              # base déclarative SQLAlchemy + convention de nommage
│   │   └── session.py           # moteur, sessions, dépendance get_db
│   ├── models/                  # tables (une par fichier ou par domaine)
│   │   ├── user.py              # User, LawyerProfile
│   │   ├── auth.py              # RefreshToken, LoginAttempt
│   │   ├── contract.py          # Contract
│   │   ├── analysis.py          # Analysis, ClauseAnalysis, ClauseSource
│   │   ├── sharing.py           # AnalysisShare, Annotation
│   │   ├── legal_article.py     # LegalArticle (corpus du RAG, rempli par ai-service)
│   │   └── audit.py             # AuditLog
│   ├── schemas/                 # DTOs Pydantic d'entrée / sortie (jamais les modèles ORM bruts)
│   ├── services/                # logique métier (les routes n'en contiennent pas)
│   │   ├── auth_service.py      # inscription, connexion, rotation des tokens, force brute
│   │   ├── contract_service.py  # dépôt, contrôle, stockage
│   │   ├── analysis_service.py  # lancement sync/async, persistance, accès, partage, annotations
│   │   ├── ai_client.py         # appel du service IA + validation de sa réponse
│   │   ├── admin_service.py     # comptes, validation des juristes, statistiques, audit
│   │   └── …                    # user, lawyer, audit, text_extraction, file_storage
│   └── api/
│       ├── deps.py              # utilisateur courant, contrôle des rôles, pagination
│       └── v1/
│           ├── router.py        # assemble les routes sous /api/v1
│           └── endpoints/       # auth, users, contracts, analyses, lawyers, admin, health
├── migrations/                  # Alembic (0001 schéma, 0002 index plein texte, 0003 auth/rôles/partage/audit)
├── scripts/create_admin.py      # seul moyen de créer un administrateur
├── seed/seed.sql                # données de test
├── tests/                       # pytest : base de test dédiée, service IA simulé
├── storage/uploads/             # fichiers déposés (ignoré par Git)
├── alembic.ini
└── requirements.txt
```

Règle des couches : **routes** (HTTP, DTOs, codes de statut) → **services** (règles métier) → **modèles** (ORM).

## Démarrer

Prérequis : `docker compose up -d` à la racine, et un `.env` complet (voir `.env.example` : `SECRET_KEY` et
`AI_SERVICE_TOKEN` doivent être générés, l'API refuse de démarrer avec les valeurs d'exemple).

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Documentation interactive : http://localhost:8000/docs (bouton **Authorize** : e-mail dans `username`).

Le service IA se lance à part (voir `ai-service/README.md`) :

```powershell
cd ai-service
uvicorn app.main:app --port 8001
```

Sans lui, toute l'API fonctionne sauf `POST /analyze` (réponse 503, ou analyse en échec si elle tourne en tâche de fond).

**Créer un administrateur** (mot de passe demandé de façon masquée) :

```powershell
python -m scripts.create_admin --email admin@ilegale.fr --name "Admin I-Légale"
```

**Tests** (le conteneur PostgreSQL doit tourner ; une base `federateur_test` est créée et migrée automatiquement) :

```powershell
python -m pytest
```

## Rôles et droits

| Rôle | Comment l'obtenir | Ce qu'il peut faire |
|---|---|---|
| `client` | Inscription libre | Déposer et analyser ses contrats, voir l'annuaire, partager une analyse avec un juriste |
| `juriste` | Inscription, puis **validation par un admin** | Analyses en mode « pro » ; lire et annoter les analyses partagées avec lui ; apparaître dans l'annuaire |
| `admin` | Script `create_admin` uniquement | Gérer les comptes, valider les juristes, statistiques, journal d'audit. Ne lit pas le contenu des contrats |

Un utilisateur n'accède qu'à ses propres contrats et analyses. Une ressource d'un autre utilisateur renvoie
**404** (et non 403), pour ne pas révéler son existence.

## Analyse : synchrone ou en tâche de fond

`POST /api/v1/analyze` avec `contract_id`, ou avec `title` + `text` :

- `synchronous: false` (défaut) : **202 Accepted** immédiatement, l'analyse tourne en tâche de fond ; suivre
  `GET /api/v1/analyses/{id}` (en-tête `Location`) jusqu'à `success` ou `failed`. Un contrat complet prend ~1 min.
- `synchronous: true` : **201 Created** avec le résultat complet ; réservé aux textes de moins de 4 000 caractères.

Le mode d'analyse découle du rôle : `client` pour un client, `pro` pour un juriste.

## Sécurité

| Mesure | Détail |
|---|---|
| Authentification | OAuth2 (flux mot de passe) ; JWT d'accès HS256 de 15 min, algorithme imposé au décodage |
| Refresh tokens | Aléatoires (512 bits), seule l'empreinte SHA-256 est stockée ; rotation à chaque usage ; réutilisation d'un ancien token = toute la session révoquée |
| Mots de passe | Argon2id (pwdlib) ; 10 caractères min. avec lettres et chiffres, sans l'e-mail ; anciens hachés bcrypt convertis à la connexion |
| Force brute | 5 échecs par compte ou 20 par IP en 15 min → 429 avec `Retry-After` ; message d'erreur identique pour un e-mail inconnu ou un mauvais mot de passe |
| Sessions | Changement de mot de passe, désactivation ou changement de rôle → sessions révoquées ; le rôle est relu en base à chaque requête |
| Fichiers | PDF/DOCX vérifiés sur leur contenu, 10 Mo max (refus avant lecture), renommés aléatoirement, stockés hors Git |
| Service IA | Jeton interne partagé (`X-Internal-Token`), comparé en temps constant ; réponse validée par Pydantic |
| Réponses | En-têtes `nosniff`, `X-Frame-Options: DENY`, `no-store` ; CORS limité aux origines du `.env` ; erreurs 500 sans détail interne ; Swagger désactivé en production |
| Traçabilité | Journal d'audit (connexions, échecs, rôles, partages, suppressions) |
| RGPD | `DELETE /users/me` supprime le compte, ses contrats, fichiers et analyses |

## Codes HTTP

`200` lecture · `201` création · `202` analyse lancée · `204` suppression · `401` non authentifié ·
`403` rôle insuffisant · `404` introuvable · `409` conflit (doublon, partage existant) · `413` fichier trop gros ·
`422` données invalides · `429` trop de tentatives · `503` service IA indisponible · `504` service IA trop lent.
