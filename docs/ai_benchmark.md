# Fiche d'Évaluation & Benchmark du Composant IA — I-Légale

> Livrable Séance 3 → Séance 4. Mesures du 18/12/2026, sur une seule machine (voir §1), une exécution par test.
> Scripts reproductibles : `ai-service/scripts/benchmark.py` (contrats + cas limites) et `ai-service/scripts/evaluate.py` (jeu annoté).
> Résultats bruts : `ai-service/reports/benchmark_20261218-003116.json` et `ai-service/reports/eval_*.md`.

---

## 1. Caractéristiques Techniques du Modèle

| | |
|:---|:---|
| **Type de brique IA** | RAG (Retrieval-Augmented Generation) sur le Code du travail, verdict clause par clause |
| **LLM** | `llama3.1:8b` (Meta Llama 3.1, 8 milliards de paramètres, quantifié 4 bits) servi en local par **Ollama** |
| **Modèle d'embeddings** | `BAAI/bge-m3` (Hugging Face, `sentence-transformers`), 1 024 dimensions, multilingue |
| **Base de connaissances** | 9 738 articles du Code du travail **en vigueur**, indexés dans PostgreSQL 16 + pgvector (index HNSW, distance cosinus) |
| **Contexte LLM** | 8 192 tokens (clause + 5 articles complets + raisonnement) |
| **Prompt** | version `v3` : grille de raisonnement imposée (articles applicables → règle recopiée → valeur de la clause → comparaison) avant l'explication |
| **Format de sortie garanti** | JSON contraint par le schéma au moment de la génération, puis validé par Pydantic (`ContractAnalysis`, `ClauseVerdict`) |
| **Machine de test** | Intel Core i5-12400F, 16 Go de RAM, NVIDIA RTX 3060 12 Go, Windows 11 |

**Garde-fous de la sortie** (indépendants du contrat analysé) :
1. Le LLM ne peut citer que des articles effectivement retrouvés (liste imposée dans le schéma JSON).
2. Le verdict n'est pas choisi par le LLM : il est **déduit par le code** de la comparaison qu'il a écrite (`respecte` → conforme, `contredit` → non conforme, sinon à vérifier).
3. Un verdict conforme ou non conforme n'est retenu que si la règle citée figure **mot pour mot** dans un article retrouvé ; sinon la clause passe « à vérifier ».
4. Les numéros d'articles écrits dans l'explication sont contrôlés ; ceux qui n'ont pas été retrouvés sont signalés comme « non vérifiés ».

---

## 2. Tableau de Benchmark sur Échantillons Réels

Échantillons : les 4 modèles de contrats de `data/contrats/` (49 clauses au total) et 7 entrées dégradées.

| ID | Fichier / donnée source | Taille | Clauses | Latence totale | Latence / clause | Schéma Pydantic | Verdicts (C / NC / À vérifier) | Remarques |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **#01** | `cdd_modele_legalplace.pdf` | 1 645 mots | 15 | 74,0 s | 4,9 s | ✅ VALIDÉ | 7 / 0 / 8 | Modèle privé ; champs à compléter → « à vérifier » |
| **#02** | `cdd_modele_officiel.pdf` | 2 159 mots | 11 | 54,9 s | 5,0 s | ✅ VALIDÉ | 2 / 0 / 9 | Gabarit officiel très incomplet (« … ») |
| **#03** | `cdi_modele_code_travail_numerique.pdf` | 1 686 mots | 10 | 61,3 s | 6,1 s | ✅ VALIDÉ | 5 / 0 / 5 | Gabarit officiel |
| **#04** | `cdi_modele_legalplace.pdf` | 1 357 mots | 13 | 62,6 s | 4,8 s | ✅ VALIDÉ | 7 / 0 / 6 | Contient non-concurrence, confidentialité |
| **#05** | Texte collé sans « Article N » | 2 paragraphes | 2 | 8,1 s | 4,1 s | ✅ VALIDÉ | — | Découpage par paragraphes |
| **#06** | Fichier `.txt` vide | 0 octet | — | 5 ms | — | ⚠️ ERREUR GÉRÉE | — | `InvalidInputError` |
| **#07** | Texte ne contenant que des espaces | 7 caractères | — | 1 ms | — | ⚠️ ERREUR GÉRÉE | — | `InvalidInputError` |
| **#08** | Fichier `.xlsx` | — | — | 0 ms | — | ⚠️ ERREUR GÉRÉE | — | `InvalidInputError` : format non supporté |
| **#09** | PDF corrompu | 1 ko | — | 10 ms | — | ⚠️ ERREUR GÉRÉE | — | `InvalidInputError` : fichier illisible |
| **#10** | Texte de 70 000 caractères | 70 016 car. | — | 4 ms | — | ⚠️ ERREUR GÉRÉE | — | `InvalidInputError` : maximum 60 000 caractères |
| **#11** | Ollama arrêté (LLM injoignable) | 1 clause | — | 4,6 s | — | ⚠️ ERREUR GÉRÉE | — | `LLMUnavailableError` après une relance |

**Score de confiance.** Le modèle ne fournit pas de probabilité calibrée ; nous ne publions donc pas de « score de confiance » inventé. L'indicateur le plus proche que nous mesurons est la **similarité cosinus moyenne des articles cités** : 0,764 (#01), 0,768 (#02), 0,757 (#03), 0,748 (#04). Elle indique à quel point les articles invoqués sont proches de la clause, pas la justesse du verdict.

**Lecture.** Les 4 contrats sont des **gabarits** (modèles à remplir). Aucune clause n'y est déclarée « non conforme », ce qui est attendu pour des modèles rédigés par des professionnels ; la moitié des clauses sont « à vérifier » car leurs valeurs (durée, salaire, période d'essai) ne sont pas renseignées. La qualité des verdicts se mesure donc sur le jeu annoté (§5).

---

## 3. Synthèse des Métriques de Performance

| Métrique | Valeur | Objectif de la séance |
|:---|:---|:---|
| **Latence moyenne par clause** | **5,2 s** (4,8 à 6,1 s selon le contrat) | — |
| **Latence moyenne par contrat** | 63,2 s (10 à 15 clauses) | < 3 s pour une UX fluide ❌ |
| **Latence maximale observée** | 74,0 s (#01, 15 clauses) | < 5 s ❌ |
| **Taux de conformité Pydantic** | **100 %** (4 contrats, 49 clauses, + #05) | 100 % ✅ |
| **Entrées invalides gérées sans plantage** | **7 / 7** | 100 % ✅ |
| **Coût pour 1 000 requêtes** | **0 €** (LLM et embeddings exécutés en local, pas d'API payante) | — |
| **Empreinte mémoire GPU** | 10,5 Go / 12 Go pendant le benchmark (LLM 6,0 Go avec 8 192 tokens de contexte + BGE-M3) | — |
| **Ingestion du corpus** (une fois) | ~2 min 30 pour 9 738 articles sur GPU | — |

**Pourquoi la latence dépasse l'objectif.** Le LLM est appelé une fois par clause, l'une après l'autre (Ollama traite une requête à la fois sur cette machine), et chaque appel produit un raisonnement complet (règle recopiée, valeur, comparaison, explication). L'équipe a **choisi la justesse plutôt que la vitesse** : la version précédente (prompt `v2`, réponses courtes) était à 3,5 s par clause mais produisait trois fois plus de fausses non-conformités (§5). Pistes pour réduire la latence : appels parallèles (`OLLAMA_NUM_PARALLEL`), analyse affichée clause par clause dans l'interface, LLM plus rapide.

---

## 4. Bilan des Tests aux Limites (Edge Cases)

| Cas limite testé | Comportement observé | Solution / mitigation implémentée |
|:---|:---|:---|
| **Fichier vide ou texte blanc** (#06, #07) | Rejet immédiat | `InvalidInputError` levée à l'extraction, message clair ; l'API renverra 422 |
| **Format non supporté** (#08) | Rejet immédiat | Formats acceptés : PDF texte, DOCX, TXT, texte collé |
| **PDF corrompu ou illisible** (#09) | Rejet immédiat | Toute exception de lecture est convertie en `InvalidInputError` |
| **Texte > 60 000 caractères** (#10) | Rejet immédiat | Limite explicite ; protège la mémoire et la fenêtre de contexte |
| **Clause très longue** | Analysée entièrement | Clauses jusqu'à 4 000 caractères ; contexte du LLM porté à 8 192 tokens |
| **Article de loi très long** | Analysé | Au-delà de 2 500 caractères, seuls les 2 passages les plus proches de la clause sont envoyés au LLM |
| **Contrat sans numérotation « Article N »** (#05) | Analysé | Découpage de secours par paragraphes |
| **Sortie du LLM mal formée** | Impossible en pratique | JSON contraint par le schéma pendant la génération, puis validation Pydantic ; une relance en cas d'échec |
| **LLM indisponible / timeout** (#11) | Erreur gérée, pas de plantage | Timeout de 60 s par appel, une relance, puis `LLMUnavailableError` (l'API renverra 503/504) |
| **Aucun article pertinent** | Verdict « à vérifier » sans appel au LLM | Seuil de similarité 0,55 (hors sujet ≈ 0,46, clauses pertinentes 0,63 à 0,82) |
| **Article cité inventé ou règle non présente dans l'article** | Verdict rétrogradé « à vérifier » | Garde-fous 1, 3 et 4 du §1 |

---

## 5. Qualité des Verdicts sur le Jeu Annoté

Jeu de 19 clauses rédigées par l'équipe à partir de clauses-types, avec le verdict attendu et les articles attendus (`ai-service/eval/clauses_annotees.json`) : 6 conformes, 10 non conformes, 3 « à vérifier » (dont une clause de non-concurrence, régie par la jurisprudence et non par le Code). Ce jeu sert uniquement à mesurer : il n'est jamais lu par le pipeline.

| Mesure | Prompt v2 (avant) | **Prompt v3 (actuel)** |
|:---|:---:|:---:|
| Verdicts justes | 13 / 19 (68 %) | 13 / 19 (68 %) |
| **Faux « non conforme »** (clause accusée à tort) | 6 | **2** |
| Recherche : un article attendu est fourni au LLM (hit@5) | 15 / 16 | 15 / 16 |
| **Citations correctes** (verdict tranché citant un article attendu) | 10 / 16 | **14 / 15** |
| Latence moyenne par clause | 3,5 s | 4,2 s |

**Analyse.** La v3 ne change pas le taux global, mais la nature des erreurs : les accusations à tort passent de 6 à 2 et les citations deviennent presque toujours les bonnes. Les erreurs restantes de `llama3.1:8b` portent surtout sur la **comparaison de valeurs** (une période d'essai de 6 mois pour un cadre jugée conforme alors que le maximum est 4 mois, alors même que la règle est correctement recopiée) et sur le principe de faveur (3 jours de congés par mois jugés non conformes). Une clause de rupture n'est jamais rapprochée des bons articles (L1232-1, L1234-1) par la recherche.

**Recherche hybride testée.** L'ajout d'une recherche plein texte fusionnée à la recherche vectorielle a été mesuré sur les 16 clauses ayant un article attendu : vectoriel seul 15/16, fusion 13/16 à 15/16. Sans gain mesuré, elle est désactivée par défaut (`rag_keyword_weight = 0`).

---

## 6. Limites et Prochaines Étapes

1. **Tester un LLM plus grand** (`qwen2.5:14b`, compatible avec les 12 Go de la carte graphique) sur le même jeu annoté, pour corriger les erreurs de comparaison.
2. **Agrandir le jeu annoté** (objectif 30 clauses) : 19 clauses donnent une tendance, pas une mesure précise.
3. **Latence** : appels parallèles et affichage progressif des clauses dans l'interface.
4. **Persistance** : écriture des analyses dans `analyses`, `clause_analyses` et `clause_sources` avec l'API (Séance 4).

---

## 7. Reproduire les Mesures

Prérequis : `docker compose up -d`, `alembic upgrade head` (dans `backend/`), Ollama lancé avec le modèle de `LLM_MODEL_NAME`, corpus ingéré (`python -m scripts.ingest_corpus`).

```powershell
cd ai-service
python -m scripts.benchmark    # contrats de data/contrats + 7 cas limites
python -m scripts.evaluate     # 19 clauses annotées
```
