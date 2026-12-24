"""Évalue le pipeline sur le jeu de clauses annotées (eval/clauses_annotees.json).

Mesures :
  - verdicts justes (statut obtenu = statut attendu) et matrice de confusion ;
  - faux « non conforme » (le plus grave : on accuse à tort une clause) ;
  - hit@k de la recherche : un article attendu fait-il partie des articles fournis au LLM ?
  - citations correctes : pour un verdict conforme / non conforme, un article attendu est-il cité ?
  - latence moyenne par clause.

Usage (depuis ai-service/, venv activé, base et Ollama lancés) :
    python -m scripts.evaluate
    python -m scripts.evaluate --only pe_cdi_8mois dt_50h
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app import llm, pipeline  # noqa: E402
from app.config import settings  # noqa: E402
from app.embeddings import get_model  # noqa: E402
from app.segment import Clause  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "eval" / "clauses_annotees.json"
REPORTS = ROOT / "reports"
STATUSES = ["conforme", "non_conforme", "a_verifier"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="identifiants de clauses à évaluer")
    args = ap.parse_args()

    items = json.loads(DATASET.read_text(encoding="utf-8"))
    if args.only:
        items = [it for it in items if it["id"] in args.only]

    get_model().encode(["préchauffage"])
    llm.warm_up()
    print(f"Évaluation de {len(items)} clauses | LLM={settings.llm_model_name} | prompt {llm.PROMPT_VERSION}\n")

    rows = []
    total_start = time.perf_counter()
    for it in items:
        clause = Clause(clause_id=it["id"], title=it["title"], text=it["text"])
        clause.contract_type = it.get("contract_type")  # utilisé si le pipeline sait en tirer parti
        start = time.perf_counter()
        verdict = pipeline.judge_clauses([clause])[0]
        ms = int((time.perf_counter() - start) * 1000)

        expected = set(it["expected_articles"])
        retrieved = [s.article_ref for s in verdict.retrieved_articles]
        cited = [s.article_ref for s in verdict.sources]
        row = {
            "id": it["id"], "expected": it["expected_status"], "got": verdict.status,
            "ok": verdict.status == it["expected_status"],
            "hit": (bool(expected & set(retrieved)) if expected else None),
            "cite_ok": (bool(expected & set(cited)) if expected and verdict.status != "a_verifier" else None),
            "retrieved": retrieved, "cited": cited, "ms": ms,
            "explanation": verdict.explanation, "note": it["note"],
        }
        rows.append(row)
        mark = "OK  " if row["ok"] else "FAUX"
        print(f"[{mark}] {it['id']:<26} attendu={it['expected_status']:<13} obtenu={verdict.status:<13} "
              f"recherche={'oui' if row['hit'] else ('-' if row['hit'] is None else 'NON')}  cités={cited or '-'}  {ms} ms")

    n = len(rows)
    acc = sum(r["ok"] for r in rows)
    false_nc = [r for r in rows if r["got"] == "non_conforme" and r["expected"] != "non_conforme"]
    hits = [r["hit"] for r in rows if r["hit"] is not None]
    cites = [r["cite_ok"] for r in rows if r["cite_ok"] is not None]
    avg_ms = sum(r["ms"] for r in rows) // max(n, 1)
    summary = {
        "verdicts justes": f"{acc}/{n} ({100 * acc / n:.0f} %)",
        "faux non conformes": f"{len(false_nc)}",
        "hit@k recherche": f"{sum(hits)}/{len(hits)}" if hits else "-",
        "citations correctes": f"{sum(cites)}/{len(cites)}" if cites else "-",
        "latence moyenne par clause": f"{avg_ms} ms",
        "durée totale": f"{time.perf_counter() - total_start:.0f} s",
    }
    print("\n" + "\n".join(f"{k:<28}: {v}" for k, v in summary.items()))

    # Rapport Markdown
    now = datetime.now()
    model = settings.llm_model_name.replace(":", "-").replace("/", "-")
    path = REPORTS / f"eval_{model}_prompt-{llm.PROMPT_VERSION}_{now:%Y%m%d-%H%M%S}.md"
    REPORTS.mkdir(exist_ok=True)
    lines = [
        f"# 🧪 Évaluation — {settings.llm_model_name} · prompt {llm.PROMPT_VERSION}",
        "", f"*{now:%d/%m/%Y %H:%M} · {n} clauses annotées (`eval/clauses_annotees.json`)*", "",
        "## Synthèse", "", "| Mesure | Valeur |", "|:---|:---|",
        *[f"| {k} | {v} |" for k, v in summary.items()],
        "", "## Matrice de confusion (lignes : attendu, colonnes : obtenu)", "",
        "| attendu \\ obtenu | " + " | ".join(STATUSES) + " |", "|:---|" + ":---:|" * len(STATUSES),
    ]
    for e in STATUSES:
        lines.append(f"| **{e}** | " + " | ".join(str(sum(r['expected'] == e and r['got'] == g for r in rows)) for g in STATUSES) + " |")
    lines += ["", "## Détail", "", "| | Clause | Attendu | Obtenu | Recherche | Cités | ms |", "|:---:|:---|:---|:---|:---:|:---|---:|"]
    for r in rows:
        hit = "✅" if r["hit"] else ("—" if r["hit"] is None else "❌")
        lines.append(f"| {'✅' if r['ok'] else '❌'} | `{r['id']}` | {r['expected']} | {r['got']} | {hit} | "
                     f"{', '.join(r['cited']) or '—'} | {r['ms']} |")
    lines += ["", "## Explications du modèle", ""]
    for r in rows:
        lines += [f"**{'✅' if r['ok'] else '❌'} `{r['id']}`** — attendu *{r['expected']}* ({r['note']}), obtenu *{r['got']}*",
                  "", f"> {r['explanation']}", "", f"Articles fournis au LLM : {', '.join(r['retrieved']) or '—'}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nRapport : {path}")


if __name__ == "__main__":
    main()
