# Service IA (RAG) — I-Légale

Analyse un contrat de travail clause par clause à partir du Code du travail.
Le code est séparé du backend : le backend l'appellera en séance 4 (classe `AIService`).

| Fichier | Rôle |
|---|---|
| `app/extract.py` | Texte d'un PDF, DOCX ou texte collé (`InvalidInputError` si vide ou illisible) |
| `app/segment.py` | Découpage du contrat en clauses (`Article N : ...`) |
| `app/embeddings.py` | Modèle BGE-M3 (vecteurs de 1024 dimensions) |
| `app/retrieval.py` | Recherche des articles les plus proches dans pgvector |
| `app/llm.py` | Appel d'Ollama, sortie JSON contrainte |
| `app/schemas.py` | Schémas Pydantic de la sortie |
| `app/pipeline.py` | Enchaînement complet et vérification des citations |
| `scripts/ingest_corpus.py` | Chargement du Code du travail dans `legal_articles` (une fois) |
| `app/report.py` | Rapport Markdown de chaque analyse (dans `reports/`) |
| `scripts/evaluate.py` | Évaluation sur le jeu annoté `eval/clauses_annotees.json` (verdicts, hit@k, citations, latence) |
| `poc_inference.py` | Démo de la séance 3 |

## Lancer

Prérequis : base démarrée (`docker compose up -d`) et migrations appliquées (depuis `backend/` : `alembic upgrade head`),
Ollama lancé avec le modèle de `.env` (`ollama pull llama3.1:8b`).

```powershell
cd ai-service
python -m venv .venv
..