"""Benchmark du pipeline sur les contrats réels de data/contrats/ et sur des cas limites.

Pour chaque contrat : taille, nombre de clauses, latence totale et par clause, validation Pydantic,
répartition des verdicts, verdicts appuyés sur un article, similarité moyenne des articles cités.
Cas limites : fichier vide, texte blanc, format non supporté, PDF corrompu, texte trop long,
texte sans numérotation d'articles, LLM injoignable.

Résultats : console + reports/benchmark_<date>.json (repris dans docs/ai_benchmark.md).

Usage (depuis ai-service/, venv activé, base et Ollama lancés) :
    python -m scripts.benchmark
"""
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pydantic import ValidationError  # noqa: E402

from app import llm  # noqa: E402
from app.config import settings  # noqa: E402
from app.embeddings import get_model  # noqa: E402
from app.extract import InvalidInputError, extract_text  # noqa: E402
from app.pipeline import ContractAnalyzer, LLMUnavailableError  # noqa: E402
from app.report import write_report  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT.parent / "data" / "contrats"
REPORTS = ROOT / "reports"


def run_contract(analyzer: ContractAnalyzer, path: Path) -> dict:
    words = len(extract_text(path).split())
    start = time.perf_counter()
    try:
        result = analyzer.analyze(path)
    except ValidationError as exc:
        return {"file": path.name, "words": words, "pydantic": "ÉCHEC", "error": str(exc)[:200]}
    ms = int((time.perf_counter() - start) * 1000)
    n = len(result.clauses)
    cited_scores = [s.retrieval_score for c in result.clauses for s in c.sources if s.retrieval_score is not None]
    return {
        "file": path.name, "words": words, "clauses": n, "latency_ms": ms, "ms_per_clause": ms // n,
        "pydantic": "VALIDÉ",
        "conforme": sum(c.status == "conforme" for c in result.clauses),
        "non_conforme": sum(c.status == "non_conforme" for c in result.clauses),
        "a_verifier": sum(c.status == "a_verifier" for c in result.clauses),
        "sourced": sum(bool(c.sources) for c in result.clauses),
        "mean_cited_similarity": round(sum(cited_scores) / len(cited_scores), 3) if cited_scores else None,
        "unverified_mentions": sum(len(c.unverified_mentions) for c in result.clauses),
        "global_risk": result.global_risk_level,
        "report": str(write_report(result, path, REPORTS)),
    }


def run_edge_case(analyzer: ContractAnalyzer, name: str, source) -> dict:
    start = time.perf_counter()
    try:
        result = analyzer.analyze(source)
        outcome, detail = "analysé", f"{len(result.clauses)} clause(s), schéma validé"
    except InvalidInputError as exc:
        outcome, detail = "InvalidInputError (gérée)", str(exc)
    except LLMUnavailableError as exc:
        outcome, detail = "LLMUnavailableError (gérée)", str(exc)
    except Exception as exc:  # ne doit jamais arriver : signalé comme échec du benchmark
        outcome, detail = f"NON GÉRÉE : {type(exc).__name__}", str(exc)[:200]
    return {"case": name, "outcome": outcome, "detail": detail, "ms": int((time.perf_counter() - start) * 1000)}


def gpu_memory() -> str:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        return out or "inconnu"
    except Exception:
        return "inconnu"


def main() -> None:
    get_model().encode(["préchauffage"])
    llm.warm_up()
    analyzer = ContractAnalyzer()
    print(f"Benchmark | LLM={settings.llm_model_name} | prompt {llm.PROMPT_VERSION}\n")

    contracts = []
    for path in sorted(CONTRACTS.glob("*.pdf")):
        row = run_contract(analyzer, path)
        contracts.append(row)
        print(f"{row['file']:<42} {row.get('clauses', '-'):>3} clauses  {row.get('latency_ms', 0) / 1000:6.1f} s  "
              f"{row['pydantic']}  C={row.get('conforme')} NC={row.get('non_conforme')} V={row.get('a_verifier')}")
    vram = gpu_memory()

    edge = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "vide.txt").write_text("", encoding="utf-8")
        (tmp / "contrat.xlsx").write_bytes(b"PK\x03\x04 pas un contrat")
        (tmp / "corrompu.pdf").write_bytes(b"%PDF-1.4\n" + bytes(range(256)) * 4)
        edge.append(run_edge_case(analyzer, "Fichier vide (.txt)", tmp / "vide.txt"))
        edge.append(run_edge_case(analyzer, "Texte collé ne contenant que des espaces", "   \n\t  "))
        edge.append(run_edge_case(analyzer, "Format non supporté (.xlsx)", tmp / "contrat.xlsx"))
        edge.append(run_edge_case(analyzer, "PDF corrompu", tmp / "corrompu.pdf"))
        edge.append(run_edge_case(analyzer, "Texte trop long (70 000 caractères)", "Article 1 : Test\n" + "mot " * 17500))
        edge.append(run_edge_case(
            analyzer, "Texte collé sans numérotation « Article N »",
            "La salariée est engagée en qualité d'employée.\n\nLa période d'essai est fixée à huit mois, "
            "durant laquelle chacune des parties pourra rompre le contrat.",
        ))
        # LLM injoignable : on pointe le client vers un port fermé, puis on restaure.
        saved_host, saved_timeout = settings.ollama_host, settings.llm_timeout_s
        settings.ollama_host, settings.llm_timeout_s, llm._client = "http://127.0.0.1:9", 3.0, None
        edge.append(run_edge_case(
            analyzer, "LLM injoignable (Ollama arrêté)",
            "Article 1 : Période d'essai\nLa période d'essai est fixée à deux mois pour une employée.",
        ))
        settings.ollama_host, settings.llm_timeout_s, llm._client = saved_host, saved_timeout, None

    print()
    for e in edge:
        print(f"{e['case']:<45} -> {e['outcome']} ({e['ms']} ms) : {e['detail'][:90]}")

    REPORTS.mkdir(exist_ok=True)
    out = REPORTS / f"benchmark_{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({
        "date": datetime.now().isoformat(timespec="seconds"), "llm": settings.llm_model_name,
        "embedding_model": settings.embedding_model_name, "prompt_version": llm.PROMPT_VERSION,
        "num_ctx": settings.llm_num_ctx, "gpu_memory_used_total": vram,
        "contracts": contracts, "edge_cases": edge,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRésultats : {out}\nMémoire GPU (utilisée, totale) : {vram}")


if __name__ == "__main__":
    main()
