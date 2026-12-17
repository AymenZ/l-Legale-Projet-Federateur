"""Rapport Markdown lisible d'une analyse de contrat (un fichier par analyse)."""
from datetime import datetime
from pathlib import Path

from app.schemas import ContractAnalysis

STATUS = {"conforme": "✅ Conforme", "non_conforme": "❌ Non conforme", "a_verifier": "⚠️ À vérifier"}
RISK = {"faible": "🟢 Faible", "moyen": "🟡 Moyen", "eleve": "🔴 Élevé"}
CATEGORY = {
    "objet_fonctions": "Objet et fonctions", "lieu_travail": "Lieu de travail", "duree_contrat": "Durée du contrat",
    "periode_essai": "Période d'essai", "duree_travail": "Durée du travail", "remuneration": "Rémunération",
    "conges_payes": "Congés payés", "protection_sociale": "Protection sociale",
    "convention_collective": "Convention collective", "rupture": "Rupture", "non_concurrence": "Non-concurrence",
    "mobilite": "Mobilité", "confidentialite": "Confidentialité", "autre": "Autre",
}
COMPARISON = {
    "respecte": "✅ la clause respecte la règle", "contredit": "❌ la clause contredit la règle",
    "non_precise": "⚠️ la clause ne précise pas l'information", "aucune_regle": "⚪ aucun article ne fixe de règle",
}
VERDICT_TEXT = {
    "faible": "Aucune non-conformité détectée sur les clauses analysées.",
    "moyen": "Certaines clauses demandent une vérification ou présentent un risque modéré.",
    "eleve": "Au moins une clause présente un risque élevé : l'avis d'un professionnel est recommandé.",
}


def _cell(text: str | None) -> str:
    """Texte sûr pour une cellule de tableau Markdown."""
    return (text or "—").replace("|", "\\|").replace("\n", " ").strip()


def _quote(text: str) -> str:
    return "\n".join(f"> {line}" if line else ">" for line in text.strip().splitlines())


def render(result: ContractAnalysis, source_name: str, analysed_at: datetime) -> str:
    counts = {k: sum(c.status == k for c in result.clauses) for k in STATUS}
    out: list[str] = []
    out += [
        f"# ⚖️ Rapport d'analyse — {source_name}",
        "",
        f"*I-Légale · analyse du {analysed_at:%d/%m/%Y à %H:%M} · mode {'juriste' if result.mode == 'pro' else 'client'}*",
        "",
        "## 📋 Synthèse",
        "",
        "| | |",
        "|:---|:---|",
        f"| **Risque global** | {RISK[result.global_risk_level]} |",
        f"| **Avis d'un professionnel** | {'👩‍⚖️ Recommandé' if result.needs_professional else 'Non nécessaire'} |",
        f"| **Clauses analysées** | {len(result.clauses)} |",
        f"| **Résultat** | {STATUS['conforme']} {counts['conforme']} · {STATUS['non_conforme']} {counts['non_conforme']} · {STATUS['a_verifier']} {counts['a_verifier']} |",
        f"| **Verdicts appuyés sur un article** | {sum(bool(c.sources) for c in result.clauses)} / {len(result.clauses)} |",
        f"| **Temps d'analyse** | {result.latency_ms / 1000:.1f} s |",
        "",
        _quote(f"**{VERDICT_TEXT[result.global_risk_level]}**"),
        "",
        "## 🗂️ Vue d'ensemble",
        "",
        "| # | Clause | Catégorie | Verdict | Risque | Articles cités |",
        "|:---:|:---|:---|:---|:---|:---|",
    ]
    for c in result.clauses:
        refs = ", ".join(f"`{s.article_ref}`" for s in c.sources) or "—"
        out.append(
            f"| {c.clause_id} | [{_cell(c.title or c.clause_id)}](#{c.clause_id}) | {CATEGORY.get(c.category, c.category)} "
            f"| {STATUS[c.status]} | {RISK[c.risk_level]} | {refs} |"
        )

    out += ["", "## 🔎 Détail des clauses", ""]
    for c in result.clauses:
        out += [
            "---",
            "",
            f'<a id="{c.clause_id}"></a>',
            f"### {STATUS[c.status].split(' ')[0]} {c.clause_id} · {c.title or 'Clause sans titre'}",
            "",
            f"**Catégorie :** {CATEGORY.get(c.category, c.category)} &nbsp;·&nbsp; "
            f"**Verdict :** {STATUS[c.status]} &nbsp;·&nbsp; **Risque :** {RISK[c.risk_level]}",
            "",
        ]
        if c.comparison:
            out += [
                "**🧠 Raisonnement du modèle**",
                "",
                "| Étape | Résultat |",
                "|:---|:---|",
                f"| Règle (citée mot pour mot) | {_cell(c.rule_quote)} |",
                f"| Ce que prévoit la clause | {_cell(c.clause_value)} |",
                f"| Comparaison | {COMPARISON.get(c.comparison, c.comparison)} |",
                "",
            ]
        out += [
            "**💬 Analyse**",
            "",
            _quote(c.explanation),
            "",
        ]
        if c.suggested_correction:
            out += ["**✏️ Correction suggérée**", "", _quote(c.suggested_correction), ""]
        if c.sources:
            out += ["**📚 Articles du Code du travail cités**", ""]
            for s in c.sources:
                score = f" · similarité {s.retrieval_score:.2f}" if s.retrieval_score is not None else ""
                out += [
                    "<details>",
                    f"<summary><b>{s.article_ref}</b>{score}</summary>",
                    "",
                    _quote(s.extract + ("…" if len(s.extract) >= 300 else "")),
                    "",
                    "</details>",
                    "",
                ]
        if c.unverified_mentions:
            refs = ", ".join(f"`{r}`" for r in c.unverified_mentions)
            out += [
                f"> ⚠️ **Articles mentionnés mais non vérifiés :** {refs}. Ils ne figurent pas parmi les "
                "extraits récupérés : à contrôler avant de s'y fier.",
                "",
            ]
        if c.retrieved_articles:
            cited = {s.article_ref for s in c.sources}
            out += [
                "<details>",
                f"<summary>🔍 Articles consultés par la recherche ({len(c.retrieved_articles)})</summary>",
                "",
                "| Article | Similarité | Utilisé pour le verdict |",
                "|:---|:---:|:---|",
            ]
            for s in c.retrieved_articles:
                score = f"{s.retrieval_score:.2f}" if s.retrieval_score is not None else "—"
                used = "✅ cité" if s.article_ref in cited else "—"
                out.append(f"| `{s.article_ref}` | {score} | {used} |")
            out += ["", "</details>", ""]
        out += [
            "<details>",
            "<summary>📄 Texte de la clause</summary>",
            "",
            _quote(c.text_extract),
            "",
            "</details>",
            "",
        ]

    out += [
        "---",
        "",
        "## ⚙️ Informations techniques",
        "",
        "| | |",
        "|:---|:---|",
        f"| LLM | `{result.llm_model}` |",
        f"| Modèle d'embeddings | `{result.embedding_model}` |",
        f"| Version du prompt | `{result.prompt_version}` |",
        f"| Latence | {result.latency_ms} ms |",
        "",
        f"> ⚠️ *{result.disclaimer}*",
        "",
    ]
    return "\n".join(out)


def write_report(result: ContractAnalysis, source: str | Path, out_dir: Path) -> Path:
    """Écrit le rapport dans out_dir/<nom-du-contrat>_<date-heure>.md et renvoie son chemin."""
    now = datetime.now()
    name = Path(str(source)).stem if Path(str(source)).suffix else "texte_colle"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}_{now:%Y%m%d-%H%M%S}.md"
    path.write_text(render(result, Path(str(source)).name, now), encoding="utf-8")
    return path
