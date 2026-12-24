#!/usr/bin/env python3
"""
Preuve de concept autonome de la brique IA d'I-Légale.

Pipeline : extraction du texte -> segmentation en clauses -> retrieval pgvector (Code du travail)
           -> verdict du LLM (Ollama) -> validation Pydantic + citations vérifiées.

Prérequis : `docker compose up -d`, `alembic upgrade head`, corpus ingéré
(`python -m scripts.ingest_corpus`) et Ollama lancé avec le modèle de .env (LLM_MODEL_NAME).

Usage (depuis ai-service/, venv activé) :
    python poc_inference.py                         # démo : cas nominal puis cas limite
    python poc_inference.py ../data/contrats/x.pdf  # un fichier précis
    python poc_inference.py --json                  # affiche aussi le JSON complet
    Chaque analyse réussie est enregistrée en Markdown dans ai-service/reports/ (--no-report pour désactiver).
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pydantic import ValidationError  # noqa: E402

from app.extract import InvalidInputError  # noqa: E402
from app.pipeline import ContractAnalyzer, LLMUnavailableError  # noqa: E402
from app.report import write_report  # noqa: E402

DEFAULT_SAMPLE = Path(__file__).resolve().parents[1] / "data" / "contrats" / "cdi_modele_code_travail_numerique.pdf"
ICON = {"conforme": "OK ", "non_conforme": "NON", "a_verifier": "?  "}
LATENCY_BUDGET_MS = 5000
REPORTS_DIR = Path(__file__).resolve().parent / "reports"


def show(result, as_json: bool) -> None:
    print(f"[OK] Schéma Pydantic : VALIDÉ ({len(result.clauses)} clauses)")
    print(f"[OK] Risque global   : {result.global_risk_level} | avocat conseillé : {result.needs_professional}")
    print(f"[OK] Modèles         : LLM={result.llm_model} | embeddings={result.embedding_model}")
    for c in result.clauses:
        refs = ", ".join(s.article_ref for s in c.sources) or "-"
        print(f"  [{ICON[c.status]}] {c.clause_id:<4} {c.category:<22} risque={c.risk_level:<6} sources={refs}")
        if c.comparison:
            print(f"        règle : {c.rule_quote or '-'}")
            print(f"        clause : {c.clause_value or '-'}  ->  {c.comparison}")
        print(f"        {c.explanation}")
        if c.unverified_mentions:
            print(f"        /!\\ articles mentionnés non vérifiés : {', '.join(c.unverified_mentions)}")
    flag = "OK" if result.latency_ms <= LATENCY_BUDGET_MS else "TROP LENT"
    print(f"[{flag}] Latence        : {result.latency_ms} ms (budget {LATENCY_BUDGET_MS} ms)")
    if as_json:
        print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))


def run(analyzer: ContractAnalyzer, source, mode: str, max_clauses, as_json: bool, report: bool = True) -> bool:
    try:
        result = analyzer.analyze(source, mode=mode, max_clauses=max_clauses)
    except InvalidInputError as exc:
        print(f"[ERREUR GÉRÉE] Entrée invalide : {exc}")
        return False
    except LLMUnavailableError as exc:
        print(f"[ERREUR GÉRÉE] {exc}")
        return False
    except ValidationError as exc:
        print(f"[ERREUR GÉRÉE] Sortie non conforme au schéma : {exc}")
        return False
    show(result, as_json)
    if report:
        print(f"[OK] Rapport        : {write_report(result, source, REPORTS_DIR)}")
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="contrats à analyser (PDF, DOCX, TXT)")
    ap.add_argument("--mode", choices=["client", "pro"], default="client")
    ap.add_argument("--max-clauses", type=int, default=None, help="n'analyser que les n premières clauses")
    ap.add_argument("--json", action="store_true", help="affiche aussi le JSON complet")
    ap.add_argument("--no-report", action="store_true", help="ne pas écrire de rapport Markdown dans reports/")
    args = ap.parse_args()

    print("=" * 72)
    print("  I-LÉGALE : PoC D'INFÉRENCE IA")
    print("=" * 72)

    t0 = time.perf_counter()
    analyzer = ContractAnalyzer()
    from app.embeddings import get_model  # chargements uniques, hors mesure de latence
    from app.llm import warm_up

    get_model().encode(["préchauffage"])  # le tout premier calcul GPU est lent
    try:
        warm_up()
    except Exception as exc:
        print(f"[ERREUR GÉRÉE] Ollama injoignable au démarrage : {type(exc).__name__}. Lancer Ollama puis réessayer.")
        return
    print(f"[INIT] Modèles chargés en {time.perf_counter() - t0:.1f} s (hors latence d'inférence)")

    if args.files:
        for f in args.files:
            print(f"\n--- Analyse de {f} ---")
            run(analyzer, Path(f), args.mode, args.max_clauses, args.json, not args.no_report)
        return

    print(f"\n--- [TEST 1] Cas nominal : {DEFAULT_SAMPLE.name} ---")
    run(analyzer, DEFAULT_SAMPLE, args.mode, args.max_clauses, args.json, not args.no_report)

    print("\n--- [TEST 2] Cas limite : fichier vide ---")
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "contrat_vide.txt"
        empty.write_text("   \n", encoding="utf-8")
        ok = run(analyzer, empty, args.mode, args.max_clauses, False, report=False)
    print("[OK] Cas limite intercepté, le script continue." if not ok else "[ERREUR] Le cas limite aurait dû échouer.")


if __name__ == "__main__":
    main()
