import { CheckCircle2, CircleHelp, ShieldCheck, XCircle } from "lucide-react";

import type { AnalysisStatus, RiskLevel, Verdict } from "@/api/types";
import { cx } from "@/lib/format";
import { ANALYSIS_STATUS_LABEL, RISK_LABEL, VERDICT_LABEL } from "@/lib/labels";

const pill = "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap";

export function Badge({ children, className }: { children: React.ReactNode; className?: string }) {
  return <span className={cx(pill, "border-ink-200 bg-ink-100 text-ink-700", className)}>{children}</span>;
}

const VERDICT_STYLE: Record<Verdict, { cls: string; icon: React.ElementType }> = {
  conforme: { cls: "border-emerald-200 bg-emerald-50 text-emerald-800", icon: CheckCircle2 },
  non_conforme: { cls: "border-red-200 bg-red-50 text-red-800", icon: XCircle },
  a_verifier: { cls: "border-amber-200 bg-amber-50 text-amber-800", icon: CircleHelp },
};

export function VerdictBadge({ verdict, className }: { verdict: Verdict; className?: string }) {
  const { cls, icon: Icon } = VERDICT_STYLE[verdict];
  return (
    <span className={cx(pill, cls, className)}>
      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
      {VERDICT_LABEL[verdict]}
    </span>
  );
}

const RISK_STYLE: Record<RiskLevel, string> = {
  faible: "border-emerald-200 bg-emerald-50 text-emerald-800",
  moyen: "border-amber-200 bg-amber-50 text-amber-800",
  eleve: "border-red-200 bg-red-50 text-red-800",
};
const RISK_DOT: Record<RiskLevel, string> = { faible: "bg-emerald-500", moyen: "bg-amber-500", eleve: "bg-red-500" };

export function RiskBadge({ risk, prefix = "Risque" }: { risk: RiskLevel | null; prefix?: string }) {
  if (!risk) return <Badge>—</Badge>;
  return (
    <span className={cx(pill, RISK_STYLE[risk])}>
      <span className={cx("h-2 w-2 rounded-full", RISK_DOT[risk])} />
      {prefix} {RISK_LABEL[risk].toLowerCase()}
    </span>
  );
}

const STATUS_STYLE: Record<AnalysisStatus, string> = {
  pending: "border-sky-200 bg-sky-50 text-sky-800",
  success: "border-emerald-200 bg-emerald-50 text-emerald-800",
  failed: "border-red-200 bg-red-50 text-red-800",
};

export function StatusBadge({ status }: { status: AnalysisStatus }) {
  return <span className={cx(pill, STATUS_STYLE[status])}>{ANALYSIS_STATUS_LABEL[status]}</span>;
}

/**
 * Indice de confiance demandé par la consigne (vert ≥ 85 %, orange 60–84 %, rouge < 60 %).
 * Il mesure la part des clauses appuyées sur un article VÉRIFIÉ du Code du travail, et non une
 * probabilité que le verdict soit juste : le libellé le dit explicitement.
 */
export function ConfidenceBadge({ rate, size = "md" }: { rate: number | null; size?: "md" | "lg" }) {
  if (rate == null) return null;
  const pct = Math.round(rate * 100);
  const tone = pct >= 85 ? "green" : pct >= 60 ? "orange" : "red";
  const styles = {
    green: "border-emerald-300 bg-emerald-50 text-emerald-800",
    orange: "border-amber-300 bg-amber-50 text-amber-800",
    red: "border-red-300 bg-red-50 text-red-800",
  }[tone];
  const label = { green: "Sources solides", orange: "Sources partielles", red: "Révision humaine conseillée" }[tone];
  return (
    <span title="Part des clauses dont le verdict s'appuie sur au moins un article vérifié du Code du travail"
          className={cx(pill, styles, size === "lg" && "px-3.5 py-1.5 text-sm")}>
      <ShieldCheck className={size === "lg" ? "h-4 w-4" : "h-3.5 w-3.5"} aria-hidden="true" />
      Fiabilité des sources {pct} % · {label}
    </span>
  );
}
