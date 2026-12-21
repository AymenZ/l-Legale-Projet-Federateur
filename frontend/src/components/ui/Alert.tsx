import { AlertTriangle, CheckCircle2, Info, WifiOff, XCircle } from "lucide-react";

import { cx } from "@/lib/format";

type Tone = "error" | "warning" | "info" | "success" | "offline";

const TONES: Record<Tone, { box: string; icon: React.ElementType }> = {
  error: { box: "border-red-200 bg-red-50 text-red-800", icon: XCircle },
  warning: { box: "border-amber-200 bg-amber-50 text-amber-900", icon: AlertTriangle },
  info: { box: "border-ink-200 bg-white text-ink-700", icon: Info },
  success: { box: "border-emerald-200 bg-emerald-50 text-emerald-800", icon: CheckCircle2 },
  offline: { box: "border-red-300 bg-red-50 text-red-800", icon: WifiOff },
};

export function Alert({
  tone = "info", title, children, action, className,
}: { tone?: Tone; title?: string; children?: React.ReactNode; action?: React.ReactNode; className?: string }) {
  const { box, icon: Icon } = TONES[tone];
  return (
    <div role={tone === "error" || tone === "offline" ? "alert" : "status"}
         className={cx("flex items-start gap-3 rounded-lg border px-4 py-3 text-sm animate-fade-in", box, className)}>
      <Icon className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={cx(title && "mt-0.5", "opacity-90")}>{children}</div>}
      </div>
      {action}
    </div>
  );
}
