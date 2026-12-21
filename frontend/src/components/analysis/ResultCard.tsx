import { AlertTriangle, Clock, Cpu, FileText } from "lucide-react";
import Link from "next/link";

import type { AnalysisDetail, Verdict } from "@/api/types";
import { ConfidenceBadge, RiskBadge } from "@/components/ui/Badges";
import { buttonClass } from "@/components/ui/Button";
import { cx, formatDateTime, formatLatency } from "@/lib/format";

const COUNT_STYLE: Record<Verdict, string> = {
  conforme: "text-emerald-700", non_conforme: "text-red-700", a_verifier: "text-amber-700",
};

/** Carte de synthèse : verdict global, indice de confiance coloré, latence et modèle (consigne S5). */
export function ResultCard({ analysis, showShareHint = false }: { analysis: AnalysisDetail; showShareHint?: boolean }) {
  const counts = analysis.verdict_counts;
  const total = analysis.clauses.length;
  const headline =
    counts.non_conforme > 0
      ? `${counts.non_conforme} clause${counts.non_conforme > 1 ? "s" : ""} non conforme${counts.non_conforme > 1 ? "s" : ""} sur ${total}.`
      : counts.a_verifier > 0
        ? `Aucune non-conformité détectée, ${counts.a_verifier} clause${counts.a_verifier > 1 ? "s" : ""} à vérifier.`
        : `Les ${total} clauses analysées sont conformes.`;

  return (
    <div className="overflow-hidden rounded-xl border border-ink-200/80 bg-white shadow-sm animate-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-ink-900 px-6 py-4">
        <div className="flex items-center gap-2.5 text-white">
          <FileText className="h-4 w-4 text-gold-400" />
          <span className="text-sm font-semibold">Rapport d'analyse</span>
          <span className="text-sm text-white/50">· {analysis.contract_title}</span>
        </div>
        <ConfidenceBadge rate={analysis.source_backed_rate} />
      </div>

      <div className="grid gap-6 p-6 sm:p-8 lg:grid-cols-[1.4fr_1fr]">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <RiskBadge risk={analysis.global_risk_level} prefix="Risque global" />
            {analysis.mode === "pro" && <span className="text-xs text-ink-500">Mode juriste (analyse détaillée)</span>}
          </div>
          <p className="mt-4 font-serif text-3xl leading-snug text-ink-900">{headline}</p>
          {analysis.needs_professional && (
            <div className="mt-5 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
              <div>
                <p className="font-semibold">L'avis d'un professionnel est recommandé.</p>
                <p className="mt-0.5 opacity-90">Au moins une clause présente un risque élevé.</p>
                {showShareHint && (
                  <Link href={`/analyses/${analysis.id}#partage`} className={buttonClass({ variant: "danger", size: "sm", className: "mt-3" })}>
                    Partager avec un juriste
                  </Link>
                )}
              </div>
            </div>
          )}
        </div>

        <dl className="grid grid-cols-3 gap-3 self-start rounded-lg bg-paper p-4 text-center">
          {(["conforme", "non_conforme", "a_verifier"] as Verdict[]).map((v) => (
            <div key={v}>
              <dd className={cx("font-serif text-3xl", COUNT_STYLE[v])}>{counts[v]}</dd>
              <dt className="mt-1 text-xs text-ink-500">{{ conforme: "Conformes", non_conforme: "Non conformes", a_verifier: "À vérifier" }[v]}</dt>
            </div>
          ))}
        </dl>
      </div>

      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-ink-100 bg-paper/60 px-6 py-3 text-xs text-ink-500 sm:px-8">
        <span className="inline-flex items-center gap-1.5 font-medium text-ink-700"><Clock className="h-3.5 w-3.5" /> Latence : {formatLatency(analysis.latency_ms)}</span>
        <span className="inline-flex items-center gap-1.5"><Cpu className="h-3.5 w-3.5" /> {analysis.llm_model} · {analysis.embedding_model} · prompt {analysis.prompt_version}</span>
        <span>Analyse du {formatDateTime(analysis.created_at)}</span>
        <span>Réf. <code className="font-mono text-ink-700">{analysis.id.slice(0, 8)}</code></span>
      </div>
    </div>
  );
}
