<div align="center">

# ⚖️ I-Légale

**Vérifiez la conformité d'un contrat de travail au droit français, clause par clause, avec les articles du Code du travail à l'appui.**

![Statut](https://img.shields.io/badge/statut-en%20d%C3%A9veloppement-orange)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

</div>

> I-Légale est une application web qui analyse un contrat de travail clause par clause et indique si chacune est **conforme**, **non conforme** ou **à vérifier**.
> Un **RAG** construit sur le Code du travail cite à chaque fois les articles applicables, sans jamais inventer de source.
> Elle s'adresse aux salariés, aux petits employeurs et aux juristes.

*Projet Fédérateur — Classe ISIL 3-1 · Module Développement Fullstack & Intégration IA*

---

## Sommaire

- [Problème et utilisateurs](#-problème-et-utilisateurs)
- [Comment fonctionne l'IA](#-comment-fonctionne-lia)
- [Fonctionnalités](#-fonctionnalités)
- [Architecture et stack](#-architecture-et-stack)
- [Données et sources](#-données-et-sources)
- [Prérequis d'installation](#-prérequis-dinstallation)
- [Démarrage](#-démarrage)
- [Structure du dépôt](#-structure-du-dépôt)
- [Workflow Git](#-workflow-git)
- [Feuille de route](#-feuille-de-route)
- [Équipe](#-équipe)
- [Documentation](#-documentation)
- [Avertissement](#-avertissement)
- [Mode d'emploi](#-mode-demploi)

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

## 🏗️ Architecture et stack

```mermaid
flowchart LR
    U["Utilisateur (client ou juriste)"] --> F["Frontend<br/>Next.js + Tailwind"]
    F -- "HTTPS / JSON" --> B["API FastAPI<br/>auth JWT, routes, validation"]
    B --> S["Moteur IA<br/>LangChain, RAG"]
    B -- "SQLAlchemy" --> D[("PostgreSQL 16<br/>+ pgvector")]
    S -- "recherche vectorielle" --> D
    S --> L["LLM<br/>Ollama ou API"]
```

| Couche | Technologies |
|---|---|
| **Frontend** | Next.js (React, TypeScript) + Tailwind CSS |
| **Backend** | FastAPI, Pydantic, SQLAlchemy + Alembic, authentification JWT |
| **Base de données** | PostgreSQL 16 + extension pgvector |
| **IA / Moteur** | LangChain · embeddings multilingues `sentence-transformers` (Hugging Face) · LLM (Ollama en local ou API) · `pypdf` et `python-docx` pour l'extraction |
| **Qualité / CI** | Pytest (IA mockée), Ruff, GitHub Actions |
| **Conteneurisation** | Docker Compose |
| **Hébergement cible** | Render ou Railway pour l'API et la base, Vercel pour le frontend |

## 🗂️ Données et sources

- **Code du travail**, articles en vigueur uniquement : open data DILA / Légifrance.
- **Fiches pratiques** du ministère du Travail, pour les explications du mode client.
- **Contrats d'exemple** : modèles CDI et CDD officiels (ministère du Travail, Service-Public).
- **Jeu de test annoté** : 20 à 30 clauses conformes et non conformes, fabriquées par l'équipe.

> Les données issues de la DILA sont réutilisées sous Licence Ouverte v2.0. Source : DILA, Légifrance.

## 🧰 Prérequis d'installation

| Outil | Version | Vérification |
|---|---|---|
| **Docker** (Desktop, ou Engine avec WSL2 / Linux) | récente, avec Compose v2 | `docker --version` · `docker compose version` |
| **Python** | 3.11 ou plus | `python --version` · `pip --version` |
| **Node.js** | 18 ou plus (20 LTS conseillé) | `node -v` · `npm -v` |
| **Git** | récente | `git --version` |
| **Ollama** *(optionnel)* | récente | `ollama --version` : pour exécuter un LLM en local |

## 🚀 Démarrage

> Le projet se construit séance après séance. Aujourd'hui, la base de données (PostgreSQL + pgvector), son schéma Alembic et des données de test sont disponibles. L'objectif final est de lancer toute l'application avec `docker compose up --build` (Séance 7).

```bash
git clone <url-du-dépôt>
cd <nom-du-dépôt>

cp .env.example .env     # puis adapter les valeurs (ne jamais commiter .env)
docker compose up -d     # démarre PostgreSQL 16 + pgvector (et Adminer)
docker compose ps        # le statut « healthy » est attendu
```

Adminer (administration de la base) est accessible sur `http://localhost:8080`. La création des tables, le chargement des données de test et l'accès à la base sont détaillés dans le [Mode d'emploi](#-mode-demploi) en bas de ce fichier.

## 📁 Structure du dépôt

Structure cible, complétée au fil des séances :

```text
.
├── .github/workflows/ci.yml     # Intégration continue
├── backend/                     # API REST FastAPI (détail : backend/README.md)
│   ├── app/                     # core/, db/, models/, schemas/, services/, api/v1/endpoints/, main.py
│   ├── migrations/              # Migrations Alembic (schéma de la base)
│   ├── scripts/                 # create_admin.py
│   ├── seed/                    # seed.sql : données de test
│   ├── tests/                   # Tests pytest (service IA simulé)
│   ├── alembic.ini
│   └── requirements.txt
├── ai-service/                  # Service IA (RAG) : extraction, retrieval, LLM, PoC
│   ├── app/                     # Pipeline d'analyse (voir ai-service/README.md)
│   ├── scripts/                 # Ingestion du Code du travail dans pgvector
│   ├── poc_inference.py         # Démo de la séance 3
│   └── requirements.txt
├── frontend/                    # Next.js + Tailwind (détail : frontend/README.md)
│   ├── src/
│   ├── Dockerfile
│   └── package.json
├── database/
│   └── init.sql                 # Active les extensions pgvector et pgcrypto (Docker)
├── data/
│   ├── contrats/                # Modèles de CDI / CDD (PDF) pour les tests
│   └── corpus/                  # Code du travail et fiches pratiques (.parquet)
├── docs/                        # fiche_cadrage.md, backlog_moscow.md, architecture.md
├── docker-compose.yml           # Développement
├── docker-compose.prod.yml      # Production
├── .env.example                 # Gabarit des variables d'environnement
└── README.md
```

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

## 🗓️ Feuille de route

- [x] **S1 : Idéation et cadrage** : fiche de cadrage, backlog MoSCoW
- [x] **S2 : Architecture et données** : schéma de la base (ERD), Docker Compose avec PostgreSQL + pgvector, migrations Alembic, données de test
- [ ] **S3 : Brique IA** : prototype du pipeline RAG et mesure de sa qualité sur le jeu de test
- [ ] **S4 : Backend** : API REST FastAPI, ORM, endpoint d'analyse
- [ ] **S5 : Frontend** : interface React et câblage de bout en bout
- [ ] **S6 : Qualité** : tests, intégration continue
- [ ] **S7 : Production** : conteneurisation, déploiement, soutenance

## 👨‍💻 Équipe

| Membre | Rôle |
|---|---|
| **Mohammed Aymen Zouaoui** | Lead IA & Data : corpus, embeddings, pipeline RAG, jeu d'évaluation |
| **Mohamed Aziz Hameza** | Lead Backend & CI/CD : API FastAPI, base de données, Docker, GitHub Actions |
| **Wajdi Hachana** | Lead Frontend & UX/UI : React, parcours utilisateur, tableau de bord |

Les Pull Requests sont relues en croisé : chaque lead relit le code d'un autre.

## 📚 Documentation

- [Fiche de cadrage](docs/fiche_cadrage.md) : problème, IA, architecture, périmètre, risques
- [Architecture et modèle de données](docs/architecture.md) : ERD, dictionnaire des données, choix de conception
- [Données d'exemple](data/README.md) : contrats de test, corpus, sources et licences
- [Frontend](frontend/README.md) : pages, console d'analyse, session, démo de la séance 5
- [Guide du backend](docs/backend.md) : ce qui a été construit, comment lancer, tester et voir les données
- [API backend](backend/README.md) : arborescence, rôles, sécurité, codes HTTP ; schéma OpenAPI : [docs/openapi.json](docs/openapi.json)
- [Benchmark de la brique IA](docs/ai_benchmark.md) : latence, validation Pydantic, cas limites, qualité des verdicts
- Backlog : tableau Kanban dans l'onglet **Projects** du dépôt

## ⚠️ Avertissement

I-Légale fournit une information juridique non contractuelle. Elle ne remplace pas l'avis d'un professionnel du droit.

---

## 🛠️ Mode d'emploi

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
| Générer une migration après modification de `app/models.py` | `alembic revision --autogenerate -m "description"` |
| Vérifier que les modèles et la base correspondent | `alembic check` |

Ne jamais modifier une migration déjà poussée sur `develop` : créer une nouvelle migration.

### 4. Charger les données de test (seed)

Après `alembic upgrade head`, depuis la racine du dépôt :

```powershell
Get-Content backend/seed/seed.sql | docker exec -i federateur_postgres psql -U postgres -d federateur_db
```

Il crée 3 utilisateurs, 4 articles, 2 contrats, 2 analyses, 3 clauses et 4 citations. Mot de passe de tous les comptes de test : `Password123!`. Le script peut être relancé sans créer de doublons.

Pour repartir de zéro : `alembic downgrade base`, puis `alembic upgrade head`, puis relancer le seed.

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

Service IA (terminal 1, depuis `ai-service/`, avec Ollama lancé ; démarrage 15 s à 1 min) :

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

Lancer les tests du backend (depuis `backend/`, le conteneur PostgreSQL doit tourner) :

```powershell
python -m pytest
```

### 7. Lancer le frontend

Terminal 3, depuis `frontend/` (Node.js 20.9 ou plus ; la première fois : `npm install` puis
`Copy-Item .env.local.example .env.local`) :

```powershell
npm run dev
```

Ouvrir `http://localhost:3000` (toujours `localhost`, pas `127.0.0.1`). Détails, pages et démo : [`frontend/README.md`](frontend/README.md).

**Ordre de démarrage complet** : Docker Desktop et Ollama → `docker compose up -d` → service IA (port 8001) →
backend (port 8000) → frontend (port 3000).

### En cas de problème

| Symptôme | Cause probable et solution |
|---|---|
| `failed to connect to the docker API` | Docker Desktop n'est pas démarré. |
| `database "federateur_db" does not exist` ou mauvais mot de passe en lançant Alembic | Un PostgreSQL local occupe le port 5432. Mettre `POSTGRES_PORT=5433` dans `.env`, puis `docker compose up -d`. |
| Authentification refusée alors que le mot de passe du `.env` est bon | Le mot de passe a été changé après le premier démarrage : `docker compose down -v` puis `docker compose up -d`. |
| L'API refuse de démarrer : `SECRET_KEY` ou `AI_SERVICE_TOKEN` | Valeurs d'exemple encore présentes dans `.env` : les générer (voir §6). |
| `POST /analyze` renvoie 503 | Le service IA n'est pas lancé (port 8001) ou Ollama est arrêté. |
| `alembic` : commande introuvable | Le venv n'est pas activé : `.venv\Scripts\activate` dans `backend/`. |
