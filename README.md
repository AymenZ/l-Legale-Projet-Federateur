<div align="center">

# ⚖️ I-Légale

**Vérifiez la conformité d'un contrat de travail au droit français, clause par clause, avec les articles du Code du travail à l'appui.**

[![CI Status](https://github.com/AymenZ/l-Legale-Projet-Federateur/actions/workflows/ci.yml/badge.svg)](https://github.com/AymenZ/l-Legale-Projet-Federateur/actions/workflows/ci.yml)
![Statut](https://img.shields.io/badge/statut-en%20d%C3%A9veloppement-orange)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js%2016-000000?logo=nextdotjs&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

</div>

> I-Légale est une application web qui analyse un contrat de travail clause par clause et indique si chacune est **conforme**, **non conforme** ou **à vérifier**.
> Un **RAG** construit sur le Code du travail cite à chaque fois les articles applicables, sans jamais inventer de source.
> Elle s'adresse aux salariés, aux petits employeurs et aux juristes.

*Projet Fédérateur — Classe ISIL 3-1 · Module Développement Fullstack & Intégration IA*
**Site en ligne :** https://l-legale-projet-federateur.vercel.app
---

## Sommaire

- [Problème et utilisateurs](#-problème-et-utilisateurs)
- [Comment fonctionne l'IA](#-comment-fonctionne-lia)
- [Fonctionnalités](#-fonctionnalités)
- [Architecture et stack](#-architecture-et-stack)
- [Structure du dépôt](#-structure-du-dépôt)
- [Prérequis d'installation](#-prérequis-dinstallation)
- [Mode d'emploi](#-mode-demploi)
- [Backend](#-backend)
- [Service IA](#-service-ia)
- [Frontend](#-frontend)
- [Tests et CI/CD](#-tests-et-cicd)
- [Images Docker](#-images-docker)
- [Déploiement en ligne](#-déploiement-en-ligne)
- [Données et sources](#-données-et-sources)
- [Workflow Git](#-workflow-git)
- [Feuille de route](#-feuille-de-route)
- [Équipe](#-équipe)
- [Documentation](#-documentation)
- [Avertissement](#-avertissement)

---

## 🎯 Problème et utilisateurs

Un salarié qui reçoit un contrat de travail, ou un petit employeur qui le rédige à partir d'un modèle trouvé en ligne, ne peut pas facilement savoir si chaque clause respecte la loi : période d'essai, non-concurrence, durée du travail, rémunération, rupture, mobilité… Il doit chercher à la main dans des milliers d'articles ou payer un juriste. Une clause irrégulière passe alors inaperçue et peut causer un litige.

I-Légale remplace cette recherche manuelle, qui prend plusieurs dizaines de minutes, par une analyse en moins d'une minute.

| Utilisateur | Besoin |
|---|---|
| **Client** : salarié ou dirigeant de TPE, sans formation juridique | Savoir quelles clauses sont conformes, risquées ou à faire vérifier, avec des explications simples |
| **Juriste** : juriste RH ou avocat en droit social | Obtenir un pré-audit sourcé, avec les articles applicables, pour gagner du temps sur les vérifications répétitives |

## 🤖 Comment fonctionne l'IA

Une même règle s'écrit de dizaines de façons dans un contrat : des règles `if/else` ne suffisent pas. Un LLM seul inventerait des articles ou citerait des règles abrogées. Le **RAG** (*Retrieval-Augmented Generation*) ancre donc chaque verdict sur le texte légal en vigueur et impose la citation des sources. Quand rien de pertinent n'est retrouvé, le système répond **« à vérifier »** et n'invente jamais.

```mermaid
flowchart TD
    A["Contrat (PDF, DOCX ou texte collé)"] --> B["Extraction du texte"]
    B --> C["Segmentation en clauses"]
    C --> D["Retrieval des top-k articles dans pgvector"]
    D --> E["LLM : verdict par clause, à partir des extraits uniquement"]
    E --> F{"Validation déterministe : schéma Pydantic + articles cités présents dans les extraits"}
    F -- valide --> G["Résultat JSON avec citations"]
    F -- rejeté --> H["Nouvel essai, sinon statut « à vérifier »"]
```

Le garde-fou anti-hallucination est **déterministe** : un article cité qui ne figure pas dans les passages récupérés est rejeté par la validation, quoi qu'ait écrit le LLM.

### Exemple de sortie

```json
{
  "clause_id": "c3",
  "category": "periode_essai",
  "status": "non_conforme",
  "risk_level": "eleve",
  "explanation": "Durée supérieure au maximum prévu par la loi.",
  "suggested_correction": "Ramener la durée à ...",
  "sources": [{ "article_ref": "L1221-19", "extract": "..." }]
}
```

`status` ∈ { `conforme`, `non_conforme`, `a_verifier` } · `risk_level` ∈ { `faible`, `moyen`, `eleve` }

*Exemple illustratif. Le schéma complet est décrit dans [`docs/fiche_cadrage.md`](docs/fiche_cadrage.md).*

## ✅ Fonctionnalités

Le périmètre est priorisé avec la méthode MoSCoW. Le détail (10 User Stories avec critères d'acceptation) est dans l'onglet **Projects** du dépôt.

| Priorité | Fonctionnalités |
|---|---|
| **Must Have** (MVP) | Authentification à deux rôles (client / juriste) · Dépôt d'un contrat (PDF, DOCX, texte) · Analyse RAG clause par clause avec citation des articles en vigueur · Tableau de bord réactif · Sauvegarde des analyses en base |
| **Should Have** | Profondeur d'analyse selon le rôle et signalement `needs_professional` · Mise en relation avec un juriste (liste avec email) · Historique des analyses avec filtre par date |
| **Could Have** | Export PDF · Validation par un juriste · Mode sombre · Notifications email |
| **Won't Have** | Paiement · Messagerie et prise de rendez-vous · Signature électronique · Autres types de contrat ou autres juridictions · Application mobile · Fine-tuning de LLM |

## 🧱 Architecture et stack

```mermaid
flowchart LR
    U["Utilisateur (client ou juriste)"] --> F["Frontend<br/>Next.js + Tailwind"]
    F -- "HTTPS / JSON" --> B["API FastAPI<br/>auth JWT, routes, validation"]
    B -- "HTTP + jeton interne" --> S["Service IA (FastAPI)<br/>pipeline RAG"]
    B -- "SQLAlchemy" --> D[("PostgreSQL 16<br/>+ pgvector")]
    S -- "recherche vectorielle" --> D
    S --> L["LLM local<br/>Ollama"]
```

| Couche | Technologies |
|---|---|
| **Frontend** | Next.js (React, TypeScript) + Tailwind CSS |
| **Backend** | FastAPI, Pydantic, SQLAlchemy + Alembic, authentification JWT |
| **Base de données** | PostgreSQL 16 + extension pgvector |
| **IA / Moteur** | Pipeline RAG écrit en Python · embeddings BGE-M3 (`sentence-transformers`) · LLM local avec Ollama (`llama3.1:8b`) · `pypdf` et `python-docx` pour l'extraction |
| **Qualité / CI** | Pytest (IA mockée), Ruff, GitHub Actions |
| **Conteneurisation** | Docker Compose (base), un Dockerfile multi-étapes par service |
| **Hébergement** | Vercel (frontend), Render (API), Neon (PostgreSQL), service IA sur le PC de l'équipe via ngrok |

## 📁 Structure du dépôt

```text
.
├── .github/workflows/ci.yml     # Intégration continue
├── backend/                     # API REST FastAPI
│   ├── app/                     # core/, db/, models/, schemas/, services/, api/v1/endpoints/, main.py
│   ├── migrations/              # Migrations Alembic (schéma de la base)
│   ├── scripts/                 # create_admin.py
│   ├── seed/                    # seed.sql : données de test
│   ├── tests/                   # Tests pytest (service IA simulé)
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── requirements.txt         # Dépendances de l'API
│   └── requirements-dev.txt     # + tests, couverture et linter
├── ai-service/                  # Service IA (RAG) : extraction, retrieval, LLM, PoC
│   ├── app/                     # Pipeline d'analyse
│   ├── scripts/                 # Ingestion du Code du travail, évaluation, benchmark
│   ├── eval/                    # Jeu de clauses annotées
│   ├── tests/                   # Tests pytest (recherche et LLM simulés)
│   ├── Dockerfile
│   ├── poc_inference.py         # Démo de la séance 3
│   └── requirements.txt
├── frontend/                    # Next.js + Tailwind
│   ├── src/
│   ├── Dockerfile
│   └── package.json
├── database/
│   └── init.sql                 # Active les extensions pgvector et pgcrypto (Docker)
├── data/
│   ├── contrats/                # Modèles de CDI / CDD (PDF) pour les tests
│   └── corpus/                  # Code du travail et fiches pratiques (.parquet)
├── docs/                        # Cadrage, architecture, guide du backend, benchmark IA, schéma OpenAPI
├── docker-compose.yml           # Développement : PostgreSQL + Adminer
├── docker-compose.prod.yml      # Toute l'application en conteneurs
├── ruff.toml                    # Règles du linter
├── .env.example                 # Gabarit des variables d'environnement
└── README.md
```

## 🧰 Prérequis d'installation

| Outil | Version | Vérification |
|---|---|---|
| **Docker** (Desktop, ou Engine avec WSL2 / Linux) | récente, avec Compose v2 | `docker --version` · `docker compose version` |
| **Python** | 3.12 | `python --version` · `pip --version` |
| **Node.js** | 20.9 ou plus | `node -v` · `npm -v` |
| **Git** | récente | `git --version` |
| **Ollama** | récente | `ollama --version` : exécute le LLM en local, nécessaire pour les analyses |

## 🔧 Mode d'emploi

Toutes les commandes se lancent depuis la racine du dépôt, sauf mention contraire.

### 1. Première installation

```powershell
cp .env.example .env
```

Ouvrir `.env` et remplacer `POSTGRES_PASSWORD` par un mot de passe de son choix. Le fichier `.env` n'est jamais commité.

> Si PostgreSQL est déjà installé sur la machine, le port 5432 est pris : mettre `POSTGRES_PORT=5433` dans `.env`.

### 2. Lancer et arrêter les conteneurs

Docker Desktop doit être démarré.

| Action | Commande |
|---|---|
| Démarrer (PostgreSQL + Adminer) | `docker compose up -d` |
| Vérifier l'état (attendu : `healthy`) | `docker compose ps` |
| Voir les logs de la base | `docker compose logs -f database` |
| Arrêter, en gardant les données | `docker compose down` |
| Arrêter et **effacer la base** | `docker compose down -v` |

Le mot de passe est fixé au premier démarrage de la base. Si on le change dans `.env` ensuite, il faut faire `docker compose down -v` puis `docker compose up -d`.

### 3. Créer les tables (migrations Alembic)

À faire une seule fois, après avoir démarré les conteneurs.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
```

Les fois suivantes, il suffit d'activer le venv (`.venv\Scripts\activate`) avant les commandes `alembic`. Toutes se lancent depuis `backend/`.

| Action | Commande |
|---|---|
| Créer / mettre à jour les tables | `alembic upgrade head` |
| Voir la version appliquée | `alembic current` |
| Supprimer toutes les tables | `alembic downgrade base` |
| Générer une migration après modification des modèles (`app/models/`) | `alembic revision --autogenerate -m "description"` |
| Vérifier que les modèles et la base correspondent | `alembic check` |

Ne jamais modifier une migration déjà poussée sur `develop` : créer une nouvelle migration.

### 4. Charger les données de test (seed)

Après `alembic upgrade head`, depuis la racine du dépôt :

```powershell
Get-Content backend/seed/seed.sql | docker exec -i federateur_postgres psql -U postgres -d federateur_db
```

Il crée 4 utilisateurs (2 clients, 1 juriste validé, 1 juriste en attente), 4 articles, 2 contrats, 2 analyses, 3 clauses et 4 citations. Mot de passe de tous les comptes de test : `Password123!`. Le script peut être relancé sans créer de doublons.

Pour repartir de zéro : `alembic downgrade base`, puis `alembic upgrade head`, puis relancer le seed et le chargement du Code du travail (§6, étape 5).

### 5. Accéder à la base

**Adminer (navigateur)** : ouvrir `http://localhost:8080` et remplir :

| Champ | Valeur |
|---|---|
| System | PostgreSQL |
| Server | `database` |
| Username | `postgres` (valeur de `POSTGRES_USER`) |
| Password | valeur de `POSTGRES_PASSWORD` dans `.env` |
| Database | `federateur_db` |

**Terminal (psql dans le conteneur)** :

```powershell
docker exec -it federateur_postgres psql -U postgres -d federateur_db
```

Commandes utiles dans psql : `\dt` (tables), `\d users` (structure d'une table), `\dx` (extensions : `vector` doit apparaître), `\q` (quitter).

**DBeaver ou autre client depuis le PC** : hôte `localhost`, port `5432` (ou `5433` si changé dans `.env`), base `federateur_db`, utilisateur `postgres`, mot de passe du `.env`.

### 6. Lancer l'API et le service IA

Le fichier `.env` doit contenir un vrai `SECRET_KEY` et un vrai `AI_SERVICE_TOKEN` (l'API refuse de démarrer avec
les valeurs d'exemple). Pour en générer un :

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Installer le service IA (une seule fois)**, avec Python 3.12, [Ollama](https://ollama.com/download) installé et
lancé, et le seed du §4 déjà chargé.

1. Télécharger le modèle indiqué par `LLM_MODEL_NAME` dans `.env` :

```powershell
ollama pull llama3.1:8b
```

2. Dans un nouveau terminal, créer le venv du service IA :

```powershell
cd ai-service
python -m venv .venv
.venv\Scripts\activate
```

3. Installer PyTorch **avant** le reste. Avec un GPU NVIDIA (CUDA 12.4) :

```powershell
pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
```

Sans GPU (plus lent) :

```powershell
pip install torch==2.6.0
```

4. Installer les autres dépendances :

```powershell
pip install -r requirements.txt
```

5. Charger le Code du travail dans la base (le modèle d'embeddings BGE-M3 est téléchargé au premier lancement) :

```powershell
python -m scripts.ingest_corpus
```

Sans cette étape, la base ne contient que les 4 articles de test et les verdicts ne sont pas exploitables.

**Lancer les deux services**

Service IA (terminal 1, depuis `ai-service/`, venv activé, avec Ollama lancé ; démarrage 15 s à 1 min) :

```powershell
uvicorn app.main:app --port 8001
```

API (terminal 2, depuis `backend/`, venv activé) :

```powershell
uvicorn app.main:app --reload --port 8000
```

Swagger : `http://localhost:8000/docs`. Bouton **Authorize** : l'e-mail dans `username` (comptes du seed :
mot de passe `Password123!`).

Créer un administrateur (depuis `backend/`, mot de passe demandé de façon masquée) :

```powershell
python -m scripts.create_admin --email admin@ilegale.fr --name "Admin I-Légale"
```

### 7. Lancer le frontend

Terminal 3, depuis `frontend/` (Node.js 20.9 ou plus ; la première fois : `npm install` puis
`Copy-Item .env.local.example .env.local`) :

```powershell
npm run dev
```

Ouvrir `http://localhost:3000` (toujours `localhost`, pas `127.0.0.1`).

**Ordre de démarrage complet** : Docker Desktop et Ollama → `docker compose up -d` → service IA (port 8001) →
backend (port 8000) → frontend (port 3000).

### 8. Démonstration (4 minutes)

1. **Interface** : accueil sur http://localhost:3000, puis connexion.
2. **Échantillon réel** : sur `/analyse`, « Remplir avec un exemple » (ou coller un extrait d'un contrat de `data/`),
   puis « Lancer l'analyse ».
3. **Asynchrone** : bouton désactivé, étapes et chronomètre, puis apparition du rapport (badge de fiabilité, latence).
4. **DevTools (F12 → Network, filtre Fetch/XHR)** : `POST analyze` → **201 Created**. Puis coller « trop court » et
   lancer : **422**, message sous le champ. Arrêter le backend et relancer : bannière « Serveur injoignable ».

### En cas de problème

| Symptôme | Cause probable et solution |
|---|---|
| `failed to connect to the docker API` | Docker Desktop n'est pas démarré. |
| `database "federateur_db" does not exist` ou mauvais mot de passe en lançant Alembic | Un PostgreSQL local occupe le port 5432. Mettre `POSTGRES_PORT=5433` dans `.env`, puis `docker compose up -d`. |
| Authentification refusée alors que le mot de passe du `.env` est bon | Le mot de passe a été changé après le premier démarrage : `docker compose down -v` puis `docker compose up -d`. |
| L'API refuse de démarrer : `SECRET_KEY` ou `AI_SERVICE_TOKEN` | Valeurs d'exemple encore présentes dans `.env` : les générer (voir §6). |
| `POST /analyze` renvoie 503 | Le service IA n'est pas lancé (port 8001) ou Ollama est arrêté. |
| `alembic` : commande introuvable | Le venv n'est pas activé : `.venv\Scripts\activate` dans `backend/`. |
| `ruff` ou `pytest` : commande introuvable | Installer les outils dans le venv : `pip install -r requirements-dev.txt` dans `backend/`. |
| Les tests échouent tous avec `OperationalError` | Le conteneur PostgreSQL est arrêté : `docker compose up -d`. |

## 🔌 Backend

API principale : comptes et authentification, contrats, analyses IA, collaboration client ↔ juriste, administration. L'analyse elle-même est déléguée au service IA, appelé en HTTP. Guide détaillé, route par route : [`docs/backend.md`](docs/backend.md).

### Arborescence du backend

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
│   │   └── …                    # user, lawyer, audit, text_extraction
│   └── api/
│       ├── deps.py              # utilisateur courant, contrôle des rôles, pagination
│       └── v1/
│           ├── router.py        # assemble les routes sous /api/v1
│           └── endpoints/       # auth, users, contracts, analyses, lawyers, admin, health
├── migrations/                  # Alembic (0001 schéma, 0002 index plein texte, 0003 auth/rôles/partage/audit, 0004 fichiers en base)
├── scripts/create_admin.py      # seul moyen de créer un administrateur
├── seed/seed.sql                # données de test
├── tests/                       # pytest : base de test dédiée, service IA simulé
├── alembic.ini
├── Dockerfile
├── requirements.txt
└── requirements-dev.txt
```

Règle des couches : **routes** (HTTP, DTOs, codes de statut) → **services** (règles métier) → **modèles** (ORM).

### Rôles et droits

| Rôle | Comment l'obtenir | Ce qu'il peut faire |
|---|---|---|
| `client` | Inscription libre | Déposer et analyser ses contrats, voir l'annuaire, partager une analyse avec un juriste |
| `juriste` | Inscription, puis **validation par un admin** | Analyses en mode « pro » ; lire et annoter les analyses partagées avec lui ; apparaître dans l'annuaire |
| `admin` | Script `create_admin` uniquement | Gérer les comptes, valider les juristes, statistiques, journal d'audit. Ne lit pas le contenu des contrats |

Un utilisateur n'accède qu'à ses propres contrats et analyses. Une ressource d'un autre utilisateur renvoie
**404** (et non 403), pour ne pas révéler son existence.

### Analyse : synchrone ou en tâche de fond

`POST /api/v1/analyze` avec `contract_id`, ou avec `title` + `text` :

- `synchronous: false` (défaut) : **202 Accepted** immédiatement, l'analyse tourne en tâche de fond ; suivre
  `GET /api/v1/analyses/{id}` (en-tête `Location`) jusqu'à `success` ou `failed`. Un contrat complet prend ~1 min.
- `synchronous: true` : **201 Created** avec le résultat complet ; réservé aux textes de moins de 4 000 caractères.

Le mode d'analyse découle du rôle : `client` pour un client, `pro` pour un juriste.

### Sécurité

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

### Codes HTTP

`200` lecture · `201` création · `202` analyse lancée · `204` suppression · `401` non authentifié ·
`403` rôle insuffisant · `404` introuvable · `409` conflit (doublon, partage existant) · `413` fichier trop gros ·
`422` données invalides · `429` trop de tentatives · `503` service IA indisponible · `504` service IA trop lent.

## 🧠 Service IA

Analyse un contrat clause par clause à partir du Code du travail. Appelé uniquement par le backend (port 8001), jamais par le frontend. Sans lui, toute l'API fonctionne sauf `POST /analyze` (réponse 503, ou analyse en échec en tâche de fond).

| Fichier | Rôle |
|---|---|
| `app/extract.py` | Texte d'un PDF, DOCX ou texte collé (`InvalidInputError` si vide ou illisible) |
| `app/segment.py` | Découpage du contrat en clauses (`Article N : ...`) |
| `app/embeddings.py` | Modèle BGE-M3 (vecteurs de 1024 dimensions) |
| `app/retrieval.py` | Recherche des articles les plus proches dans pgvector |
| `app/llm.py` | Appel d'Ollama, sortie JSON contrainte |
| `app/schemas.py` | Schémas Pydantic de la sortie |
| `app/service.py` | Classe `AIService` : charge les modèles une fois, analyse un contrat à la fois |
| `app/main.py` | API interne (`POST /api/v1/analyze`, `GET /health`), protégée par un jeton partagé |
| `app/pipeline.py` | Enchaînement complet et vérification des citations |
| `scripts/ingest_corpus.py` | Chargement du Code du travail dans `legal_articles` (une fois) |
| `app/report.py` | Rapport Markdown de chaque analyse (dans `reports/`) |
| `scripts/evaluate.py` | Évaluation sur le jeu annoté `eval/clauses_annotees.json` (verdicts, hit@k, citations, latence) |
| `poc_inference.py` | Démo de la séance 3 |

## 💻 Frontend

Interface web : accueil, connexion et inscription, console d'analyse, historique, rapport détaillé, annuaire et espace juriste, administration. Elle ne parle qu'au backend.

### Commandes du frontend

À lancer depuis `frontend/`.

| Commande | Effet |
|---|---|
| `npm run dev` | Serveur de développement (port 3000, rechargement automatique) |
| `npm run build` | Build de production (vérifie aussi les types) |
| `npm run start` | Sert le build de production |
| `npm run typecheck` | Vérification TypeScript seule |

> Utiliser **`localhost`** partout (et non `127.0.0.1`) : le cookie de session est `SameSite=Strict`, il n'est
> envoyé que si le frontend et l'API sont sur le même site.

### Arborescence du frontend

```text
frontend/
├── src/
│   ├── app/                         # une page = un dossier (App Router)
│   │   ├── layout.tsx               # polices, barre de navigation, pied de page, session
│   │   ├── page.tsx                 # accueil
│   │   ├── connexion/  inscription/ # authentification
│   │   ├── analyse/                 # console d'analyse (page principale)
│   │   ├── historique/              # liste filtrable des analyses
│   │   ├── analyses/[id]/           # rapport détaillé, partage, annotations
│   │   ├── juristes/                # annuaire (clients)
│   │   ├── espace-juriste/          # analyses partagées, profil (juristes)
│   │   ├── admin/                   # statistiques, juristes, utilisateurs, audit
│   │   └── compte/                  # profil, mot de passe, suppression du compte
│   ├── api/                         # SEULE couche qui appelle le réseau
│   │   ├── client.ts                # fetch, URL de l'API, token, erreurs, délais
│   │   ├── types.ts                 # types alignés sur les DTOs du backend
│   │   └── auth.ts analyses.ts lawyers.ts admin.ts
│   ├── context/AuthContext.tsx      # session de l'utilisateur
│   ├── components/
│   │   ├── analysis/                # InputForm, AnalysisProgress, ResultCard, ClauseCard, ClauseList
│   │   ├── layout/                  # Navbar, Footer, PageHeader, RequireAuth
│   │   ├── auth/AuthShell.tsx
│   │   └── ui/                      # Button, Field, Alert, Badges, Spinner, Misc (Card, Tabs, Pagination…)
│   └── lib/                         # libellés français, formatage des dates et latences
├── public/images/                   # photos de l'accueil (voir plus bas)
└── .env.local.example
```

Règle : **les composants n'appellent jamais `fetch`** et ne contiennent aucune URL. Tout passe par `src/api/`.

### La console d'analyse (`/analyse`)

- **Saisie** : texte collé, ou fichier PDF / DOCX glissé-déposé (10 Mo max, vérifié avant l'envoi). Un bouton remplit
  un exemple de clause.
- **4 états explicites** (`idle`, `loading`, `success`, `error`) dans `app/analyse/page.tsx`.
- **Texte court (≤ 4 000 caractères)** : `POST /api/v1/analyze` en mode synchrone → **201 Created** et résultat immédiat.
- **Contrat complet ou fichier** : dépôt (`POST /contracts`), puis analyse en tâche de fond (**202**), suivie par
  `GET /analyses/{id}` toutes les 3 s jusqu'au résultat.
- **Pendant le chargement** : bouton désactivé (pas de double envoi), étapes animées, chronomètre, squelette du rapport.
- **Résultat** (`ResultCard`) : risque global, nombre de clauses par verdict, **indice de confiance coloré**, latence,
  modèle et version du prompt. Puis une carte par clause : verdict, règle citée mot pour mot, valeur de la clause,
  comparaison, correction suggérée, articles cités (extrait au clic). Filtre par verdict.
- **Erreurs** : 422 affichée sous le champ concerné (messages traduits) ; bannière rouge si l'API est injoignable ou
  trop lente ; message de l'IA si l'analyse échoue.

#### L'indice de confiance

La consigne demande un badge vert (≥ 85 %), orange (60–84 %) ou rouge (< 60 %). Le modèle ne fournit pas de probabilité
fiable : le badge affiche donc la **« Fiabilité des sources »**, c'est-à-dire la part des clauses dont le verdict s'appuie
sur au moins un article vérifié du Code du travail (`source_backed_rate`, calculé par le backend). Le libellé et
l'infobulle le disent explicitement.

### Session et sécurité

- Le **token d'accès** (15 min) est gardé **en mémoire** uniquement, jamais dans `localStorage`.
- Le **refresh token** est dans un **cookie httpOnly** posé par le backend (illisible par le JavaScript, donc à l'abri
  d'une injection de script). Au chargement de la page et sur un 401, le client le réutilise une fois.
- `RequireAuth` redirige vers la connexion et masque les pages d'un autre rôle ; le vrai contrôle d'accès reste fait
  par l'API.
- La redirection après connexion (`?next=`) n'accepte que des chemins internes.
- En-têtes de sécurité dans `next.config.ts` (`X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy`).

### Photos

L'accueil et les bandeaux utilisent trois photos de `public/images/` (licence Unsplash : usage gratuit). Sans elles,
un fond sombre les remplace.

| Fichier | Où | Taille |
|---|---|---|
| `hero-lawyer.jpg` | Fond de l'accueil (photo placée dans la moitié droite, fondu vers la gauche) | 2000 px, ~40 Ko |
| `hero-office.jpg` | Bandeaux des pages intérieures, écrans de connexion | 2000 px, ~200 Ko |
| `meeting.jpg` | Petite vignette de l'accueil | 900 px, ~55 Ko |

Pour changer une photo : garder le même nom de fichier, et la réduire avant de l'ajouter (les originaux de 5 000 px
pèsent plusieurs Mo). Par exemple avec `sharp`, déjà installé avec Next.js :

```powershell
node -e "require('sharp')('ma-photo.jpg').resize({width: 2000}).jpeg({quality: 80, mozjpeg: true}).toFile('public/images/hero-lawyer.jpg')"
```

## 🧪 Tests et CI/CD

| Suite | Contenu | Commande |
|---|---|---|
| **Backend** (`backend/tests/`) | 68 tests, ~95 % de couverture : toutes les routes, droits, validation, pannes de l'IA | `python -m pytest -v` |
| **Service IA** (`ai-service/tests/`) | 21 tests : découpage en clauses, garde-fous anti-hallucination, API interne | `python -m pytest -v` |
| **Linter** (`ruff.toml`) | Style PEP 8, imports, pièges fréquents, sécurité, sur tout le Python du dépôt | `ruff check .` |

### Lancer les contrôles en local

Le conteneur PostgreSQL doit tourner. Une base `federateur_test` est créée et migrée automatiquement ; la base de
développement n'est jamais touchée. Depuis `backend/`, venv activé :

```powershell
pip install -r requirements-dev.txt
```

```powershell
python -m pytest -v --cov=app --cov-report=term-missing
```

Depuis la racine :

```powershell
ruff check .
```

Pour le service IA, depuis `ai-service/`, avec son venv activé (la première fois : `pip install pytest pytest-cov`) :

```powershell
python -m pytest -v
```

### Comment l'IA est simulée

Aucun test n'appelle un vrai modèle : pas de GPU, pas d'Ollama, pas de réseau, et un résultat toujours identique.

- **Backend** : la fixture `fake_ai` (`tests/conftest.py`) remplace `ai_client.analyze` par une réponse fixe, validée par le
  même schéma Pydantic que la vraie. `fake_ai.error` simule une panne ou un délai dépassé. `test_mock_ai_service` prouve
  qu'aucune requête ne part. Le vrai client HTTP est testé à part (`test_ai_client.py`), en simulant seulement le réseau.
- **Service IA** : la fixture `fake_models` remplace la recherche d'articles et le LLM. Le découpage, les garde-fous et la
  déduction du verdict sont, eux, le vrai code.

Ces tests vérifient le **code**, pas la justesse des verdicts : celle-ci est mesurée par `scripts/evaluate.py`
([benchmark](docs/ai_benchmark.md)).

### Les tests de l'audit (séance 6)

Dans `backend/tests/test_api.py` :

| Test | Ce qu'il vérifie |
|---|---|
| `test_health_check` | `GET /health` répond 200 et `"status": "healthy"` |
| `test_analyze_nominal` | `POST /api/v1/analyze` répond **201** avec un résultat complet |
| `test_analyze_validation_error` | Texte trop court ou champ manquant : **422**, sans appeler l'IA |
| `test_mock_ai_service` | Le mock intercepte l'appel, le résultat est déterministe |
| `test_dto_constraints` | Le DTO Pydantic refuse les valeurs hors limites |
| `test_every_private_route_requires_a_token` | Toute route privée répond 401 sans jeton, y compris une future route oubliée |

### Pipeline GitHub Actions

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) se lance à chaque push et Pull Request vers `main` ou `develop` :

```mermaid
flowchart LR
    P["Push / PR"] --> L["Linter<br/>ruff check"]
    P --> B["Tests backend<br/>PostgreSQL + pytest<br/>couverture ≥ 70 %"]
    P --> S["Tests service IA<br/>modèles simulés"]
    P --> F["Frontend<br/>types + build"]
    L --> OK["CI réussie<br/>merge autorisé"]
    B --> OK
    S --> OK
    F --> OK
```

Les contrôles tournent en parallèle. Le pipeline n'utilise **aucun secret** : les tests tirent les leurs au hasard.

**Protection de branche** (à régler une fois, par le propriétaire du dépôt, après une première exécution du pipeline) :
*Settings → Rules → Rulesets → New branch ruleset*, cible `main` (et `develop`), cocher *Require a pull request before merging*
et *Require status checks to pass* avec le contrôle **CI réussie**.

## 🐳 Images Docker

Un Dockerfile multi-étapes par service, exécuté par un utilisateur non-root, avec sonde de santé. Depuis la racine :

```powershell
docker build -t ilegale-backend ./backend
```

```powershell
docker build -t ilegale-frontend ./frontend
```

```powershell
docker build -t ilegale-ai ./ai-service
```

Ces images sont construites automatiquement par la commande ci-dessous.

- **Frontend** : il relaie `/api` vers le backend, dont l'adresse est figée au moment du build (`--build-arg BACKEND_URL=...`).
- **Backend** : applique les migrations de la base à chaque démarrage.
- **Service IA** : image volumineuse (PyTorch, version CPU). Ollama n'est pas inclus : il tourne sur la machine, avec son GPU.

### Toute l'application en une commande

Prérequis : un `.env` complet (Mode d'emploi, §1 et §6), et Ollama lancé avec son modèle.

```powershell
docker compose -f docker-compose.prod.yml up --build -d
```

Ouvrir `http://localhost:3000`, seul port exposé (arrêter `npm run dev` avant : il utilise le même). Au premier
démarrage, le service IA télécharge BGE-M3 (plus de 2 Go) : l'analyse répond 503 en attendant. Les données sont dans des
volumes séparés de la base de développement. Pour arrêter sans rien perdre :

```powershell
docker compose -f docker-compose.prod.yml down
```

**Charger le Code du travail, une seule fois.** Si la base de développement le contient déjà, le copier (quelques secondes) :

```powershell
docker exec federateur_postgres pg_dump -U postgres -d federateur_db -t legal_articles --data-only -f /tmp/corpus.sql
```

```powershell
docker cp federateur_postgres:/tmp/corpus.sql "$env:TEMP\corpus.sql"
```

```powershell
docker cp "$env:TEMP\corpus.sql" ilegale-prod-db-1:/tmp/corpus.sql
```

```powershell
docker exec ilegale-prod-db-1 psql -q -U postgres -d federateur_db -f /tmp/corpus.sql
```

Sinon, le calculer depuis `data/` (long sans GPU) : `docker compose -f docker-compose.prod.yml run --rm ingest`.

## 🌍 Déploiement en ligne

```mermaid
flowchart LR
    U["Navigateur"] -- HTTPS --> V["Vercel<br/>frontend"]
    V -- "relaie /api" --> R["Render<br/>backend"]
    R --> N[("Neon<br/>PostgreSQL 16 + pgvector")]
    R -- "HTTPS + jeton interne" --> T["Tunnel ngrok"]
    T --> P["PC de l'équipe<br/>service IA + Ollama (GPU)"]
```

Le navigateur n'appelle que l'adresse de Vercel : le cookie de session (`SameSite=Strict`) reste sur un seul site.
Les fichiers déposés sont stockés dans PostgreSQL, car le disque de Render est effacé à chaque redémarrage.
Aucun secret n'est dans le dépôt : ils sont saisis dans l'interface de Render.

### Réglages de Render (Web Service)

Branche `develop`, *Root Directory* `backend`, *Language* Docker, région Frankfurt, *Health Check Path* `/health`.

| Variable | Valeur |
|---|---|
| `POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Paramètres de connexion Neon (sans *connection pooling*) |
| `POSTGRES_PORT` | `5432` |
| `PGSSLMODE` | `require` : connexion chiffrée à la base |
| `SECRET_KEY` | Une valeur neuve, différente du `.env` local |
| `AI_SERVICE_TOKEN` | La même valeur que dans le `.env` du PC qui fait tourner l'IA |
| `AI_SERVICE_URL` | Adresse ngrok, `https://...`, sans `/` final |
| `ENVIRONMENT` | `production` : cookies sécurisés, Swagger désactivé |
| `FORWARDED_ALLOW_IPS` | `*` : adresse réelle du visiteur, pour la limitation des connexions |

### Réglages de Vercel

*Root Directory* `frontend`, branche de production `develop`, et une variable : `BACKEND_URL`, l'adresse du service Render
(`https://...onrender.com`). Elle est lue au moment du build : après une modification, redéployer.

### Démarrer l'IA sur le PC (avant chaque utilisation)

Ollama et la base de développement doivent tourner. Depuis `ai-service/`, venv activé :

```powershell
$env:ENVIRONMENT = "production"; uvicorn app.main:app --port 8001
```

Dans un second terminal, avec son domaine fixe ngrok :

```powershell
ngrok http --url=mon-domaine.ngrok-free.dev 8001
```

Si le PC ou le tunnel est arrêté, le site reste en ligne ; seule l'analyse répond « service indisponible ».

> **Limites connues.** L'offre gratuite de Render s'endort après 15 minutes sans visite et met environ une minute à se
> réveiller : ouvrir le site quelques minutes avant une démo. Ne pas charger le seed en ligne : le mot de passe de ses comptes
> est public. La limitation des connexions par adresse IP peut être contournée en appelant Render directement ; celle par
> compte reste active.

## 📊 Données et sources

- **Code du travail**, articles en vigueur uniquement : open data DILA / Légifrance.
- **Fiches pratiques** du ministère du Travail, pour les explications du mode client.
- **Contrats d'exemple** : modèles CDI et CDD officiels (ministère du Travail, Service-Public).
- **Jeu de test annoté** : 20 à 30 clauses conformes et non conformes, fabriquées par l'équipe.

> Les données issues de la DILA sont réutilisées sous Licence Ouverte v2.0. Source : DILA, Légifrance.

### Contrats d'exemple (`data/contrats/`)

| Fichier | Source | Remarque |
|---|---|---|
| `cdi_modele_code_travail_numerique.pdf` | Code du travail numérique (code.travail.gouv.fr), modèle de CDI, mis à jour le 17/11/2025 | Modèle officiel, texte extractible |
| `cdd_modele_officiel.pdf` | Code du travail numérique (code.travail.gouv.fr), modèle de CDD | Modèle officiel, même source que le CDI |
| `cdd_modele_legalplace.pdf` | Legalplace, modèle de CDD généraliste | Modèle privé, usage test uniquement ; vérifier les conditions avant de republier |
| `cdi_modele_legalplace.pdf` | Legalplace, modèle de CDI généraliste (13 articles, dont non-concurrence et confidentialité) | Modèle privé, usage test uniquement ; vérifier les conditions avant de republier |

### Corpus (`data/corpus/`)

| Fichier | Contenu | Source |
|---|---|---|
| `code_travail.parquet` | Code du travail : 9 774 lignes (articles), version du 2025-01-09. Colonnes utiles : `num` (ex. `L1221-19`), `texte`, `etat`, `dateFin`, `fullSectionsTitre` | Hugging Face `louisbrulenaudet/code-travail`, fichier `data/train-00000-of-00001.parquet` (Apache-2.0) |
| `fiches_travail_emploi.parquet` | Fiches pratiques du ministère du Travail : 5 708 morceaux de texte issus de 260 fiches, avec embeddings BGE-M3 (1024 dimensions) déjà calculés | data.gouv.fr, « Fiches pratiques Travail Emploi vectorisées » (Licence Ouverte 2.0) |

## 🔀 Workflow Git

- **`main`** : branche de production, protégée. Aucun push direct.
- **`develop`** : branche d'intégration.
- **`feature/...`** : une branche par fonctionnalité, fusionnée dans `develop` via une **Pull Request** relue par un autre membre de l'équipe.
- **Commits** : convention *Conventional Commits*.

```text
feat(auth): add JWT login endpoint
fix(db): correct foreign key cascade
docs(readme): add docker setup guide
```

- **Secrets** : aucun mot de passe, token ni clé d'API dans Git. Tout passe par un fichier `.env` ignoré par Git, avec un gabarit `.env.example` versionné.

## 📅 Feuille de route

- [x] **S1 : Idéation et cadrage** : fiche de cadrage, backlog MoSCoW
- [x] **S2 : Architecture et données** : schéma de la base (ERD), Docker Compose avec PostgreSQL + pgvector, migrations Alembic, données de test
- [x] **S3 : Brique IA** : prototype du pipeline RAG et mesure de sa qualité sur le jeu de test
- [x] **S4 : Backend** : API REST FastAPI, ORM, endpoint d'analyse
- [x] **S5 : Frontend** : interface React et câblage de bout en bout
- [x] **S6 : Qualité** : tests, intégration continue
- [ ] **S7 : Production** : conteneurisation, déploiement, soutenance

## 👥 Équipe

| Membre | Rôle |
|---|---|
| **Mohammed Aymen Zouaoui** | Lead IA & Data : corpus, embeddings, pipeline RAG, jeu d'évaluation |
| **Mohamed Aziz Hameza** | Lead Backend & CI/CD : API FastAPI, base de données, Docker, GitHub Actions |
| **Wajdi Hachana** | Lead Frontend & UX/UI : React, parcours utilisateur, tableau de bord |

Les Pull Requests sont relues en croisé : chaque lead relit le code d'un autre.

## 📚 Documentation

- [Fiche de cadrage](docs/fiche_cadrage.md) : problème, IA, architecture, périmètre, risques
- [Architecture et modèle de données](docs/architecture.md) : ERD, dictionnaire des données, choix de conception
- [Guide du backend](docs/backend.md) : ce qui a été construit, comment lancer, tester et voir les données
- [Schéma OpenAPI](docs/openapi.json) : contrat d'interface de l'API
- [Benchmark de la brique IA](docs/ai_benchmark.md) : latence, validation Pydantic, cas limites, qualité des verdicts
- Backlog : tableau Kanban dans l'onglet **Projects** du dépôt

## ❗ Avertissement

I-Légale fournit une information juridique non contractuelle. Elle ne remplace pas l'avis d'un professionnel du droit.
