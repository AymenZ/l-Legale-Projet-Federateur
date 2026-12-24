"use client";

import { Mail, MapPin, Scale } from "lucide-react";
import { useEffect, useState } from "react";

import { ApiError } from "@/api/client";
import { directory } from "@/api/lawyers";
import type { LawyerEntry } from "@/api/types";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { TextField } from "@/components/ui/Field";
import { EmptyState, Skeleton } from "@/components/ui/Misc";

function Directory() {
  const [q, setQ] = useState({ specialty: "", city: "" });
  const [items, setItems] = useState<LawyerEntry[] | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      directory(q.specialty || undefined, q.city || undefined).then(setItems).catch((e) => setError(e));
    }, 250);
    return () => clearTimeout(t);
  }, [q]);

  return (
    <>
      <PageHeader eyebrow="Annuaire" title="Des juristes pour aller plus loin.">
        Juristes validés par notre équipe. Depuis un rapport, partagez votre analyse avec l'un d'eux pour qu'il la relise et l'annote.
      </PageHeader>
      <div className="mx-auto max-w-6xl px-5 py-10 sm:px-8">
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField id="specialty" label="Spécialité" placeholder="Droit social" value={q.specialty} onChange={(e) => setQ({ ...q, specialty: e.target.value })} />
          <TextField id="city" label="Ville" placeholder="Paris" value={q.city} onChange={(e) => setQ({ ...q, city: e.target.value })} />
        </div>
        {error && <Alert className="mt-6" tone={error.isNetwork ? "offline" : "error"}>{error.message}</Alert>}
        <div className="mt-8">
          {!items && !error && <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-40" />)}</div>}
          {items?.length === 0 && <EmptyState title="Aucun juriste trouvé">Modifiez la recherche, ou revenez plus tard.</EmptyState>}
          {items && items.length > 0 && (
            <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {items.map((l) => (
                <li key={l.id} className="rounded-xl border border-ink-200/80 bg-white p-6">
                  <div className="flex h-12 w-12 items-center justify-center rounded-full bg-ink-900 font-serif text-lg text-gold-400">
                    {l.full_name.replace(/^Me\s+/, "").split(" ").map((p) => p[0]).slice(0, 2).join("")}
                  </div>
                  <p className="mt-4 font-serif text-xl text-ink-900">{l.full_name}</p>
                  <p className="mt-2 flex items-center gap-2 text-sm text-ink-600"><Scale className="h-4 w-4 text-gold-600" />{l.specialty || "Droit du travail"}</p>
                  {l.city && <p className="mt-1 flex items-center gap-2 text-sm text-ink-600"><MapPin className="h-4 w-4 text-gold-600" />{l.city}</p>}
                  <a href={`mailto:${l.email}`} className="mt-4 inline-flex items-center gap-2 text-sm font-medium text-gold-700 hover:underline">
                    <Mail className="h-4 w-4" /> {l.email}
                  </a>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}

export default function JuristesPage() {
  return <RequireAuth roles={["client", "admin"]}><Directory /></RequireAuth>;
}
