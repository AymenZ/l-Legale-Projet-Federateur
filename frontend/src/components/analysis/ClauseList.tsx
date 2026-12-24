"use client";

import { useState } from "react";

import type { AnalysisDetail, Verdict } from "@/api/types";
import { cx } from "@/lib/format";
import { ClauseCard } from "./ClauseCard";

type Filter = "all" | Verdict;

/** Liste des clauses avec filtre par verdict ; les non-conformités sont ouvertes par défaut. */
export function ClauseList({
  analysis, renderFooter,
}: { analysis: AnalysisDetail; renderFooter?: (clauseId: string) => React.ReactNode }) {
  const [filter, setFilter] = useState<Filter>("all");
  const c = analysis.verdict_counts;
  const filters: { id: Filter; label: string; n: number }[] = [
    { id: "all", label: "Toutes", n: analysis.clauses.length },
    { id: "non_conforme", label: "Non conformes", n: c.non_conforme },
    { id: "a_verifier", label: "À vérifier", n: c.a_verifier },
    { id: "conforme", label: "Conformes", n: c.conforme },
  ];
  const clauses = analysis.clauses.filter((cl) => filter === "all" || cl.status === filter);

  return (
    <section className="mt-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2 className="font-serif text-3xl text-ink-900">Détail des clauses</h2>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Filtrer par verdict">
          {filters.map((f) => (
            <button key={f.id} onClick={() => setFilter(f.id)} aria-pressed={filter === f.id}
                    className={cx("rounded-full border px-3.5 py-1.5 text-sm transition",
                      filter === f.id ? "border-ink-900 bg-ink-900 text-white" : "border-ink-200 bg-white text-ink-600 hover:border-ink-400")}>
              {f.label} <span className="opacity-60">{f.n}</span>
            </button>
          ))}
        </div>
      </div>
      <div className="mt-6 space-y-3">
        {clauses.map((cl) => (
          <ClauseCard key={cl.id} clause={cl} defaultOpen={cl.status === "non_conforme"}
                      annotations={analysis.annotations.filter((a) => a.clause_analysis_id === cl.id)}
                      footer={renderFooter?.(cl.id)} />
        ))}
        {clauses.length === 0 && <p className="py-8 text-center text-sm text-ink-500">Aucune clause dans cette catégorie.</p>}
      </div>
      <p className="mt-8 text-center text-xs text-ink-500">{analysis.disclaimer}</p>
    </section>
  );
}
