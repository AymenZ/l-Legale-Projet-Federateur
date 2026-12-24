"""Tests du service IA sans modèle, sans GPU et sans base : la recherche et le LLM sont simulés.
PyTorch et sentence-transformers ne sont pas nécessaires (ils ne sont importés qu'au chargement du modèle)."""
import os
import secrets

# AVANT tout import de l'application : valeurs jetables, aucun secret dans le dépôt.
os.environ["ENVIRONMENT"] = "test"
os.environ["AI_SERVICE_TOKEN"] = secrets.token_urlsafe(32)
os.environ.setdefault("POSTGRES_PASSWORD", "inutilise")  # exigé par la configuration, jamais utilisé ici

import pytest  # noqa: E402

from app import llm, pipeline  # noqa: E402
from app.retrieval import Passage  # noqa: E402
from app.schemas import LLMClauseOutput  # noqa: E402

RULE = "La durée du préavis ne peut être inférieure à trente jours calendaires."


def passage(ref: str = "L1234-1", content: str = RULE, score: float = 0.8) -> Passage:
    return Passage(ref, content, score, text_for_llm=content)


def llm_answer(**changes) -> LLMClauseOutput:
    return LLMClauseOutput(**{
        "articles_applicables": ["L1234-1"], "citation_regle": RULE, "valeur_clause": "dix jours",
        "comparaison": "contredit", "risk_level": "eleve", "explanation": "Le préavis est trop court.",
        "suggested_correction": "Porter le préavis à trente jours.", **changes,
    })


@pytest.fixture
def fake_models(monkeypatch):
    """Remplace la recherche d'articles et le LLM. `answer` peut être une réponse ou une exception."""
    class Fake:
        passages = [passage()]
        answer = llm_answer()
        llm_calls = 0

        def retrieve(self, queries, k):
            return [self.passages for _ in queries]

        def judge(self, title, text, passages, mode):
            self.llm_calls += 1
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer

    fake = Fake()
    monkeypatch.setattr(pipeline, "retrieve_batch", fake.retrieve)
    monkeypatch.setattr(llm, "judge_clause", fake.judge)
    return fake
