"""Retrieval hybride : articles du Code du travail les plus pertinents pour une clause.

1. Recherche vectorielle (pgvector, similarité cosinus sur les embeddings BGE-M3).
2. Recherche plein texte PostgreSQL (dictionnaire français), optionnelle (rag_keyword_weight).
3. Fusion des deux classements (Reciprocal Rank Fusion), puis on garde les k meilleurs.
4. Article long : on n'envoie au LLM que ses passages les plus proches de la clause.

Aucune règle propre au corpus ou aux contrats : uniquement des méthodes génériques de recherche.
"""
import re
from dataclasses import dataclass

from sqlalchemy import text

from app.config import settings
from app.db import engine
from app.embeddings import embed

VECTOR_SEARCH = text(
    """
    SELECT article_ref, content, section_title, 1 - (embedding <=> CAST(:q AS vector)) AS score
    FROM legal_articles
    WHERE legal_status = 'en_vigueur' AND embedding IS NOT NULL
    ORDER BY embedding <=> CAST(:q AS vector)
    LIMIT :k
    """
)

KEYWORD_SEARCH = text(
    """
    SELECT article_ref, content, section_title, 1 - (embedding <=> CAST(:q AS vector)) AS score
    FROM legal_articles
    WHERE legal_status = 'en_vigueur' AND embedding IS NOT NULL
      AND to_tsvector('french', content) @@ to_tsquery('french', :terms)
      AND 1 - (embedding <=> CAST(:q AS vector)) >= :min_score
    -- normalisation 1 : le score est divisé par la longueur du texte (les longues annexes ne dominent plus)
    ORDER BY ts_rank_cd(to_tsvector('french', content), to_tsquery('french', :terms), 1) DESC
    LIMIT :k
    """
)

RRF_K = 60  # constante usuelle de la Reciprocal Rank Fusion
WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]{4,}")


@dataclass
class Passage:
    article_ref: str
    content: str          # texte intégral de l'article
    score: float          # similarité cosinus clause / article (0 à 1)
    section: str = ""
    text_for_llm: str = ""  # texte complet, ou passages les plus pertinents si l'article est long


def _keyword_terms(query: str, max_terms: int = 30) -> str | None:
    """Mots de la clause (4 lettres et plus) combinés en OU pour to_tsquery ; le classement ts_rank
    favorise ensuite les articles qui en contiennent le plus."""
    words: list[str] = []
    for w in WORD_RE.findall(query.lower()):
        if w not in words:
            words.append(w)
    return " | ".join(words[:max_terms]) or None


def _literal(vector: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vector) + "]"


def _split_passages(content: str, size: int = 900) -> list[str]:
    """Découpe un article long en blocs d'environ `size` caractères, sur des fins de phrase."""
    sentences = re.split(r"(?<=[.;:])\s+", content)
    blocks, current = [], ""
    for s in sentences:
        if current and len(current) + len(s) > size:
            blocks.append(current.strip())
            current = ""
        current += s + " "
    if current.strip():
        blocks.append(current.strip())
    return blocks


def _focus_long_articles(query_vector: list[float], passages: list[Passage]) -> None:
    """Remplit text_for_llm : texte complet si court, sinon les 2 blocs les plus proches de la clause
    (dans l'ordre de l'article), pour que la règle utile ne soit pas coupée."""
    for p in passages:
        if len(p.content) <= settings.article_max_chars:
            p.text_for_llm = p.content
            continue
        blocks = _split_passages(p.content)
        vectors = embed(blocks)
        sims = [sum(a * b for a, b in zip(v, query_vector)) for v in vectors]
        best = sorted(sorted(range(len(blocks)), key=lambda i: sims[i], reverse=True)[:2])
        p.text_for_llm = " […] ".join(blocks[i] for i in best)


def retrieve_batch(queries: list[str], k: int) -> list[list[Passage]]:
    """Pour chaque clause : candidats vectoriels + candidats plein texte, fusion RRF, k meilleurs."""
    vectors = embed(queries)
    results: list[list[Passage]] = []
    with engine.connect() as conn:
        for query, v in zip(queries, vectors):
            q = _literal(v)
            ranked: dict[str, float] = {}
            found: dict[str, Passage] = {}

            lists = [conn.execute(VECTOR_SEARCH, {"q": q, "k": settings.rag_candidates}).all()]
            weights = [1.0]
            terms = _keyword_terms(query) if settings.rag_keyword_weight > 0 else None
            if terms:
                weights.append(settings.rag_keyword_weight)
                lists.append(conn.execute(KEYWORD_SEARCH, {
                    "q": q, "terms": terms, "k": settings.rag_candidates,
                    "min_score": settings.min_retrieval_score,  # mot-clé ET un minimum de proximité de sens
                }).all())

            for rows, weight in zip(lists, weights):
                for rank, r in enumerate(rows, start=1):
                    ranked[r.article_ref] = ranked.get(r.article_ref, 0.0) + weight / (RRF_K + rank)
                    found.setdefault(r.article_ref, Passage(r.article_ref, r.content, float(r.score), r.section_title or ""))

            best = sorted(ranked, key=ranked.get, reverse=True)[:k]
            passages = [found[ref] for ref in best]
            _focus_long_articles(v, passages)
            results.append(passages)
    return results
