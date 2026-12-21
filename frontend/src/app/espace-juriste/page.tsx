"use client";

import { ArrowRight, Hourglass } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { ApiError } from "@/api/client";
import * as lawyers from "@/api/lawyers";
import type { AnalysisSummary, LawyerProfile, Page } from "@/api/types";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { RiskBadge } from "@/components/ui/Badges";
import { Button, ButtonLink } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { Card, EmptyState, Pagination, Skeleton } from "@/components/ui/Misc";
import { formatDateTime } from "@/lib/format";
import { LAWYER_STATUS_LABEL } from "@/lib/labels";

function ProfileCard({ profile, onSaved }: { profile: LawyerProfile; onSaved: (p: LawyerProfile) => void }) {
  const [form, setForm] = useState({ specialty: profile.specialty ?? "", city: profile.city ?? "", is_listed: profile.is_listed });
  const [state, setState] = useState<"idle" | "saving" | "saved">("idle");
  const [error, setError] = useState<string | null>(null);
  const approved = profile.status === "approved";
  return (
    <Card className="p-6">
      <h2 className="font-serif text-2xl text-ink-900">Mon profil</h2>
      <p className="mt-1 text-sm text-ink-500">Statut : <strong className="text-ink-800">{LAWYER_STATUS_LABEL[profile.status]}</strong></p>
      {error && <Alert tone="error" className="mt-4">{error}</Alert>}
      <form className="mt-5 space-y-4" onSubmit={async (e) => {
        e.preventDefault();
        setState("saving");
        setError(null);
        try { onSaved(await lawyers.updateMyProfile(form)); setState("saved"); }
        catch (err) { setError((err as ApiError).message); setState("idle"); }
      }}>
        <TextField id="specialty" label="Spécialité" value={form.specialty} onChange={(e) => setForm({ ...form, specialty: e.target.value })} />
        <TextField id="city" label="Ville" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 h-4 w-4 accent-gold-600" disabled={!approved}
                 checked={form.is_listed} onChange={(e) => setForm({ ...form, is_listed: e.target.checked })} />
          <span>Apparaître dans l'annuaire des clients<br />
            <span className="text-xs text-ink-500">{approved ? "Les clients voient votre nom, votre spécialité et votre e-mail." : "Possible une fois votre compte validé."}</span></span>
        </label>
        <Button type="submit" loading={state === "saving"}>{state === "saved" ? "Enregistré" : "Enregistrer"}</Button>
      </form>
    </Card>
  );
}

function LawyerSpace() {
  const [profile, setProfile] = useState<LawyerProfile | null>(null);
  const [shared, setShared] = useState<Page<AnalysisSummary> | null>(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => { lawyers.myProfile().then(setProfile).catch((e) => setError(e)); }, []);
  useEffect(() => {
    if (profile?.status !== "approved") return;
    lawyers.sharedWithMe(page).then(setShared).catch((e) => setError(e));
  }, [profile?.status, page]);

  return (
    <>
      <PageHeader eyebrow="Espace juriste" title="Les analyses que vos clients vous confient.">
        Relisez les rapports partagés avec vous et annotez-les, clause par clause.
      </PageHeader>
      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-10 sm:px-8 lg:grid-cols-[1.6fr_1fr]">
        <div>
          {error && <Alert tone={error.isNetwork ? "offline" : "error"} className="mb-6">{error.message}</Alert>}
          {!profile && !error && <Skeleton className="h-40" />}
          {profile && profile.status !== "approved" && (
            <Alert tone="warning" title={profile.status === "pending" ? "Compte en attente de validation" : `Compte ${LAWYER_STATUS_LABEL[profile.status].toLowerCase()}`}>
              <span className="flex items-start gap-2"><Hourglass className="mt-0.5 h-4 w-4 shrink-0" />
                {profile.status === "pending"
                  ? "Un administrateur doit valider votre profil. En attendant, vous pouvez déjà analyser vos propres contrats."
                  : "Contactez l'administration pour plus d'informations."}</span>
            </Alert>
          )}
          {profile?.status === "approved" && (
            <>
              <h2 className="font-serif text-3xl text-ink-900">Analyses partagées avec moi</h2>
              <div className="mt-5">
                {!shared && <div className="space-y-3">{[0, 1].map((i) => <Skeleton key={i} className="h-20" />)}</div>}
                {shared?.items.length === 0 && <EmptyState title="Aucune analyse partagée">Les clients peuvent vous partager un rapport depuis l'annuaire.</EmptyState>}
                {shared && shared.items.length > 0 && (
                  <ul className="space-y-3">
                    {shared.items.map((a) => (
                      <li key={a.id}>
                        <Link href={`/analyses/${a.id}`} className="group flex flex-wrap items-center gap-4 rounded-xl border border-ink-200/80 bg-white px-5 py-4 hover:border-ink-400">
                          <div className="min-w-0 flex-1">
                            <p className="truncate font-medium text-ink-900">{a.contract_title}</p>
                            <p className="text-xs text-ink-500">Analyse du {formatDateTime(a.created_at)}</p>
                          </div>
                          <RiskBadge risk={a.global_risk_level} />
                          {a.needs_professional && <span className="text-xs font-semibold text-red-700">Avis demandé</span>}
                          <ArrowRight className="h-4 w-4 text-ink-300 group-hover:text-ink-700" />
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
                {shared && <Pagination page={shared.page} size={shared.size} total={shared.total} onChange={setPage} />}
              </div>
            </>
          )}
          <div className="mt-8"><ButtonLink href="/analyse" variant="outline">Analyser un de mes contrats</ButtonLink></div>
        </div>
        {profile && <ProfileCard profile={profile} onSaved={setProfile} />}
      </div>
    </>
  );
}

export default function EspaceJuristePage() {
  return <RequireAuth roles={["juriste"]}><LawyerSpace /></RequireAuth>;
}
