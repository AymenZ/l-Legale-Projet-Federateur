# Backend I-Légale — ce qui a été construit, et comment le tester

> Guide de l'API REST (Séance 4) : architecture, rôles, authentification, routes, sécurité, puis pas à pas
> pour lancer, tester et voir les résultats en base. Vue d'ensemble du projet : [`README.md`](../README.md).
> Contrat d'interface complet : [`docs/openapi.json`](openapi.json).

---

## Sommaire

1. [Vue d'ensemble](#1-vue-densemble)
2. [Organisation du code](#2-organisation-du-code)
3. [Base de données : ce qui a changé](#3-base-de-données--ce-qui-a-changé)
4. [Rôles et droits](#4-rôles-et-droits)
5. [Authentification (OAuth2 + JWT)](#5-authentification-oauth2--jwt)
6. [Les routes de l'API](#6-les-routes-de-lapi)
7. [Le cycle d'une analyse](#7-le-cycle-dune-analyse)
8. [Sécurité](#8-sécurité)
9. [Configuration (.env)](#9-configuration-env)
10. [Lancer le projet](#10-lancer-le-projet)
11. [Tests automatiques](#11-tests-automatiques)
12. [Tester à la main dans Swagger](#12-tester-à-la-main-dans-swagger)
13. [Voir les données en base](#13-voir-les-données-en-base)
14. [Démonstration de la Séance 4 (4 minutes)](#14-démonstration-de-la-séance-4-4-minutes)
15. [Limites connues](#15-limites-connues)

---

## 1. Vue d'ensemble

Le projet est découpé en **deux services FastAPI** qui partagent la même base PostgreSQL :

```mermaid
flowchart LR
    F["Frontend<br/>(Séance 5)"] -- "HTTPS / JSON<br/>Bearer JWT" --> B["backend/<br/>API REST, port 8000"]
    B -- "HTTP + X-Internal-Token" --> A["ai-service/<br/>API interne, port 8001"]
    B -- "SQLAlchemy" --> D[("PostgreSQL 16<br/>+ pgvector")]
    A -- "recherche vectorielle" --> D
    A --> L["Ollama<br/>LLM local"]
```

| Service | Rôle | Dépendances lourdes |
|:---|:---|:---|
| **backend** | Comptes, authentification, contrats, historique, partage avec les juristes, administration, persistance | Aucune (pas de PyTorch) |
| **ai-service** | Analyse RAG d'un texte de contrat (clauses, recherche d'articles, verdict du LLM) | PyTorch, BGE-M3, Ollama, GPU |

Le frontend ne parle **qu'au backend**. Le service IA n'est joignable qu'avec un secret partagé
(`AI_SERVICE_TOKEN`), il n'est pas fait pour être exposé.

C'est l'option « polyglotte » recommandée par le cours (backend principal + micro-service IA), avec Python des deux côtés.

---

## 2. Organisation du code

```text
backend/
├── app/
│   ├── main.py                     # création de l'app : CORS, en-têtes de sécurité, gestion des erreurs, routes
│   ├── core/
│   │   ├── config.py               # tous les réglages, lus depuis ../.env
│   │   ├── security.py             # Argon2id, JWT d'accès, refresh tokens
│   │   └── exceptions.py           # erreurs métier, chacune liée à un code HTTP
│   ├── db/
│   │   ├── base.py                 # Base SQLAlchemy + convention de nommage des contraintes
│   │   └── session.py              # moteur, sessions, get_db (injecté dans les routes)
│   ├── models/                     # tables
│   │   ├── user.py                 # User, LawyerProfile
│   │   ├── auth.py                 # RefreshToken, LoginAttempt
│   │   ├── contract.py             # Contract
│   │   ├── analysis.py             # Analysis, ClauseAnalysis, ClauseSource
│   │   ├── sharing.py              # AnalysisShare, Annotation
│   │   ├── legal_article.py        # LegalArticle (corpus, rempli par ai-service)
│   │   └── audit.py                # AuditLog
│   ├── schemas/                    # DTOs Pydantic : ce qui entre et sort de l'API
│   │   ├── auth.py  user.py  contract.py  analysis.py  admin.py  common.py
│   ├── services/                   # la logique métier
│   │   ├── auth_service.py         # inscription, connexion, rotation des tokens, force brute
│   │   ├── user_service.py         # profil, suppression de compte
│   │   ├── lawyer_service.py       # annuaire, profil de juriste
│   │   ├── contract_service.py     # dépôt (fichier / texte), accès, suppression
│   │   ├── text_extraction.py      # contrôle du type de fichier + extraction du texte
│   │   ├── file_storage.py         # écriture des fichiers hors Git
│   │   ├── analysis_service.py     # lancement, persistance, historique, partage, annotations
│   │   ├── ai_client.py            # appel du service IA, validation de sa réponse
│   │   ├── admin_service.py        # comptes, validation des juristes, stats, audit
│   │   └── audit_service.py        # écriture du journal d'audit
│   └── api/
│       ├── deps.py                 # utilisateur courant, contrôle des rôles, pagination
│       └── v1/
│           ├── router.py           # regroupe toutes les routes sous /api/v1
│           └── endpoints/          # auth.py  users.py  contracts.py  analyses.py  lawyers.py  admin.py  health.py
├── migrations/versions/            # 0001 schéma · 0002 index plein texte · 0003 auth, rôles, partage, audit
├── scripts/create_admin.py         # créer un administrateur
├── seed/seed.sql                   # données de test
├── tests/                          # 67 tests pytest
└── storage/uploads/                # fichiers déposés (ignoré par Git)
```

**Règle des couches** (demandée par le cours, « pas de Fat Controller ») :

| Couche | Fait | Ne fait pas |
|:---|:---|:---|
| `api/v1/endpoints/` | Lire la requête HTTP, valider les DTOs, choisir le code de statut | Pas de SQL, pas de règle métier |
| `services/` | Les règles : droits d'accès, doublons, appel de l'IA, audit | Ne connaît pas HTTP |
| `models/` | Les tables et leurs relations | — |

Côté `ai-service/`, deux fichiers ont été ajoutés : `app/service.py` (la classe **`AIService`** demandée en
Séance 3) et `app/main.py` (l'API interne `POST /api/v1/analyze`).

---

## 3. Base de données : ce qui a changé

La migration **0003** fait évoluer le schéma de la Séance 2 sans perdre de données :

| Changement | Pourquoi |
|:---|:---|
| `users.role` accepte `admin` ; ajout de `is_active`, `last_login_at` | Administration, désactivation de comptes |
| Nouvelle table `lawyer_profiles` (statut, spécialité, ville, `is_listed`) ; `users.is_listed` y est déplacé | Validation des juristes par un admin et annuaire (US-08) ; évite des colonnes vides chez les clients |
| `refresh_tokens` | Sessions : seule l'empreinte SHA-256 du token est stockée |
| `login_attempts` | Compter les échecs de connexion récents (force brute) |
| `analysis_shares` | Un client donne accès à une analyse à un juriste précis |
| `annotations` | Avis d'un juriste, sur l'analyse ou sur une clause |
| `audit_logs` | Trace des actions sensibles |
| `contracts.file_size_bytes` ; dans `clause_analyses` : `title`, `rule_quote`, `clause_value`, `comparison` | Taille du fichier ; raisonnement du LLM (prompt v3) |

Elle corrige aussi les noms des contraintes `CHECK` de la migration 0001, qui étaient doublés
(`ck_users_ck_users_role` → `ck_users_role`). Le schéma complet et le diagramme sont dans
[`docs/architecture.md`](architecture.md) (§6).

---

## 4. Rôles et droits

| Action | Client | Juriste en attente | Juriste validé | Admin |
|:---|:---:|:---:|:---:|:---:|
| S'inscrire soi-même | ✅ | ✅ | — | ❌ (script uniquement) |
| Déposer et analyser ses contrats | ✅ | ✅ | ✅ (mode « pro ») | ✅ |
| Voir l'annuaire des juristes | ✅ | ❌ | ❌ | ✅ |
| Partager une de ses analyses avec un juriste | ✅ | ✅ | ✅ | ✅ |
| Lire une analyse partagée avec lui | — | ❌ | ✅ | — |
| Annoter une analyse partagée | ❌ | ❌ | ✅ | ❌ |
| Apparaître dans l'annuaire | — | ❌ | ✅ (s'il le choisit) | — |
| Gérer les comptes, valider les juristes, stats, audit | ❌ | ❌ | ❌ | ✅ |
| Lire le contenu des contrats des autres | ❌ | ❌ | ❌ | ❌ |

- Un utilisateur ne voit que **ses** contrats et analyses. Pour la ressource d'un autre, la réponse est **404**
  (et non 403) : l'API ne révèle même pas qu'elle existe.
- Le **mode d'analyse** découle du rôle (US-07) : `client` pour un client, `pro` pour un juriste ou un admin.
- Le rôle est **relu en base à chaque requête** : un compte désactivé ou dont le rôle change est bloqué
  immédiatement, même avec un token encore valide.

---

## 5. Authentification (OAuth2 + JWT)

C'est le flux standard **OAuth2 « mot de passe »** de FastAPI, avec deux tokens :

| Token | Durée | Format | Stockage côté serveur |
|:---|:---|:---|:---|
| **Access token** | 15 min | JWT signé HS256 (`sub` = id, `role`, `type`, `exp`, `jti`) | Aucun |
| **Refresh token** | 7 jours | Chaîne aléatoire de 512 bits | Empreinte SHA-256 seulement |

```mermaid
sequenceDiagram
    participant C as Client (Swagger / frontend)
    participant API as Backend
    C->>API: POST /auth/token (username = e-mail, password)
    API-->>C: access_token (15 min) + refresh_token (7 j)
    C->>API: GET /users/me  — Authorization: Bearer <access_token>
    API-->>C: 200 profil
    Note over C,API: 15 minutes plus tard, l'access token expire (401)
    C->>API: POST /auth/refresh { refresh_token }
    API-->>C: NOUVELLE paire ; l'ancien refresh token est révoqué
    C->>API: POST /auth/refresh avec l'ANCIEN refresh token
    API-->>C: 401 et TOUTE la session est révoquée (vol présumé)
```

- **Rotation** : chaque refresh token ne sert qu'une fois.
- **Détection de vol** : si un token déjà utilisé revient, quelqu'un l'a copié ; toute la « famille » de tokens
  (la session) est révoquée et l'utilisateur doit se reconnecter.
- **Déconnexion** : `POST /auth/logout` révoque la session ; `POST /auth/logout-all` révoque tous les appareils.
- **Changement de mot de passe**, **désactivation** ou **changement de rôle** : toutes les sessions sont révoquées.

---

## 6. Les routes de l'API

Toutes les routes sont préfixées par `/api/v1`. 🔓 = sans connexion.

### Authentification et compte

| Méthode | Route | Description | Codes |
|:---|:---|:---|:---|
| POST 🔓 | `/auth/register` | Créer un compte client ou juriste | 201, 409, 422 |
| POST 🔓 | `/auth/token` | Se connecter (formulaire OAuth2) | 200, 401, 403, 429 |
| POST 🔓 | `/auth/refresh` | Renouveler les tokens | 200, 401 |
| POST | `/auth/logout` | Se déconnecter | 204 |
| POST | `/auth/logout-all` | Se déconnecter partout | 204 |
| GET | `/users/me` | Mon profil | 200 |
| PATCH | `/users/me` | Modifier mon nom | 200 |
| POST | `/users/me/password` | Changer mon mot de passe | 204, 401, 422 |
| DELETE | `/users/me` | Supprimer mon compte et toutes mes données | 204, 401 |

### Contrats

| Méthode | Route | Description | Codes |
|:---|:---|:---|:---|
| POST | `/contracts` | Déposer un fichier PDF ou DOCX (multipart : `title`, `file`) | 201, 409, 413, 422 |
| POST | `/contracts/text` | Déposer un texte collé | 201, 409, 422 |
| GET | `/contracts` | Mes contrats (paginé : `page`, `size`) | 200 |
| GET | `/contracts/{id}` | Détail, avec le texte extrait | 200, 404 |
| GET | `/contracts/{id}/file` | Télécharger le fichier d'origine | 200, 404 |
| DELETE | `/contracts/{id}` | Supprimer (fichier, analyses et partages compris) | 204, 404 |

### Analyses, partage, annotations

| Méthode | Route | Description | Codes |
|:---|:---|:---|:---|
| POST | `/analyze` | Lancer une analyse (voir §7) | 201, 202, 404, 422, 503, 504 |
| GET | `/analyses` | Historique (filtres : `status`, `contract_id`, `date_from`, `date_to`) | 200 |
| GET | `/analyses/{id}` | Détail : clauses, articles cités, raisonnement, annotations | 200, 404 |
| DELETE | `/analyses/{id}` | Supprimer une analyse | 204, 404 |
| GET | `/analyses/{id}/shares` | Juristes ayant accès | 200, 404 |
| POST | `/analyses/{id}/shares` | Partager avec un juriste validé (`lawyer_id`) | 201, 404, 409 |
| DELETE | `/analyses/{id}/shares/{lawyer_id}` | Retirer l'accès | 204, 404 |
| GET | `/analyses/{id}/annotations` | Annotations des juristes | 200, 404 |
| POST | `/analyses/{id}/annotations` | Annoter (juriste destinataire) | 201, 403, 404 |
| PATCH / DELETE | `/annotations/{id}` | Modifier / supprimer mon annotation | 200 / 204, 403, 404 |

### Juristes

| Méthode | Route | Description | Codes |
|:---|:---|:---|:---|
| GET | `/lawyers` | Annuaire (clients et admins ; filtres `specialty`, `city`) | 200, 403 |
| GET / PATCH | `/lawyers/me/profile` | Mon profil de juriste (spécialité, ville, présence dans l'annuaire) | 200, 409 |
| GET | `/lawyers/me/shared-analyses` | Analyses partagées avec moi (juriste validé) | 200, 403 |

### Administration (admin)

| Méthode | Route | Description |
|:---|:---|:---|
| GET | `/admin/users` | Lister (filtres `role`, `is_active`, `lawyer_status`, `search`) |
| GET | `/admin/users/{id}` | Détail d'un compte |
| PATCH | `/admin/users/{id}` | Activer / désactiver, changer le rôle |
| POST | `/admin/lawyers/{id}/review` | `approve`, `reject` ou `suspend` un juriste |
| GET | `/admin/stats` | Comptes par rôle, juristes par statut, analyses par statut, verdicts, latence moyenne, analyses par jour |
| GET | `/admin/audit-logs` | Journal d'audit (filtres `action`, `actor_id`) |

### Système

`GET /health` 🔓 : état de l'API, de la base et du service IA (`{"status": "ok", "database": "ok", "ai_service": "ok"}`).

---

## 7. Le cycle d'une analyse

`POST /api/v1/analyze` accepte un contrat déjà déposé **ou** un texte collé :

```json
{ "contract_id": "…uuid…" }
```
```json
{ "title": "CDI Dupont", "text": "Article 1 : …", "synchronous": false }
```

```mermaid
sequenceDiagram
    participant C as Client
    participant B as Backend
    participant AI as Service IA
    participant DB as PostgreSQL
    C->>B: POST /analyze
    B->>DB: contrat (créé ou retrouvé) + analyse « pending »
    alt synchronous = false (défaut)
        B-->>C: 202 Accepted + Location: /api/v1/analyses/{id}
        B->>AI: tâche de fond : POST /api/v1/analyze (texte, mode)
        AI-->>B: résultat JSON (validé par Pydantic)
        B->>DB: analyse « success » + clauses + articles cités
        C->>B: GET /analyses/{id} (jusqu'à success / failed)
    else synchronous = true (texte < 4 000 caractères)
        B->>AI: POST /api/v1/analyze
        AI-->>B: résultat
        B->>DB: enregistrement
        B-->>C: 201 Created + résultat complet
    end
```

- **Pourquoi deux modes ?** Un contrat complet prend environ une minute. Une requête HTTP ouverte une minute
  est fragile ; la tâche de fond répond tout de suite. Le mode synchrone sert aux textes courts et à la démo
  (201 attendu par le cours).
- **Si l'IA échoue** : l'analyse est enregistrée en `failed` avec un message. En synchrone, l'API répond
  503 (service IA arrêté), 504 (trop lent) ou 422 (contrat inexploitable).
- **Même texte deux fois** : le contrat existant est réutilisé, et une nouvelle analyse est créée.
- **Articles cités** : seuls ceux présents dans `legal_articles` sont enregistrés dans `clause_sources`.
- **Redémarrage du serveur** pendant une analyse : au démarrage suivant, elle passe en `failed`
  (« Analyse interrompue… ») et peut être relancée.

---

## 8. Sécurité

| Risque | Mesure |
|:---|:---|
| Mots de passe volés en base | Argon2id (pwdlib). Les hachés bcrypt du seed sont convertis en Argon2 à la connexion |
| Mots de passe faibles | 10 caractères minimum, au moins une lettre et un chiffre, ne contient pas l'e-mail (422 sinon) |
| Force brute | 5 échecs par compte ou 20 par IP en 15 min → 429 avec `Retry-After` |
| Énumération des comptes | Même message et même temps de réponse pour un e-mail inconnu ou un mauvais mot de passe |
| Token falsifié ou expiré | Signature vérifiée, algorithme imposé, champs obligatoires, type « access » contrôlé |
| Vol d'un refresh token | Rotation + révocation de toute la session en cas de réutilisation |
| Création d'un admin par l'API | Impossible : `role` limité à `client` / `juriste` à l'inscription ; admin par script uniquement |
| Accès aux données d'un autre | Contrôle de propriété dans chaque service ; 404 si la ressource ne lui appartient pas |
| Fichier malveillant | Type vérifié sur le contenu (signature `%PDF-` ou ZIP) et l'extension ; PDF protégé refusé ; fichier renommé aléatoirement ; chemin vérifié |
| Fichier énorme | Refus dès l'en-tête `Content-Length` (413), puis lecture bornée à 10 Mo |
| Service IA détourné | Jeton interne comparé en temps constant ; réponse de l'IA validée par Pydantic |
| Fuite d'informations | Erreurs 500 sans détail technique (journalisé côté serveur) ; jamais de haché dans les réponses |
| Navigateur | En-têtes `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store` ; HSTS en production ; CORS limité aux origines du `.env` |
| Documentation exposée | Swagger et `openapi.json` désactivés quand `ENVIRONMENT=production` |
| Secrets | Tout dans `.env` (ignoré par Git) ; l'API refuse de démarrer avec les valeurs d'exemple |
| Traçabilité | Journal d'audit : inscriptions, connexions et échecs, réutilisation de token, changements de rôle, validations, partages, suppressions |
| RGPD | Suppression de compte avec confirmation du mot de passe : contrats, fichiers, analyses, partages, sessions |

---

## 9. Configuration (.env)

| Variable | Rôle | Valeur par défaut |
|:---|:---|:---|
| `SECRET_KEY` | Signature des JWT (32 caractères min., **à générer**) | — (obligatoire) |
| `AI_SERVICE_TOKEN` | Secret partagé backend ↔ service IA (**à générer**) | — (obligatoire) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | Durée des tokens | 15 / 7 |
| `AI_SERVICE_URL` | Adresse du service IA | `http://127.0.0.1:8001` |
| `CORS_ORIGINS` | Origines autorisées (séparées par des virgules) | ports 3000 et 5173 |
| `MAX_UPLOAD_MB` | Taille max d'un fichier | 10 |
| `ENVIRONMENT` | `development` ou `production` | `development` |
| `POSTGRES_*` | Connexion à la base | voir `.env.example` |

Générer un secret :

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 10. Lancer le projet

Ordre : base → service IA → backend. Trois terminaux PowerShell, à la racine du dépôt.

**1. Base de données** (Docker Desktop ouvert) :

```powershell
docker compose up -d
```

**2. Schéma et données de test** (une fois, ou après une nouvelle migration) :

```powershell
cd backend
.venv\Scripts\activate
alembic upgrade head
Get-Content seed/seed.sql | docker exec -i federateur_postgres psql -U postgres -d federateur_db
```

**3. Service IA** (terminal 1 ; Ollama doit tourner ; démarrage 15 s à 1 min) :

```powershell
cd ai-service
..\backend\.venv\Scripts\activate
uvicorn app.main:app --port 8001
```

Prêt quand `http://127.0.0.1:8001/health` renvoie `"status":"ok"`.

**4. Backend** (terminal 2) :

```powershell
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

**5. Créer un administrateur** (terminal 3, une fois ; le mot de passe est demandé sans être affiché) :

```powershell
cd backend
.venv\Scripts\activate
python -m scripts.create_admin --email admin@ilegale.fr --name "Admin I-Légale"
```

**Comptes du seed** (mot de passe `Password123!`) :

| E-mail | Rôle |
|:---|:---|
| `sarah.client@example.com` | client |
| `karim.tpe@example.com` | client |
| `maitre.dupont@example.com` | juriste validé et listé (Droit social, Paris) |
| `maitre.martin@example.com` | juriste en attente de validation |

---

## 11. Tests automatiques

```powershell
cd backend
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest
```

Résultat attendu : `67 passed`. Le conteneur PostgreSQL doit tourner. Les tests :

- créent une base séparée **`federateur_test`** et la migrent avec Alembic (la base de dev n'est jamais touchée) ;
- vident les tables avant chaque test ;
- **simulent le service IA** : ni GPU ni Ollama nécessaires, et on peut provoquer ses pannes ;
- écrivent les fichiers dans un dossier temporaire.

| Fichier | Ce qui est vérifié |
|:---|:---|
| `test_auth.py` (12) | Inscription, e-mail insensible à la casse, politique de mot de passe, rôle admin refusé, même erreur pour e-mail inconnu et mauvais mot de passe, blocage après 5 échecs (429), tokens invalides / expirés / falsifiés, rotation et détection de réutilisation, déconnexion, changement de mot de passe, en-têtes de sécurité |
| `test_contracts.py` (6) | Dépôt de texte, doublon (409), DOCX déposé puis retéléchargé à l'identique, faux PDF et PDF corrompu (422), fichier trop gros (413), isolation entre utilisateurs (404), erreurs de validation (422) |
| `test_analyses.py` (10) | Analyse synchrone (201) enregistrée avec clauses et articles, tâche de fond (202 puis succès), mode selon le rôle, réutilisation du contrat, pannes de l'IA (503, 504) enregistrées, échec en tâche de fond, synchrone refusé pour un texte long, validation des requêtes, historique filtré et isolé, parcours complet partage → annotation → révocation |
| `test_admin_and_accounts.py` (6) | Routes admin interdites aux autres, validation d'un juriste, désactivation effective immédiatement, un admin ne peut pas se bloquer lui-même, statistiques et journal d'audit, suppression de compte (RGPD) |
| `test_api.py` (18) | Tests de l'audit de la séance 6 : santé, analyse nominale (201), rejets (422), mock de l'IA, contraintes des DTOs, jeton exigé sur toutes les routes privées |
| `test_routes.py` (5) | Profil, déconnexion de tous les appareils, détail d'un utilisateur, suppression d'analyse, liste des partages, modification des annotations |
| `test_ai_client.py` (10) | Vrai client du service IA avec un réseau simulé : jeton envoyé, délai dépassé, service arrêté, réponses invalides |

Lancer un seul fichier ou un seul test :

```powershell
python -m pytest tests/test_auth.py
python -m pytest -k refresh
```

---

## 12. Tester à la main dans Swagger

Ouvrir **http://localhost:8000/docs**.

### Se connecter

1. Cliquer sur **Authorize** (cadenas en haut à droite).
2. `username` : `sarah.client@example.com`, `password` : `Password123!`, puis **Authorize**.
3. Toutes les requêtes suivantes partent avec le token. Il expire au bout de 15 minutes : se reconnecter
   de la même façon. Pour changer d'utilisateur : **Logout** dans la même fenêtre, puis un autre compte.

### Scénario A — Le client analyse un contrat

1. **`POST /api/v1/analyze`** → *Try it out* → corps :
   ```json
   {
     "title": "Clause de test",
     "text": "Article 1 : Période d'essai\nLe présent contrat ne deviendra définitif qu'à l'issue d'une période d'essai de huit mois. La salariée est engagée en qualité d'employée administrative.",
     "synchronous": true
   }
   ```
   Attendu : **201**, environ 5 s ; une clause `non_conforme`, `comparison: "contredit"`, la règle de
   `L1221-19` recopiée dans `rule_quote`, `clause_value: "huit mois"`.
2. **`POST /api/v1/contracts`** → `title` : « CDD Legalplace », `file` : `data/contrats/cdd_modele_legalplace.pdf`.
   Attendu : **201**. Copier l'`id`.
3. **`POST /api/v1/analyze`** avec `{"contract_id": "<id copié>"}`. Attendu : **202**, statut `pending`.
4. **`GET /api/v1/analyses/{analysis_id}`** toutes les 15 à 20 secondes : `pending` puis `success` après environ 1 min.
5. **`GET /api/v1/analyses`** : l'historique. Essayer `status=success`, ou `date_from` = la date du jour.

### Scénario B — Partage avec un juriste et annotation

1. Toujours en client : **`GET /api/v1/lawyers`** → copier l'`id` de Me Claire Dupont.
2. **`POST /api/v1/analyses/{analysis_id}/shares`** avec `{"lawyer_id": "<id>"}` → **201**.
3. Se reconnecter en `maitre.dupont@example.com`.
4. **`GET /api/v1/lawyers/me/shared-analyses`** → l'analyse apparaît. **`GET /api/v1/analyses/{id}`** → copier
   l'`id` d'une clause.
5. **`POST /api/v1/analyses/{id}/annotations`** :
   ```json
   { "body": "Je confirme : la durée est excessive.", "clause_id": "<id de clause>", "decision": "valide" }
   ```
   → **201**.
6. Se reconnecter en client : **`GET /api/v1/analyses/{id}`** → l'annotation figure dans `annotations`.

### Scénario C — L'administrateur

1. Se connecter avec le compte créé par `create_admin`.
2. **`GET /api/v1/admin/users?lawyer_status=pending`** → Me Paul Martin.
3. **`POST /api/v1/admin/lawyers/{id}/review`** avec `{"decision": "approve"}` → son profil passe à `approved`.
4. **`GET /api/v1/admin/stats`** et **`GET /api/v1/admin/audit-logs`** (essayer `action=auth.`).

### Scénario D — Vérifier les refus (robustesse)

| Essai | Résultat attendu |
|:---|:---|
| N'importe quelle route sans **Authorize** | 401 |
| `POST /analyze` avec `{"title": "x", "text": "trop court"}` | 422, `code: "validation_error"` et le détail des champs |
| `POST /analyze` avec `{}` | 422 (« fournir soit contract_id, soit text ») |
| `POST /analyze` avec un `contract_id` inventé | 404 |
| En client : `GET /admin/stats` | 403 |
| En juriste : `GET /lawyers` | 403 (annuaire réservé aux clients) |
| `POST /auth/register` avec `"role": "admin"` | 422 |
| `POST /auth/register` avec le mot de passe `abc` | 422 |
| 6 connexions avec un mauvais mot de passe | 401 ×5, puis 429 (pour débloquer : attendre 15 min, ou vider `login_attempts`, voir §13) |
| `POST /contracts` avec un fichier `.txt` renommé en `.pdf` | 422 |
| Arrêter le service IA, puis `POST /analyze` synchrone | 503 |

### Sans Swagger (PowerShell)

```powershell
$tok = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/token `
  -Body @{ username = "sarah.client@example.com"; password = "Password123!" }
$h = @{ Authorization = "Bearer $($tok.access_token)" }
Invoke-RestMethod -Uri http://localhost:8000/api/v1/users/me -Headers $h
Invoke-RestMethod -Uri http://localhost:8000/api/v1/analyses -Headers $h
```

---

## 13. Voir les données en base

**Adminer** : http://localhost:8080 (système PostgreSQL, serveur `database`, utilisateur `postgres`,
mot de passe du `.env`, base `federateur_db`).

| Table | À regarder |
|:---|:---|
| `users` | `hashed_password` commence par `$argon2id$` après une connexion : jamais de mot de passe en clair |
| `lawyer_profiles` | Statut des juristes, `is_listed` |
| `contracts` | `content_hash`, `file_path` (nom aléatoire), `extracted_text` |
| `analyses` | `status`, `global_risk_level`, `latency_ms`, `raw_output` (JSON complet de l'IA) |
| `clause_analyses` | Une ligne par clause : verdict, `rule_quote`, `clause_value`, `comparison` |
| `clause_sources` | Articles cités, liés à `legal_articles` |
| `analysis_shares`, `annotations` | Partages et avis des juristes |
| `refresh_tokens` | Seulement des empreintes (`token_hash`) ; `revoked_at` rempli après rotation ou déconnexion |
| `login_attempts`, `audit_logs` | Traces des connexions et des actions sensibles |

Requêtes utiles (onglet **Commande SQL** d'Adminer, ou en terminal avec
`docker exec -it federateur_postgres psql -U postgres -d federateur_db`) :

```sql
-- Dernières analyses avec leur contrat et leur propriétaire
SELECT a.created_at, u.email, c.title, a.status, a.global_risk_level, a.latency_ms
FROM analyses a JOIN contracts c ON c.id = a.contract_id JOIN users u ON u.id = c.user_id
ORDER BY a.created_at DESC LIMIT 10;

-- Clauses de la dernière analyse et articles cités
SELECT ca.position, ca.status, ca.comparison, ca.clause_value, string_agg(la.article_ref, ', ') AS articles
FROM clause_analyses ca
LEFT JOIN clause_sources cs ON cs.clause_analysis_id = ca.id
LEFT JOIN legal_articles la ON la.id = cs.article_id
WHERE ca.analysis_id = (SELECT id FROM analyses ORDER BY created_at DESC LIMIT 1)
GROUP BY ca.position, ca.status, ca.comparison, ca.clause_value ORDER BY ca.position;

-- Journal d'audit récent
SELECT created_at, action, actor_id, target_type, details FROM audit_logs ORDER BY created_at DESC LIMIT 20;

-- Débloquer un compte après des essais de force brute (développement uniquement)
DELETE FROM login_attempts WHERE email = 'sarah.client@example.com';
```

Les fichiers déposés sont dans `backend/storage/uploads/<id de l'utilisateur>/`, sous un nom aléatoire.

---

## 14. Démonstration de la Séance 4 (4 minutes)

À préparer : base, service IA et backend lancés ; Swagger ouvert et connecté en `sarah.client@example.com` ;
Adminer ouvert sur `analyses` ; l'arborescence de `backend/app/` visible dans l'éditeur.

| Minute | Montrer | Dire |
|:---|:---|:---|
| 1 | `backend/app/` : `api/v1/endpoints/` → `services/` → `models/`, `schemas/` | Couches séparées : les routes ne font que du HTTP, la logique est dans les services, les DTOs filtrent entrées et sorties. L'IA est un service séparé appelé en HTTP avec un jeton interne |
| 2 | `POST /api/v1/analyze`, scénario A étape 1 (`synchronous: true`) | Réponse **201** : verdict par clause, règle recopiée de l'article, valeur de la clause, articles cités |
| 3 | Adminer : nouvelle ligne dans `analyses`, ses lignes dans `clause_analyses` et `clause_sources` | Persistance via l'ORM SQLAlchemy, liée au contrat et à l'utilisateur |
| 4 | `POST /analyze` avec `{"title": "x", "text": "trop court"}` → **422** ; sans token → **401** ; en client sur `/admin/stats` → **403** | Codes HTTP sémantiques, validation Pydantic, contrôle des rôles. Pour un contrat complet : 202 et tâche de fond |

Questions probables :
- *Pourquoi 202 ?* Une analyse complète dure environ une minute : on répond tout de suite et le client suit le statut.
- *Comment sont protégés les mots de passe et les sessions ?* §5 et §8.
- *Que se passe-t-il si l'IA tombe ?* 503 ou 504 en synchrone, analyse `failed` avec un message en tâche de fond. Le serveur ne plante pas.

---

## 15. Limites connues

- **Tâches de fond en mémoire** : elles tournent dans le processus de l'API (FastAPI `BackgroundTasks`). Un
  redémarrage les interrompt ; elles passent alors en `failed`. Une file de tâches (Celery, RQ) serait la suite
  logique en production.
- **Analyses une par une** : le service IA traite une analyse à la fois (un seul GPU).
- **Pas de vérification d'e-mail ni de mot de passe oublié** : aucun serveur d'e-mail n'est configuré.
- **Limitation de débit limitée à la connexion** : pas de quota sur `/analyze`.
- **Le frontend prévu est React + Vite** (port 5173) ; le cours parle de Next.js (port 3000). Les deux origines
  sont autorisées dans `CORS_ORIGINS`.
