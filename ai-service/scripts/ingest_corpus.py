"""Ingère le Code du travail (data/corpus/code_travail.parquet) dans legal_articles.

Règles : seuls les articles en vigueur aujourd'hui sont conservés (dateDebut <= maintenant < dateFin),
sans doublon de numéro. Les embeddings sont calculés avec BGE-M3. Le script est rejouable (upsert).

Usage (depuis ai-service/, venv activé, base démarrée, migrations du backend appliquées) :
    python -m scripts.ingest_corpus            # tout le corpus
    python -m scripts.ingest_corpus --limit 200
"""
import argparse
import html
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq
from sqlalchemy import text

from app.embeddings import EMBEDDING_MODEL_NAME, embed
from app.config import ROOT_DIR
from app.db import engine

PARQUET = ROOT_DIR / "data" / "corpus" / "code_travail.parquet"
COLUMNS = ["num", "texte", "dateDebut", "dateFin", "fullSectionsTitre"]

UPSERT = text(
    """
    INSERT INTO legal_articles
        (article_ref, code_name, section_title, content, legal_status, valid_from, embedding)
    VALUES
        (:article_ref, 'Code du travail', :section_title, :content, 'en_vigueur', :valid_from,
         CAST(:embedding AS vector))
    ON CONFLICT (article_ref) DO UPDATE SET
        section_title = EXCLUDED.section_title, content = EXCLUDED.content,
        legal_status = EXCLUDED.legal_status, valid_from = EXCLUDED.valid_from,
        embedding = EXCLUDED.embedding
    """
)


def clean_section(raw: str | None, limit: int = 255) -> str:
    """Chemin de section lisible, tenant dans `limit` caractères. On garde la FIN du chemin, qui contient
    les niveaux les plus précis (« … > Chapitre Ier : … > Section 4 : Période d'essai »)."""
    path = re.sub(r"\s+", " ", html.unescape(raw or "")).strip().rstrip(".")
    levels = [lvl.strip() for lvl in path.split(" > ") if lvl.strip()]
    kept: list[str] = []
    for lvl in reversed(levels):
        if len(" > ".join([lvl, *kept])) + 4 > limit:
            break
        kept.insert(0, lvl)
    return ("… > " if len(kept) < len(levels) else "") + " > ".join(kept)


def load_articles(limit: int | None) -> list[dict]:
    now_ms = int(time.time() * 1000)
    seen: set[str] = set()
    articles = []
    for r in pq.read_table(PARQUET, columns=COLUMNS).to_pylist():
        num = (r["num"] or "").strip()
        body = (r["texte"] or "").strip()
        if not num or not body or num in seen:
            continue
        if not (r["dateDebut"] <= now_ms < r["dateFin"]):
            continue  # abrogé ou pas encore en vigueur
        seen.add(num)
        articles.append(
            {
                "article_ref": num,
                "section_title": clean_section(r["fullSectionsTitre"]),
                "content": body,
                "valid_from": datetime.fromtimestamp(r["dateDebut"] / 1000, tz=timezone.utc).date(),
            }
        )
        if limit and len(articles) >= limit:
            break
    return articles


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="n'ingérer que les n premiers articles")
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    articles = load_articles(args.limit)
    print(f"{len(articles)} articles en vigueur à ingérer (modèle : {EMBEDDING_MODEL_NAME})")
    start = time.perf_counter()
    for i in range(0, len(articles), args.batch):
        chunk = articles[i : i + args.batch]
        # Le titre de section aide le retrieval : il situe l'article dans le Code.
        texts = [f"{a['section_title']}\n{a['article_ref']} : {a['content']}" for a in chunk]
        vectors = embed(texts)
        rows = [
            {**a, "embedding": "[" + ",".join(f"{x:.6f}" for x in v) + "]"}
            for a, v in zip(chunk, vectors)
        ]
        with engine.begin() as conn:
            conn.execute(UPSERT, rows)
        done = min(i + args.batch, len(articles))
        print(f"  {done}/{len(articles)}  ({time.perf_counter() - start:.0f} s)", flush=True)
    print("Terminé.")


if __name__ == "__main__":
    main()
