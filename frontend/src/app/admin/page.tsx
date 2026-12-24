"use client";

import { Activity, CheckCircle2, ShieldBan, UserCheck, UserX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import * as admin from "@/api/admin";
import { ApiError } from "@/api/client";
import type { AuditLog, Health, LawyerStatus, Page, Role, Stats, User } from "@/api/types";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badges";
import { Button } from "@/components/ui/Button";
import { Select, TextField } from "@/components/ui/Field";
import { Card, EmptyState, Pagination, Skeleton, Stat, Tabs } from "@/components/ui/Misc";
import { useAuth } from "@/context/AuthContext";
import { cx, formatDateTime, formatLatency } from "@/lib/format";
import { LAWYER_STATUS_LABEL, ROLE_LABEL } from "@/lib/labels";

type Tab = "overview" | "lawyers" | "users" | "audit";

function Overview() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  useEffect(() => {
    admin.stats().then(setStats).catch((e) => setError(e));
    admin.health().then(setHealth).catch(() => setHealth(null));
  }, []);
  if (error) return <Alert tone="error">{error.message}</Alert>;
  if (!stats) return <div className="grid gap-4 sm:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-28" />)}</div>;
  const max = Math.max(1, ...stats.analyses_last_30_days.map((d) => d.count));
  const total = Object.values(stats.users_by_role).reduce((a, b) => a + b, 0);
  const analyses = Object.values(stats.analyses_by_status).reduce((a, b) => a + b, 0);
  return (
    <div className="space-y-6">
      {health && (
        <div className="flex flex-wrap gap-3 text-sm">
          {([["API", health.status], ["Base de données", health.database], ["Service IA", health.ai_service]] as const).map(([k, v]) => (
            <span key={k} className={cx("inline-flex items-center gap-2 rounded-full border px-3 py-1",
              v === "ok" ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-red-200 bg-red-50 text-red-800")}>
              <Activity className="h-3.5 w-3.5" /> {k} : {v === "ok" ? "opérationnel" : v}
            </span>
          ))}
        </div>
      )}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Utilisateurs" value={total} hint={`${stats.active_users} actifs · ${Object.entries(stats.users_by_role).map(([r, n]) => `${n} ${ROLE_LABEL[r as Role]?.toLowerCase() ?? r}`).join(", ")}`} />
        <Stat label="Juristes en attente" value={stats.lawyers_by_status.pending ?? 0} hint={`${stats.lawyers_by_status.approved ?? 0} validés`} />
        <Stat label="Analyses" value={analyses} hint={`${stats.analyses_by_status.success ?? 0} réussies · ${stats.analyses_by_status.failed ?? 0} en échec`} />
        <Stat label="Latence moyenne" value={formatLatency(stats.average_latency_ms).split(" (")[0]} hint={`${stats.contracts} contrats déposés`} />
      </div>
      <Card className="p-6">
        <h3 className="font-serif text-xl text-ink-900">Analyses des 30 derniers jours</h3>
        {stats.analyses_last_30_days.length === 0 ? <p className="mt-4 text-sm text-ink-500">Aucune analyse sur la période.</p> : (
          <div className="mt-6 flex h-40 items-end gap-1.5" role="img" aria-label="Nombre d'analyses par jour">
            {stats.analyses_last_30_days.map((d) => (
              <div key={d.day} className="group flex flex-1 flex-col items-center justify-end">
                <span className="mb-1 text-[10px] text-ink-500 opacity-0 group-hover:opacity-100">{d.count}</span>
                <div className="w-full max-w-8 rounded-t bg-gold-500" style={{ height: `${(d.count / max) * 100}%` }} title={`${d.day} : ${d.count}`} />
                <span className="mt-1 text-[10px] text-ink-400">{d.day.slice(8)}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
      <Card className="p-6">
        <h3 className="font-serif text-xl text-ink-900">Verdicts rendus (toutes clauses)</h3>
        <div className="mt-4 flex flex-wrap gap-6 text-sm">
          <span className="text-emerald-700">Conformes : <strong>{stats.clause_verdicts.conforme ?? 0}</strong></span>
          <span className="text-red-700">Non conformes : <strong>{stats.clause_verdicts.non_conforme ?? 0}</strong></span>
          <span className="text-amber-700">À vérifier : <strong>{stats.clause_verdicts.a_verifier ?? 0}</strong></span>
        </div>
      </Card>
    </div>
  );
}

function Users({ lawyersOnly }: { lawyersOnly: boolean }) {
  const { user: me } = useAuth();
  const [q, setQ] = useState({ role: "" as Role | "", lawyer_status: (lawyersOnly ? "pending" : "") as LawyerStatus | "", search: "" });
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Page<User> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => admin.listUsers({ page, ...q, role: lawyersOnly ? "juriste" : q.role })
    .then(setData).catch((e) => setError((e as ApiError).message)), [page, q, lawyersOnly]);
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t); }, [load]);

  async function act(fn: () => Promise<unknown>) {
    setError(null);
    try { await fn(); await load(); } catch (e) { setError((e as ApiError).message); }
  }

  return (
    <div>
      <div className="grid gap-4 sm:grid-cols-3">
        <TextField id="search" label="Recherche" placeholder="Nom ou e-mail" value={q.search} onChange={(e) => { setPage(1); setQ({ ...q, search: e.target.value }); }} />
        {!lawyersOnly && (
          <Select id="role" label="Rôle" value={q.role} onChange={(e) => { setPage(1); setQ({ ...q, role: e.target.value as Role | "" }); }}>
            <option value="">Tous</option><option value="client">Clients</option><option value="juriste">Juristes</option><option value="admin">Administrateurs</option>
          </Select>
        )}
        {lawyersOnly && (
          <Select id="lstatus" label="Statut" value={q.lawyer_status} onChange={(e) => { setPage(1); setQ({ ...q, lawyer_status: e.target.value as LawyerStatus | "" }); }}>
            <option value="">Tous</option>
            {(Object.keys(LAWYER_STATUS_LABEL) as LawyerStatus[]).map((s) => <option key={s} value={s}>{LAWYER_STATUS_LABEL[s]}</option>)}
          </Select>
        )}
      </div>
      {error && <Alert tone="error" className="mt-4">{error}</Alert>}
      <div className="mt-6 overflow-x-auto rounded-xl border border-ink-200/80 bg-white">
        {!data ? <Skeleton className="m-4 h-24" /> : data.items.length === 0 ? (
          <div className="p-6"><EmptyState title={lawyersOnly ? "Aucun juriste dans cette catégorie" : "Aucun utilisateur"} /></div>
        ) : (
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="border-b border-ink-100 bg-paper text-xs uppercase tracking-wider text-ink-500">
              <tr><th className="px-4 py-3">Utilisateur</th><th className="px-4 py-3">Rôle</th><th className="px-4 py-3">Inscription</th><th className="px-4 py-3">État</th><th className="px-4 py-3 text-right">Actions</th></tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              {data.items.map((u) => (
                <tr key={u.id} className="align-middle">
                  <td className="px-4 py-3"><p className="font-medium text-ink-900">{u.full_name}</p><p className="text-xs text-ink-500">{u.email}</p>
                    {u.lawyer_profile && <p className="text-xs text-ink-500">{[u.lawyer_profile.specialty, u.lawyer_profile.city].filter(Boolean).join(" · ")}</p>}</td>
                  <td className="px-4 py-3">
                    {lawyersOnly || u.id === me?.id ? <Badge>{ROLE_LABEL[u.role]}</Badge> : (
                      <select aria-label="Rôle" value={u.role} className="rounded-md border border-ink-200 bg-white px-2 py-1 text-sm"
                              onChange={(e) => act(() => admin.updateUser(u.id, { role: e.target.value as Role }))}>
                        <option value="client">Client</option><option value="juriste">Juriste</option><option value="admin">Administrateur</option>
                      </select>
                    )}
                  </td>
                  <td className="px-4 py-3 text-ink-600">{formatDateTime(u.created_at)}</td>
                  <td className="px-4 py-3">
                    {u.lawyer_profile && <Badge className="mr-1.5">{LAWYER_STATUS_LABEL[u.lawyer_profile.status]}</Badge>}
                    <Badge className={u.is_active ? "" : "border-red-200 bg-red-50 text-red-700"}>{u.is_active ? "Actif" : "Désactivé"}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      {lawyersOnly && u.lawyer_profile?.status !== "approved" && (
                        <Button size="sm" variant="dark" onClick={() => act(() => admin.reviewLawyer(u.id, "approve"))}><UserCheck className="h-4 w-4" /> Valider</Button>
                      )}
                      {lawyersOnly && u.lawyer_profile?.status === "pending" && (
                        <Button size="sm" variant="outline" onClick={() => act(() => admin.reviewLawyer(u.id, "reject"))}>Refuser</Button>
                      )}
                      {lawyersOnly && u.lawyer_profile?.status === "approved" && (
                        <Button size="sm" variant="outline" onClick={() => act(() => admin.reviewLawyer(u.id, "suspend"))}><ShieldBan className="h-4 w-4" /> Suspendre</Button>
                      )}
                      {!lawyersOnly && u.id !== me?.id && (
                        <Button size="sm" variant={u.is_active ? "outline" : "dark"} onClick={() => act(() => admin.updateUser(u.id, { is_active: !u.is_active }))}>
                          {u.is_active ? <><UserX className="h-4 w-4" /> Désactiver</> : <><CheckCircle2 className="h-4 w-4" /> Réactiver</>}
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {data && <Pagination page={data.page} size={data.size} total={data.total} onChange={setPage} />}
    </div>
  );
}

function Audit() {
  const [action, setAction] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Page<AuditLog> | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const t = setTimeout(() => admin.auditLogs({ page, action: action || undefined }).then(setData).catch((e) => setError((e as ApiError).message)), 200);
    return () => clearTimeout(t);
  }, [page, action]);
  return (
    <div>
      <TextField id="action" label="Filtrer par action" placeholder="auth., admin., analysis.…" value={action}
                 onChange={(e) => { setPage(1); setAction(e.target.value); }} className="max-w-sm" />
      {error && <Alert tone="error" className="mt-4">{error}</Alert>}
      <div className="mt-6 overflow-x-auto rounded-xl border border-ink-200/80 bg-white">
        {!data ? <Skeleton className="m-4 h-24" /> : (
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="border-b border-ink-100 bg-paper text-xs uppercase tracking-wider text-ink-500">
              <tr><th className="px-4 py-3">Date</th><th className="px-4 py-3">Action</th><th className="px-4 py-3">Cible</th><th className="px-4 py-3">IP</th><th className="px-4 py-3">Détails</th></tr>
            </thead>
            <tbody className="divide-y divide-ink-100">
              {data.items.map((l) => (
                <tr key={l.id}>
                  <td className="whitespace-nowrap px-4 py-2.5 text-ink-600">{formatDateTime(l.created_at)}</td>
                  <td className={cx("px-4 py-2.5 font-mono text-xs", l.action.includes("failed") || l.action.includes("reuse") ? "text-red-700" : "text-ink-800")}>{l.action}</td>
                  <td className="px-4 py-2.5 text-xs text-ink-500">{l.target_type ? `${l.target_type} ${l.target_id?.slice(0, 8) ?? ""}` : "—"}</td>
                  <td className="px-4 py-2.5 text-xs text-ink-500">{l.ip ?? "—"}</td>
                  <td className="px-4 py-2.5 font-mono text-xs text-ink-500">{l.details ? JSON.stringify(l.details) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {data && <Pagination page={data.page} size={data.size} total={data.total} onChange={setPage} />}
    </div>
  );
}

function AdminDashboard() {
  const [tab, setTab] = useState<Tab>("overview");
  return (
    <>
      <PageHeader eyebrow="Administration" title="Pilotage de la plateforme.">Comptes, validation des juristes, activité et journal d'audit.</PageHeader>
      <div className="mx-auto max-w-7xl px-5 py-10 sm:px-8">
        <Tabs value={tab} onChange={setTab} className="mb-8 flex-wrap"
              tabs={[{ id: "overview", label: "Vue d'ensemble" }, { id: "lawyers", label: "Juristes" }, { id: "users", label: "Utilisateurs" }, { id: "audit", label: "Journal d'audit" }]} />
        {tab === "overview" && <Overview />}
        {tab === "lawyers" && <Users lawyersOnly />}
        {tab === "users" && <Users lawyersOnly={false} />}
        {tab === "audit" && <Audit />}
      </div>
    </>
  );
}

export default function AdminPage() {
  return <RequireAuth roles={["admin"]}><AdminDashboard /></RequireAuth>;
}
