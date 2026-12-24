"""Pipeline d'analyse d'un contrat : extraction, clauses, retrieval, verdict LLM, validation."""
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import llm
from app.config import settings
from app.embeddings import EMBEDDING_MODEL_NAME
from app.extract import InvalidInputError, extract_text, validate_text
from app.retrieval import Passage, retrieve_batch
from app.schemas import ClauseVerdict, ContractAnalysis, Source
from app.segment import Clause, guess_category, segment

RISK_ORDER = {"faible": 0, "moyen": 1, "eleve": 2}


class LLMUnavailableError(RuntimeError):
    """Le LLM ne répond pas (Ollama arrêté, timeout...)."""


def _norm_ref(ref: str) -> str:
    """« Article L. 1221-2 » -> « L1221-2 »."""
    ref = re.sub(r"^(art(icle)?\.?\s*)", "", ref.strip(), flags=re.IGNORECASE)
    return re.sub(r"[\s.]", "", ref).upper()


# Références d'articles écrites dans un texte libre : L1221-2, L. 1221-2, R3261-15, D1242-7, L1242-8-2...
REF_RE = re.compile(r"\b([LRD])\s*\.?\s*(\d{3,4}(?:-\d+){1,3})\b")


def _mentioned_refs(*texts: str | None) -> list[str]:
    """Références d'articles nommées dans l'explication ou la correction (normalisées, sans doublon)."""
    found: list[str] = []
    for t in texts:
        for letter, num in REF_RE.findall(t or ""):
            ref = f"{letter}{num}"
            if ref not in found:
                found.append(ref)
    return found


def _to_source(p: Passage, extract: str | None = None) -> Source:
    return Source(
        article_ref=p.article_ref,
        extract=extract or (p.text_for_llm or p.content)[:400],
        retrieval_score=max(0.0, min(1.0, p.score)),
    )


def _norm_text(t: str) -> str:
    """Texte comparable : minuscules, sans accents ni ponctuation, espaces uniques."""
    t = unicodedata.normalize("NFKD", t.lower().replace("’", "'"))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _quote_in(quote: str, content: str) -> bool:
    """La règle citée figure-t-elle mot pour mot dans l'article ? Les coupures « … » sont admises :
    chaque morceau d'au moins 15 caractères doit s'y trouver."""
    parts = [_norm_text(x) for x in re.split(r"\[?(?:…|\.\.\.)\]?", quote or "")]
    parts = [x for x in parts if len(x) >= 15]
    body = _norm_text(content)
    return bool(parts) and all(x in body for x in parts)


STATUS_FROM_COMPARISON = {
    "respecte": "conforme", "contredit": "non_conforme",
    "non_precise": "a_verifier", "aucune_regle": "a_verifier",
}


def _full_sentences(text: str | None) -> str | None:
    """Si le texte a été coupé par la limite de longueur, on le termine à la dernière phrase complète."""
    if not text:
        return text
    text = text.strip()
    if text.endswith((".", "!", "?", "»", ")")):
        return text
    cut = max(text.rfind(". "), text.rfind("! "), text.rfind("? "))
    return text[: cut + 1] if cut > 0 else text + "…"


def _a_verifier(clause: Clause, reason: str, retrieved: list[Source] | None = None,
                unverified: list[str] | None = None, risk: str = "moyen", reasoning: dict | None = None) -> ClauseVerdict:
    return ClauseVerdict(
        clause_id=clause.clause_id, title=clause.title or None, text_extract=clause.text, category=guess_category(clause),
        status="a_verifier", risk_level=risk, explanation=reason, sources=[],
        retrieved_articles=retrieved or [], unverified_mentions=unverified or [], **(reasoning or {}),
    )


def _judge(clause: Clause, passages: list[Passage], mode: str) -> tuple[ClauseVerdict, bool]:
    """Retourne (verdict, llm_en_panne).

    Le LLM remplit une grille (articles applicables, règle recopiée, valeur de la clause, comparaison)
    puis explique. Le verdict est DÉDUIT de la comparaison par le code. Garde-fous :
      1. le schéma JSON n'autorise que des références récupérées (enum) ;
      2. articles nommés dans l'explication : récupérés -> ajoutés aux sources, sinon signalés ;
      3. respecte / contredit exigent une règle citée qui figure MOT POUR MOT dans un article récupéré,
         sinon le verdict devient « à vérifier » (l'avis du modèle est conservé).
    """
    retrieved = [_to_source(p) for p in passages]
    if not passages or max(p.score for p in passages) < settings.min_retrieval_score:
        return _a_verifier(clause, "Aucun article du Code du travail suffisamment proche : à vérifier.", retrieved), False

    by_ref = {_norm_ref(p.article_ref): p for p in passages}
    out = None
    for attempt in (1, 2):  # une seule relance, et seulement si l'appel lui-même échoue
        try:
            out = llm.judge_clause(clause.title, clause.text, passages, mode)
            break
        except Exception as exc:  # Ollama arrêté, timeout, JSON invalide...
            if attempt == 2:
                return _a_verifier(
                    clause, f"Analyse automatique indisponible ({type(exc).__name__}) : à vérifier.", retrieved
                ), True

    reasoning = {"rule_quote": out.citation_regle or None, "clause_value": out.valeur_clause or None,
                 "comparison": out.comparaison}
    explanation = _full_sentences(out.explanation)

    applicable: list[Passage] = []
    for ref in out.articles_applicables:  # garde-fou 1
        p = by_ref.get(_norm_ref(ref))
        if p is not None and p not in applicable:
            applicable.append(p)
    mentions = _mentioned_refs(out.explanation, out.suggested_correction)  # garde-fou 2
    for ref in mentions:
        p = by_ref.get(ref)
        if p is not None and p not in applicable:
            applicable.append(p)
    unverified = [ref for ref in mentions if ref not in by_ref]

    status = STATUS_FROM_COMPARISON[out.comparaison]
    quoted_in: Passage | None = None
    if status != "a_verifier":  # garde-fou 3
        candidates = applicable + [p for p in passages if p not in applicable]
        quoted_in = next((p for p in candidates if _quote_in(out.citation_regle, p.content)), None)
        if not applicable or quoted_in is None:
            why = ("aucun article applicable n'a été identifié" if not applicable
                   else "la règle citée par le modèle ne figure pas mot pour mot dans les articles")
            label = "conforme" if status == "conforme" else "non conforme"
            return _a_verifier(
                clause, f"Verdict « {label} » non retenu : {why}. À vérifier. Avis du modèle : {explanation}",
                retrieved, unverified, reasoning=reasoning,
            ), False
        if quoted_in not in applicable:
            applicable.insert(0, quoted_in)

    # Niveau de risque cohérent avec le verdict
    risk = out.risk_level
    if status == "conforme":
        risk = "faible"
    elif status == "non_conforme" and risk == "faible":
        risk = "moyen"

    sources = [_to_source(p, out.citation_regle if p is quoted_in else None) for p in applicable]
    verdict = ClauseVerdict(
        clause_id=clause.clause_id, title=clause.title or None, text_extract=clause.text, category=guess_category(clause),
        status=status, risk_level=risk, explanation=explanation,
        suggested_correction=_full_sentences(out.suggested_correction) if status == "non_conforme" else None,
        sources=sources, retrieved_articles=retrieved, unverified_mentions=unverified, **reasoning,
    )
    return verdict, False


def judge_clauses(clauses: list[Clause], mode: str = "client") -> list[ClauseVerdict]:
    """Recherche + verdict pour une liste de clauses. Lève LLMUnavailableError si le LLM ne répond jamais."""
    k = settings.rag_top_k + (2 if mode == "pro" else 0)
    passages = retrieve_batch([f"{c.title}\n{c.text}" for c in clauses], k)
    with ThreadPoolExecutor(max_workers=settings.llm_parallel) as pool:
        results = list(pool.map(lambda cp: _judge(cp[0], cp[1], mode), zip(clauses, passages)))
    if all(down for _, down in results):
        raise LLMUnavailableError("Le LLM ne répond pas : vérifier qu'Ollama est lancé.")
    return [v for v, _ in results]


class ContractAnalyzer:
    """Moteur d'analyse (sera encapsulé dans AIService pour l'API en séance 4)."""

    def analyze(self, source: str | Path, mode: str = "client", max_clauses: int | None = None) -> ContractAnalysis:
        """`source` : chemin d'un fichier (PDF, DOCX, TXT) ou texte collé."""
        return self._run(extract_text(source), mode, max_clauses)

    def analyze_text(self, text: str, mode: str = "client", max_clauses: int | None = None) -> ContractAnalysis:
        """Texte déjà extrait (cas de l'API : le backend envoie le texte du contrat)."""
        return self._run(validate_text(text), mode, max_clauses)

    def _run(self, text: str, mode: str, max_clauses: int | None) -> ContractAnalysis:
        start = time.perf_counter()
        clauses = segment(text)
        if not clauses:
            raise InvalidInputError("Aucune clause détectée dans le contrat.")
        if max_clauses:
            clauses = clauses[:max_clauses]

        verdicts = judge_clauses(clauses, mode)

        flagged = [RISK_ORDER[v.risk_level] for v in verdicts if v.status != "conforme"]
        global_risk = {0: "faible", 1: "moyen", 2: "eleve"}[max(flagged, default=0)]
        return ContractAnalysis(
            mode=mode, global_risk_level=global_risk, needs_professional=global_risk == "eleve",
            clauses=verdicts, latency_ms=int((time.perf_counter() - start) * 1000),
            llm_model=settings.llm_model_name, embedding_model=EMBEDDING_MODEL_NAME,
            prompt_version=llm.PROMPT_VERSION,
        )
