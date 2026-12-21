"use client";

import { BookOpen, ChevronDown, MessageSquareQuote, PenLine } from "lucide-react";
import { useState } from "react";

import type { Annotation, Clause } from "@/api/types";
import { RiskBadge, VerdictBadge } from "@/components/ui/Badges";
import { cx, formatDate } from "@/lib/format";
import { CATEGORY_LABEL, COMPARISON_LABEL } from "@/lib/labels";

const BORDER = { conforme: "border-l-emerald-500", non_conforme: "border-l-red-500", a_verifier: "border-l-amber-400" };

export function ClauseCard({
  clause, annotations = [], defaultOpen = false, footer,
}: { clause: Clause; annotations?: Annotation[]; defaultOpen?: boolean; footer?: React.ReactNode }) {
  const [open, setOpen] = useState(defaultOpen);
  const [showText, setShowText] = useState(false);

  return (
    <article className={cx("overflow-hidden rounded-xl border border-l-4 border-ink-200/80 bg-white shadow-sm", BORDER[clause.status])}>
      <button onClick={() => setOpen((o) => !o)} aria-expanded={open}
              className="flex w-full items-start gap-4 px-5 py-4 text-left transition hover:bg-paper/50 sm:px-6">
        <span className="mt-0.5 font-serif text-xl text-ink-300">{String(clause.position).padStart(2, "0")}</span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <VerdictBadge verdict={clause.status} />
            <RiskBadge risk={clause.risk_level} />
            <span className="text-xs text-ink-500">{CATEGORY_LABEL[clause.category] ?? clause.category}</span>
          </div>
          <h3 className="mt-2 font-medium text-ink-900">{clause.title || "Clause sans titre"}</h3>
          {!open && <p className="mt-1 line-clamp-2 text-sm text-ink-500">{clause.explanation}</p>}
        </div>
        <ChevronDown className={cx("mt-1 h-5 w-5 shrink-0 text-ink-400 transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div className="space-y-5 border-t border-ink-100 px-5 py-5 sm:px-6">
          <p className="leading-relaxed text-ink-800">{clause.explanation}</p>

          {clause.comparison && (
            <div className="grid gap-px overflow-hidden rounded-lg border border-ink-200 bg-ink-200 text-sm sm:grid-cols-3">
              <div className="bg-paper p-4 sm:col-span-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-ink-500">Règle du Code du travail (citée mot pour mot)</p>
                <p className="mt-1.5 italic text-ink-800">{clause.rule_quote ? `« ${clause.rule_quote} »` : "Aucune règle applicable trouvée."}</p>
              </div>
              <div className="bg-white p-4 sm:col-span-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-ink-500">Ce que prévoit la clause</p>
                <p className="mt-1.5 text-ink-800">{clause.clause_value || "—"}</p>
              </div>
              <div className="bg-white p-4">
                <p className="text-xs font-semibold uppercase tracking-wider text-ink-500">Comparaison</p>
                <p className="mt-1.5 font-medium text-ink-800">{COMPARISON_LABEL[clause.comparison]}</p>
              </div>
            </div>
          )}

          {clause.suggested_correction && (
            <div className="flex gap-3 rounded-lg border border-gold-200 bg-gold-100/60 p-4 text-sm">
              <PenLine className="mt-0.5 h-4 w-4 shrink-0 text-gold-700" />
              <div><p className="font-semibold text-ink-900">Correction suggérée</p><p className="mt-1 text-ink-700">{clause.suggested_correction}</p></div>
            </div>
          )}

          {clause.sources.length > 0 && (
            <div>
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-ink-500">
                <BookOpen className="h-3.5 w-3.5" /> Articles cités
              </p>
              <ul className="mt-2 space-y-2">
                {clause.sources.map((s) => (
                  <li key={s.article_ref}>
                    <details className="group rounded-lg border border-ink-200 bg-white text-sm">
                      <summary className="flex cursor-pointer items-center justify-between gap-3 px-4 py-2.5">
                        <span className="font-mono font-semibold text-ink-900">{s.article_ref}</span>
                        {s.retrieval_score != null && <span className="text-xs text-ink-500">similarité {s.retrieval_score.toFixed(2)}</span>}
                      </summary>
                      <p className="border-t border-ink-100 px-4 py-3 leading-relaxed text-ink-700">{s.extract}</p>
                    </details>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div>
            <button onClick={() => setShowText((s) => !s)} className="text-sm font-medium text-gold-700 underline-offset-4 hover:underline">
              {showText ? "Masquer le texte de la clause" : "Afficher le texte de la clause"}
            </button>
            {showText && <p className="mt-2 whitespace-pre-line rounded-lg bg-paper p-4 text-sm leading-relaxed text-ink-700">{clause.clause_text}</p>}
          </div>

          {annotations.length > 0 && (
            <ul className="space-y-2">
              {annotations.map((a) => (
                <li key={a.id} className="flex gap-3 rounded-lg border border-sky-200 bg-sky-50 p-4 text-sm">
                  <MessageSquareQuote className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
                  <div>
                    <p className="font-semibold text-ink-900">
                      {a.author_name}
                      {a.decision && <span className={cx("ml-2 text-xs font-medium", a.decision === "valide" ? "text-emerald-700" : "text-red-700")}>
                        {a.decision === "valide" ? "valide le verdict" : "conteste le verdict"}</span>}
                      <span className="ml-2 text-xs font-normal text-ink-500">{formatDate(a.created_at)}</span>
                    </p>
                    <p className="mt-1 text-ink-700">{a.body}</p>
                  </div>
                </li>
              ))}
            </ul>
          )}
          {footer}
        </div>
      )}
    </article>
  );
}
