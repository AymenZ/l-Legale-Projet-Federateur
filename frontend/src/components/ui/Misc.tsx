import { ChevronLeft, ChevronRight, Inbox } from "lucide-react";

import { cx } from "@/lib/format";

export function Card({ children, className }: { children: React.ReactNode; className?: string }) {
  return <div className={cx("rounded-xl border border-ink-200/80 bg-white shadow-sm", className)}>{children}</div>;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx("skeleton rounded-md", className)} aria-hidden="true" />;
}

export function EmptyState({ title, children, action }: { title: string; children?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed border-ink-300 bg-white/60 px-6 py-14 text-center">
      <Inbox className="h-9 w-9 text-ink-300" aria-hidden="true" />
      <p className="mt-3 font-serif text-xl text-ink-800">{title}</p>
      {children && <div className="mt-1.5 max-w-md text-sm text-ink-500">{children}</div>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function Pagination({ page, size, total, onChange }: { page: number; size: number; total: number; onChange: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / size));
  if (pages <= 1) return null;
  const btn = "inline-flex h-9 w-9 items-center justify-center rounded-md border border-ink-200 bg-white text-ink-700 disabled:opacity-40";
  return (
    <nav className="mt-6 flex items-center justify-center gap-3 text-sm text-ink-600" aria-label="Pagination">
      <button className={btn} onClick={() => onChange(page - 1)} disabled={page <= 1} aria-label="Page précédente">
        <ChevronLeft className="h-4 w-4" />
      </button>
      <span>Page {page} sur {pages}</span>
      <button className={btn} onClick={() => onChange(page + 1)} disabled={page >= pages} aria-label="Page suivante">
        <ChevronRight className="h-4 w-4" />
      </button>
    </nav>
  );
}

export function Tabs<T extends string>({
  tabs, value, onChange, className,
}: { tabs: { id: T; label: React.ReactNode }[]; value: T; onChange: (v: T) => void; className?: string }) {
  return (
    <div role="tablist" className={cx("inline-flex rounded-lg border border-ink-200 bg-ink-100/70 p-1", className)}>
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
                className={cx("inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition",
                  value === t.id ? "bg-white text-ink-900 shadow-sm" : "text-ink-500 hover:text-ink-800")}>
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="rounded-xl border border-ink-200/80 bg-white p-5">
      <p className="text-xs font-medium uppercase tracking-wider text-ink-500">{label}</p>
      <p className="mt-2 font-serif text-3xl text-ink-900">{value}</p>
      {hint && <p className="mt-1 text-xs text-ink-500">{hint}</p>}
    </div>
  );
}
