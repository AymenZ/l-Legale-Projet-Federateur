"""Découpage, validation du texte et garde-fous anti-hallucination du pipeline (LLM simulé)."""
import pytest
from pydantic import ValidationError

from app.extract import MAX_CHARS, InvalidInputError, extract_text, validate_text
from app.pipeline import ContractAnalyzer, LLMUnavailableError
from app.schemas import ClauseVerdict
from app.segment import segment
from tests.conftest import RULE, llm_answer, passage

CLAUSE = "Chaque partie peut rompre le contrat en respectant un préavis de dix jours."
CONTRACT = f"Article 1 : Préavis\n{CLAUSE}\nFait à Paris, le 1er janvier 2026"


def _verdict(text: str = CONTRACT) -> ClauseVerdict:
    return ContractAnalyzer().analyze_text(text).clauses[0]


# --------------------------------------------------------------------------- texte et découpage
def test_segment_by_article_ignores_signature():
    clauses = segment(f"Préambule\nArticle 1 : Préavis\n{CLAUSE}\nArticle 2 bis - Lieu\n{CLAUSE}\nFait à Lyon, signature")
    assert [(c.clause_id, c.title) for c in clauses] == [("c1", "Article 1 : Préavis"), ("c2", "Article 2 bis : Lieu")]
    assert all(c.text == CLAUSE for c in clauses)


def test_segment_without_articles_uses_paragraphs():
    assert [c.text for c in segment(f"{CLAUSE}\n\ntrop court\n\n{CLAUSE}")] == [CLAUSE, CLAUSE]


def test_text_is_cleaned_and_validated():
    assert validate_text("  un\xa0 texte \n\n\n\n propre ") == "un texte \n\n propre"
    for bad in ("   ", "x" * (MAX_CHARS + 1)):
        with pytest.raises(InvalidInputError):
            validate_text(bad)


def test_unsupported_or_corrupted_files_are_rejected(tmp_path):
    for name in ("contrat.exe", "contrat.pdf", "contrat.docx"):
        path = tmp_path / name
        path.write_bytes(b"contenu invalide")
        with pytest.raises(InvalidInputError):
            extract_text(path)


# --------------------------------------------------------------------------- verdicts
@pytest.mark.parametrize(("comparison", "status", "risk"), [
    ("contredit", "non_conforme", "eleve"), ("respecte", "conforme", "faible"),
    ("non_precise", "a_verifier", "eleve"), ("aucune_regle", "a_verifier", "eleve"),
])
def test_verdict_is_deduced_from_the_comparison(fake_models, comparison, status, risk):
    fake_models.answer = llm_answer(comparaison=comparison)
    verdict = _verdict()
    assert (verdict.status, verdict.risk_level) == (status, risk)
    assert (verdict.suggested_correction is not None) == (status == "non_conforme")


def test_verdict_cites_the_retrieved_article(fake_models):
    source = _verdict().sources[0]
    assert (source.article_ref, source.extract, source.retrieval_score) == ("L1234-1", RULE, 0.8)


def test_invented_quote_is_downgraded(fake_models):
    fake_models.answer = llm_answer(citation_regle="Le préavis est toujours de six mois pour tous les salariés.")
    verdict = _verdict()
    assert verdict.status == "a_verifier" and verdict.sources == []
    assert "mot pour mot" in verdict.explanation


def test_invented_article_is_never_a_source(fake_models):
    fake_models.answer = llm_answer(articles_applicables=["L9999-9"], explanation="Voir l'article L. 9999-9.")
    verdict = _verdict()
    assert verdict.status == "a_verifier" and verdict.sources == []
    assert verdict.unverified_mentions == ["L9999-9"]


def test_irrelevant_articles_skip_the_llm(fake_models):
    fake_models.passages = [passage(score=0.2)]
    assert _verdict().status == "a_verifier"
    assert fake_models.llm_calls == 0


def test_llm_failure_is_retried_then_reported(fake_models):
    fake_models.answer = TimeoutError("Ollama ne répond pas")
    with pytest.raises(LLMUnavailableError):
        _verdict()
    assert fake_models.llm_calls == 2


def test_global_risk_and_professional_advice(fake_models):
    result = ContractAnalyzer().analyze_text(CONTRACT)
    assert result.global_risk_level == "eleve" and result.needs_professional is True
    fake_models.answer = llm_answer(comparaison="respecte")
    result = ContractAnalyzer().analyze_text(CONTRACT)
    assert result.global_risk_level == "faible" and result.needs_professional is False


def test_schema_refuses_a_verdict_without_source():
    with pytest.raises(ValidationError):
        ClauseVerdict(clause_id="c1", text_extract=CLAUSE, category="rupture", status="conforme",
                      risk_level="faible", explanation="Sans aucune source.")
