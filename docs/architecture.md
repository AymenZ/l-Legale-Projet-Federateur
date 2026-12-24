# Architecture & Modèle de Données — I-Légale

> Séance 2 · Document de conception. L'ERD est en 3NF. Les points à confirmer en S3 sont signalés par ⚠️.

---

## 1. Vue d'ensemble

```mermaid
flowchart LR
    U["Utilisateur (client ou juriste)"] --> F["Frontend<br/>React + Vite"]
    F -- "HTTPS / JSON" --> B["API FastAPI<br/>auth JWT, routes, ORM"]
    B -- "HTTP / JSON" --> S["Service IA (RAG)<br/>ai-service/"]
    B -- "SQLAlchemy" --> D[("PostgreSQL 16<br/>+ pgvector")]
    S -- "recherche vectorielle" --> D
    S --> L["LLM<br/>Ollama ou API"]
```

Le moteur IA est un service séparé, dans le dossier `ai-service/` au même niveau que `backend/`. Le backend gère les utilisateurs, les contrats et la persistance ; le service IA fait l'extraction, le retrieval et l'appel au LLM. Ils sont découplés par une interface : l'IA reçoit un contrat et renvoie un JSON validé par Pydantic. Le schéma de la base reste géré par les migrations Alembic du backend ; le service IA lit et alimente seulement la table `legal_articles`.

---

## 2. Diagramme Entités-Relations

```mermaid
erDiagram
    USERS ||--o{ CONTRACTS : "depose"
    CONTRACTS ||--o{ ANALYSES : "est_analyse"
    ANALYSES ||--o{ CLAUSE_ANALYSES : "contient"
    CLAUSE_ANALYSES ||--o{ CLAUSE_SOURCES : "cite"
    LEGAL_ARTICLES ||--o{ CLAUSE_SOURCES : "est_cite_par"

    USERS {
        uuid id PK
        varchar email UK
        varchar hashed_password
        varchar full_name
        varchar role "client | juriste | admin"
        boolean is_active "compte actif"
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
    }

    CONTRACTS {
        uuid id PK
        uuid user_id FK
        varchar title
        varchar source_type "pdf | docx | text"
        varchar file_name "NULL si texte collé"
        char content_hash "SHA-256 du texte, unique par utilisateur"
        text extracted_text
        timestamptz uploaded_at
        timestamptz updated_at
    }

    ANALYSES {
        uuid id PK
        uuid contract_id FK
        varchar mode "client | pro"
        varchar status "pending | success | failed"
        varchar global_risk_level "faible | moyen | eleve"
        boolean needs_professional
        varchar llm_model "version du LLM"
        varchar embedding_model "modele d'embeddings"
        varchar prompt_version "version du prompt"
        int latency_ms
        jsonb raw_output "JSON complet valide par Pydantic"
        text error_message
        timestamptz created_at
        timestamptz updated_at
    }

    CLAUSE_ANALYSES {
        uuid id PK
        uuid analysis_id FK
        int position "ordre dans le contrat"
        text clause_text
        varchar category "periode_essai, non_concurrence..."
        varchar status "conforme | non_conforme | a_verifier"
        varchar risk_level "faible | moyen | eleve"
        text explanation
        text suggested_correction
        real confidence_score "0.0 a 1.0"
        timestamptz created_at
    }

    LEGAL_ARTICLES {
        uuid id PK
        varchar article_ref UK "ex: L1221-19"
        varchar code_name "Code du travail"
        varchar section_title
        text content
        varchar legal_status "en_vigueur | abroge"
        date valid_from
        vector embedding "vector(1024)"
        timestamptz created_at
        timestamptz updated_at
    }

    CLAUSE_SOURCES {
        uuid id PK
        uuid clause_analysis_id FK
        uuid article_id FK
        text extract "passage cite"
        real retrieval_score "similarite cosinus"
        timestamptz created_at
    }
```

### Cardinalités

| Relation | Cardinalité | Justification |
|:---|:---:|:---|
| `users` → `contracts` | 1 – N | Un utilisateur dépose plusieurs contrats, un contrat appartient à un seul utilisateur. |
| `contracts` → `analyses` | 1 – N | Un contrat peut être ré-analysé (autre modèle, autre mode). On garde l'historique. |
| `analyses` → `clause_analyses` | 1 – N | Une analyse produit un verdict par clause. |
| `clause_analyses` ↔ `legal_articles` | N – N | Une clause cite plusieurs articles et un article est cité par de nombreuses clauses. La table de jonction `clause_sources` porte l'extrait et le score. |

---

## 3. Dictionnaire des données

### `users`
| Attribut | Type SQL | Null | Contraintes | Description |
|:---|:---|:---:|:---|:---|
| `id` | UUID | NON | PK, `DEFAULT gen_random_uuid()` | Identifiant |
| `email` | VARCHAR(255) | NON | UNIQUE | Identifiant de connexion |
| `hashed_password` | VARCHAR(255) | NON | – | Hash bcrypt / argon2 |
| `full_name` | VARCHAR(150) | NON | – | Nom affiché (et dans l'annuaire des juristes) |
| `role` | VARCHAR(20) | NON | `CHECK (role IN ('client','juriste','admin'))` | Rôle, détermine les droits et le mode d'analyse |
| `is_active` | BOOLEAN | NON | `DEFAULT TRUE` | Un compte désactivé par un admin ne peut plus se connecter |
| `last_login_at` | TIMESTAMPTZ | OUI | – | Dernière connexion réussie |
| `created_at` | TIMESTAMPTZ | NON | `DEFAULT now()` | Date d'inscription |
| `updated_at` | TIMESTAMPTZ | NON | `DEFAULT now()`, mis à jour par trigger | Dernière modification |

### `contracts`
| Attribut | Type SQL | Null | Contraintes | Description |
|:---|:---|:---:|:---|:---|
| `id` | UUID | NON | PK | Identifiant |
| `user_id` | UUID | NON | FK → `users(id)` **ON DELETE CASCADE** | Propriétaire |
| `title` | VARCHAR(255) | NON | – | Titre donné par l'utilisateur |
| `source_type` | VARCHAR(10) | NON | `CHECK (source_type IN ('pdf','docx','text'))` | Format d'entrée |
| `file_name` | VARCHAR(255) | OUI | – | Nom du fichier d'origine |
| `content_hash` | CHAR(64) | NON | `UNIQUE (user_id, content_hash)` | SHA-256 du texte : empêche de déposer deux fois le même contrat pour un utilisateur |
| `extracted_text` | TEXT | NON | – | Texte extrait, base de la segmentation |
| `uploaded_at` | TIMESTAMPTZ | NON | `DEFAULT now()` | Date de dépôt |
| `updated_at` | TIMESTAMPTZ | NON | `DEFAULT now()`, mis à jour par trigger | Dernière modification |

### `analyses` (stockage de la brique IA)
| Attribut | Type SQL | Null | Contraintes | Description |
|:---|:---|:---:|:---|:---|
| `id` | UUID | NON | PK | Identifiant |
| `contract_id` | UUID | NON | FK → `contracts(id)` **ON DELETE CASCADE** | Contrat analysé |
| `mode` | VARCHAR(10) | NON | `CHECK (mode IN ('client','pro'))` | Profondeur de l'analyse |
| `status` | VARCHAR(10) | NON | `CHECK (status IN ('pending','success','failed'))`, `DEFAULT 'pending'` | État du traitement |
| `global_risk_level` | VARCHAR(10) | OUI | `CHECK (... IN ('faible','moyen','eleve'))` | NULL tant que l'analyse n'est pas terminée |
| `needs_professional` | BOOLEAN | NON | `DEFAULT FALSE` | Règle déterministe (ex. risque élevé) |
| `llm_model` | VARCHAR(100) | OUI | – | Version du LLM utilisé |
| `embedding_model` | VARCHAR(100) | OUI | – | Modèle d'embeddings utilisé |
| `prompt_version` | VARCHAR(50) | OUI | – | Version du prompt (ex. `v1`), pour comparer les prompts |
| `latency_ms` | INTEGER | OUI | `CHECK (latency_ms >= 0)` | Durée totale de l'inférence |
| `raw_output` | JSONB | OUI | – | JSON complet validé, pour audit et rejeu |
| `error_message` | TEXT | OUI | – | Cause de l'échec si `status = 'failed'` |
| `created_at` | TIMESTAMPTZ | NON | `DEFAULT now()` | Date de l'analyse |
| `updated_at` | TIMESTAMPTZ | NON | `DEFAULT now()`, mis à jour par trigger | Passe de `pending` à `success` ou `failed` |

### `clause_analyses`
| Attribut | Type SQL | Null | Contraintes | Description |
|:---|:---|:---:|:---|:---|
| `id` | UUID | NON | PK | Identifiant |
| `analysis_id` | UUID | NON | FK → `analyses(id)` **ON DELETE CASCADE** | Analyse parente |
| `position` | INTEGER | NON | `UNIQUE (analysis_id, position)` | Ordre de la clause dans le contrat |
| `clause_text` | TEXT | NON | – | Extrait de la clause |
| `category` | VARCHAR(50) | NON | – | `periode_essai`, `non_concurrence`, `duree_travail`… |
| `status` | VARCHAR(15) | NON | `CHECK (status IN ('conforme','non_conforme','a_verifier'))` | Verdict |
| `risk_level` | VARCHAR(10) | NON | `CHECK (risk_level IN ('faible','moyen','eleve'))` | Niveau de risque |
| `explanation` | TEXT | NON | – | Explication du verdict |
| `suggested_correction` | TEXT | OUI | – | Correction proposée |
| `confidence_score` | REAL | OUI | `CHECK (confidence_score BETWEEN 0 AND 1)` | Score de confiance |
| `created_at` | TIMESTAMPTZ | NON | `DEFAULT now()` | Date de création. Table immuable : pas de `updated_at`. |

### `legal_articles` (corpus du RAG)
| Attribut | Type SQL | Null | Contraintes | Description |
|:---|:---|:---:|:---|:---|
| `id` | UUID | NON | PK | Identifiant |
| `article_ref` | VARCHAR(30) | NON | UNIQUE | Référence, ex. `L1221-19` |
| `code_name` | VARCHAR(100) | NON | `DEFAULT 'Code du travail'` | Code d'origine |
| `section_title` | VARCHAR(255) | OUI | – | Titre / chapitre |
| `content` | TEXT | NON | – | Texte intégral de l'article |
| `legal_status` | VARCHAR(15) | NON | `CHECK (legal_status IN ('en_vigueur','abroge'))` | Seuls les articles en vigueur sont interrogés |
| `valid_from` | DATE | OUI | – | Date d'entrée en vigueur |
| `embedding` | VECTOR(1024) | OUI | – | Embedding pour la recherche sémantique ⚠️ |
| `created_at` | TIMESTAMPTZ | NON | `DEFAULT now()` | Date d'ingestion |
| `updated_at` | TIMESTAMPTZ | NON | `DEFAULT now()`, mis à jour par trigger | Mise à jour du corpus |

### `clause_sources` (table de jonction)
| Attribut | Type SQL | Null | Contraintes | Description |
|:---|:---|:---:|:---|:---|
| `id` | UUID | NON | PK | Identifiant |
| `clause_analysis_id` | UUID | NON | FK → `clause_analyses(id)` **ON DELETE CASCADE** | Clause concernée |
| `article_id` | UUID | NON | FK → `legal_articles(id)` **ON DELETE RESTRICT** | Article cité |
| `extract` | TEXT | NON | – | Passage cité |
| `retrieval_score` | REAL | OUI | – | Similarité cosinus du retrieval |
| `created_at` | TIMESTAMPTZ | NON | `DEFAULT now()` | Date de création. Table immuable : pas de `updated_at`. |
| | | | `UNIQUE (clause_analysis_id, article_id)` | Pas de doublon de citation |

---

## 4. Choix de conception

1. **3NF.** Chaque attribut dépend de la clé, de toute la clé et rien que de la clé.
   - `analyses` n'a pas de `user_id`, car l'utilisateur se déduit de `contracts`. Le contrôle d'accès (US-06) se fait par jointure.
   - Les articles ne sont pas recopiés dans chaque clause : ils sont référencés via `clause_sources`.
   - **Duplications volontaires :** `global_risk_level`, `needs_professional` et `raw_output` sont calculés à partir des clauses. Ils sont stockés pour la performance des requêtes et pour l'audit (instantané du résultat tel que validé), pas par oubli de normalisation.
2. **Deux niveaux pour la sortie IA.** Les verdicts sont stockés dans des colonnes typées dans `clause_analyses`. On peut ainsi filtrer et compter en SQL (« toutes les clauses non conformes »). Le JSON brut complet est gardé en `JSONB` dans `analyses.raw_output`. Il sert à l'audit, au rejeu et à absorber l'évolution du schéma de sortie.
3. **Garde-fou anti-hallucination.** `clause_sources.article_id` est une clé étrangère vers `legal_articles`. Une citation vers un article inexistant est donc impossible en base, en plus de la validation Pydantic. `ON DELETE RESTRICT` empêche de supprimer un article déjà cité.
4. **Politique de suppression.**
   - `CASCADE` sur la chaîne utilisateur → contrat → analyse → clauses → sources : supprimer un compte supprime tout (RGPD).
   - `RESTRICT` sur le corpus légal, qui est une donnée de référence indépendante des utilisateurs.
5. **Traçabilité de l'IA.** `llm_model`, `embedding_model`, `prompt_version`, `latency_ms` et `status` permettent de comparer les modèles et les prompts en S3 et de diagnostiquer les échecs.
6. **Horodatage.** Chaque table a `created_at`. Les tables modifiables (`users`, `contracts`, `analyses`, `legal_articles`) ont aussi `updated_at`, mis à jour automatiquement par un trigger PostgreSQL. `clause_analyses` et `clause_sources` sont des traces immuables : une fois écrites, elles ne changent plus, donc pas de `updated_at`.
7. **Index.**
   - B-Tree sur `contracts(user_id)`, `analyses(contract_id)`, `clause_analyses(analysis_id)` et `clause_sources(article_id)`. Les contraintes `UNIQUE` créent aussi leurs propres index.
   - Index `HNSW (embedding vector_cosine_ops)` sur `legal_articles` pour la recherche vectorielle.
   - Index GIN optionnel sur `analyses.raw_output` si on interroge le JSON.
8. **Hors périmètre, assumé.** Pas de table `audit_logs`, non demandée pour le MVP (le gabarit en propose une à titre d'exemple). Pas de table `convention_collective` (Could Have).

## 5. Points à confirmer

- ⚠️ **Modèle d'embeddings et dimension.** On part sur `BAAI/bge-m3` (1024 dimensions, textes jusqu'à 8 192 tokens, multilingue). Il couvre les articles longs du Code du travail (262 articles dépassent 2 000 caractères) et les fiches pratiques du ministère fournies dans `data/corpus/` ont déjà des embeddings BGE-M3 calculés. Choix provisoire : le benchmark de S3 valide ou change le modèle. En cas de changement, il faut modifier `VECTOR(n)` par une nouvelle migration et recalculer tous les embeddings. L'index HNSW de pgvector accepte jusqu'à 2 000 dimensions.
- ⚠️ **Articles très longs.** Même avec 8 192 tokens, quelques articles (jusqu'à 112 000 caractères) dépassent la limite. Si le benchmark le justifie, on ajoutera en S3 une table `article_chunks` (article, numéro de morceau, texte, embedding) et le retrieval se fera sur les morceaux.
- **Mise à jour du corpus.** Un article modifié est mis à jour en place. L'ancienne version citée dans une analyse reste lisible dans `clause_sources.extract`.
- **Annuaire des juristes (US-08).** Réalisé avec la table `lawyer_profiles` (migration 0003, voir §6) : un juriste apparaît s'il est validé par un admin et a choisi d'être listé.

---

## 6. Évolution du schéma : authentification, rôles et collaboration (migration 0003)

La séance 4 ajoute le rôle `admin`, la validation des juristes, les sessions sécurisées, le partage d'une
analyse avec un juriste et le journal d'audit. `users.is_listed` est déplacé dans `lawyer_profiles`.

```mermaid
erDiagram
    USERS ||--o| LAWYER_PROFILES : "a_un_profil"
    USERS ||--o{ REFRESH_TOKENS : "ouvre"
    USERS ||--o{ CONTRACTS : "depose"
    ANALYSES ||--o{ ANALYSIS_SHARES : "est_partagee"
    USERS ||--o{ ANALYSIS_SHARES : "recoit (juriste)"
    ANALYSES ||--o{ ANNOTATIONS : "est_annotee"
    CLAUSE_ANALYSES |o--o{ ANNOTATIONS : "vise"
    USERS ||--o{ ANNOTATIONS : "redige"
    USERS |o--o{ AUDIT_LOGS : "agit"

    LAWYER_PROFILES {
        uuid user_id PK, FK
        varchar status "pending | approved | rejected | suspended"
        varchar specialty
        varchar city
        boolean is_listed "seulement si approved"
        uuid reviewed_by_id FK "admin, SET NULL"
        timestamptz reviewed_at
    }
    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        uuid family_id "une session"
        char token_hash UK "SHA-256, jamais le token"
        timestamptz expires_at
        timestamptz revoked_at
    }
    LOGIN_ATTEMPTS {
        uuid id PK
        varchar email
        varchar ip
        boolean success
        timestamptz created_at
    }
    ANALYSIS_SHARES {
        uuid id PK
        uuid analysis_id FK
        uuid lawyer_id FK
    }
    ANNOTATIONS {
        uuid id PK
        uuid analysis_id FK
        uuid clause_analysis_id FK "optionnel"
        uuid author_id FK
        varchar decision "valide | conteste"
        text body
    }
    AUDIT_LOGS {
        uuid id PK
        uuid actor_id FK "SET NULL"
        varchar action
        varchar target_type
        uuid target_id
        jsonb details
    }
```

| Table | Rôle | Choix |
|:---|:---|:---|
| `lawyer_profiles` | Informations propres aux juristes | Table 1–1 plutôt que des colonnes vides chez les clients (3NF) ; `CHECK` : listé seulement si validé |
| `refresh_tokens` | Sessions | Seule l'empreinte est stockée ; `family_id` permet de révoquer toute une session si un token volé est réutilisé |
| `login_attempts` | Limitation de la force brute | Index `(email, created_at)` et `(ip, created_at)` pour compter les échecs récents |
| `analysis_shares` | Accès d'un juriste à une analyse | `UNIQUE (analysis_id, lawyer_id)` ; suppression = révocation |
| `annotations` | Avis du juriste, global ou par clause | `CASCADE` avec l'analyse et la clause |
| `audit_logs` | Traçabilité des actions sensibles | `actor_id` en `SET NULL` : la trace survit à la suppression du compte, sans données personnelles |

Autres colonnes ajoutées : `contracts.file_size_bytes` ; dans `clause_analyses`, `title`, `rule_quote`,
`clause_value` et `comparison` (raisonnement du LLM, prompt v3).

La migration 0003 renomme aussi les contraintes `CHECK` créées en 0001, dont le nom avait été doublé par la
convention de nommage (`ck_users_ck_users_role` devient `ck_users_role`).

### Migration 0004 : fichiers en base

Les fichiers déposés passent du disque du serveur à la table `contract_files` (`contract_id` clé primaire et étrangère vers
`contracts`, `content` BYTEA, `CASCADE`). La colonne `contracts.file_path` disparaît. Raison : le disque d'un hébergeur cloud
est effacé à chaque redémarrage. La table est séparée pour que les listes de contrats ne lisent jamais le contenu des fichiers.
