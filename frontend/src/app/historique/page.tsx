"use client";

import { ArrowRight, Clock } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { listAnalyses } from "@/api/analyses";
import { ApiError } from "@/api/client";
import type { AnalysisStatus, AnalysisSummary, Page } from "@/api/types";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { RiskBadge, StatusBadge } from "@/components/ui/Badges";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Select, TextField } from "@/components/ui/Field";
import { EmptyState, Pagination, Skeleton } from "@/components/ui/Misc";
import { formatDateTime, formatLatency } from "@/lib/format";

function History() {
  const [filters, setFilters] = useState({ status: "" as AnalysisStatus | "", date_from: "", date_to: "" });
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Page<AnalysisSummary> | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setData(await listAnalyses({ page, size: 15, ...filters }));
    } catch (e) {
      setError(e as ApiError);
    }
  }, [page, filters]);

  useEffect(() => { load(); }, [load]);
  // Une analyse « en cours » se met à jour toute seule.
  useEffect(() => {
    if (!data?.items.some((a) => a.status === "pending")) return;
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [data, load]);

  const set = (k: keyof typeof filters) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setPage(1);
    setFilters((f) => ({ ...f, [k]: e.target.value }));
  };

  return (
    <>
      <PageHeader eyebrow="Historique" title="Vos analyses précédentes.">Retrouvez, filtrez et rouvrez chaque rapport.</PageHeader>
      <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8">
        <div className="grid gap-4 rounded-xl border border-ink-200/80 bg-white p-5 sm:grid-cols-4 sm:items-end">
          <Select id="status" label="Statut" value={filters.status} onChange={set("status")}>
            <option value="">Tous</option>
            <option value="success">Terminées</option>
            <option value="pending">En cours</option>
            <option value="failed">En échec</option>
          </Select>
          <TextField id="date_from" label="Du" type="date" value={filters.date_from} onChange={set("date_from")} />
          <TextField id="date_to" label="Au" type="date" value={filters.date_to} onChange={set("date_to")} />
          <Button variant="outline" onClick={() => { setFilters({ status: "", date_from: "", date_to: "" }); setPage(1); }}>Réinitialiser</Button>
        </div>

        {error && <Alert className="mt-6" tone={error.isNetwork ? "offline" : "error"} title="Chargement impossible"
                         action={<Button size="sm" variant="outline" onClick={load}>Réessayer</Button>}>{error.message}</Alert>}

        <div className="mt-6">
          {!data && !error && <div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-20" />)}</div>}
          {data && data.items.length === 0 && (
            <EmptyState title="Aucune analyse" action={<ButtonLink href="/analyse">Analyser un contrat</ButtonLink>}>
              Aucune analyse ne correspond à ces filtres.
            </EmptyState>
          )}
          {data && data.items.length > 0 && (
            <ul className="space-y-3">
              {data.items.map((a) => (
                <li key={a.id}>
                  <Link href={`/analyses/${a.id}`}
                        className="group flex flex-wrap items-center gap-x-6 gap-y-2 rounded-xl border border-ink-200/80 bg-white px-5 py-4 transition hover:border-ink-400 hover:shadow-sm">
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium text-ink-900">{a.contract_title}</p>
                      <p className="mt-0.5 text-xs text-ink-500">{formatDateTime(a.created_at)} · mode {a.mode === "pro" ? "juriste" : "client"}</p>
                    </div>
                    <StatusBadge status={a.status} />
                    {a.status === "success" && <RiskBadge risk={a.global_risk_level} />}
                    <span className="inline-flex items-center gap-1 text-xs text-ink-500"><Clock className="h-3.5 w-3.5" />{formatLatency(a.latency_ms)}</span>
                    <ArrowRight className="h-4 w-4 text-ink-300 transition group-hover:translate-x-0.5 group-hover:text-ink-700" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
          {data && <Pagination page={data.page} size={data.size} total={data.total} onChange={setPage} />}
        </div>
      </div>
    </>
  );
}

export default function HistoriquePage() {
  return <RequireAuth><History /></RequireAuth>;
}
