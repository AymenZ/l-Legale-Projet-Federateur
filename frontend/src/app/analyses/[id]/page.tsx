"use client";

import { MessageSquarePlus, Share2, Trash2, UserMinus } from "lucide-react";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import * as api from "@/api/analyses";
import { ApiError } from "@/api/client";
import { directory } from "@/api/lawyers";
import type { AnalysisDetail, LawyerEntry, Share } from "@/api/types";
import { AnalysisProgress } from "@/components/analysis/AnalysisProgress";
import { ClauseList } from "@/components/analysis/ClauseList";
import { ResultCard } from "@/components/analysis/ResultCard";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Select, TextArea } from "@/components/ui/Field";
import { Card } from "@/components/ui/Misc";
import { PageLoader } from "@/components/ui/Spinner";
import { useAuth } from "@/context/AuthContext";
import { formatDate } from "@/lib/format";

/** Formulaire d'annotation d'un juriste (sur une clause ou sur toute l'analyse). */
function AnnotationForm({ analysisId, clauseId, onDone }: { analysisId: string; clauseId?: string; onDone: () => void }) {
  const [body, setBody] = useState("");
  const [decision, setDecision] = useState<"" | "valide" | "conteste">("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  return (
    <form className="space-y-3 rounded-lg border border-sky-200 bg-sky-50/60 p-4"
          onSubmit={async (e) => {
            e.preventDefault();
            if (body.trim().length < 5) return setError("Au moins 5 caractères.");
            setLoading(true);
            setError(null);
            try {
              await api.addAnnotation(analysisId, body.trim(), clauseId, decision || null);
              setBody("");
              setDecision("");
              onDone();
            } catch (err) {
              setError((err as ApiError).message);
            } finally {
              setLoading(false);
            }
          }}>
      <TextArea id={`note-${clauseId ?? "global"}`} label={clauseId ? "Votre avis sur cette clause" : "Votre avis sur l'analyse"}
                rows={3} value={body} onChange={(e) => setBody(e.target.value)} error={error ?? undefined} />
      <div className="flex flex-wrap items-end gap-3">
        <Select id={`decision-${clauseId ?? "global"}`} label="Décision" value={decision}
                onChange={(e) => setDecision(e.target.value as typeof decision)} className="w-56">
          <option value="">Simple commentaire</option>
          <option value="valide">Je valide le verdict</option>
          <option value="conteste">Je conteste le verdict</option>
        </Select>
        <Button type="submit" size="md" loading={loading}><MessageSquarePlus className="h-4 w-4" /> Publier</Button>
      </div>
    </form>
  );
}

/** Partage avec un juriste (propriétaire de l'analyse). */
function SharePanel({ analysis }: { analysis: AnalysisDetail }) {
  const [shares, setShares] = useState<Share[]>([]);
  const [lawyers, setLawyers] = useState<LawyerEntry[]>([]);
  const [choice, setChoice] = useState("");
  const [error, setError] = useState<string | null>(null);
  const reload = useCallback(() => api.listShares(analysis.id).then(setShares).catch(() => {}), [analysis.id]);

  useEffect(() => {
    reload();
    directory().then(setLawyers).catch(() => setLawyers([]));
  }, [reload]);

  const available = lawyers.filter((l) => !shares.some((s) => s.lawyer_id === l.id));
  return (
    <Card className="p-6" >
      <h2 id="partage" className="flex scroll-mt-24 items-center gap-2 font-serif text-2xl text-ink-900"><Share2 className="h-5 w-5 text-gold-600" /> Partager avec un juriste</h2>
      <p className="mt-1 text-sm text-ink-500">Le juriste choisi pourra lire ce rapport et l'annoter. Vous pouvez retirer l'accès à tout moment.</p>
      {error && <Alert tone="error" className="mt-4">{error}</Alert>}
      {analysis.status !== "success" ? (
        <p className="mt-4 text-sm text-ink-500">Disponible une fois l'analyse terminée.</p>
      ) : (
        <form className="mt-4 flex flex-wrap items-end gap-3" onSubmit={async (e) => {
          e.preventDefault();
          if (!choice) return;
          setError(null);
          try { await api.shareAnalysis(analysis.id, choice); setChoice(""); reload(); }
          catch (err) { setError((err as ApiError).message); }
        }}>
          <Select id="lawyer" label="Juriste de l'annuaire" value={choice} onChange={(e) => setChoice(e.target.value)} className="min-w-64 flex-1">
            <option value="">{available.length ? "Choisir un juriste…" : "Aucun juriste disponible"}</option>
            {available.map((l) => <option key={l.id} value={l.id}>{l.full_name}{l.specialty ? ` — ${l.specialty}` : ""}{l.city ? ` (${l.city})` : ""}</option>)}
          </Select>
          <Button type="submit" disabled={!choice}>Partager</Button>
        </form>
      )}
      {shares.length > 0 && (
        <ul className="mt-5 divide-y divide-ink-100 rounded-lg border border-ink-200">
          {shares.map((s) => (
            <li key={s.lawyer_id} className="flex items-center justify-between gap-3 px-4 py-3 text-sm">
              <span><span className="font-medium text-ink-900">{s.lawyer_name}</span> <span className="text-ink-500">· {s.lawyer_email} · depuis le {formatDate(s.created_at)}</span></span>
              <Button variant="ghost" size="sm" onClick={async () => { await api.unshareAnalysis(analysis.id, s.lawyer_id); reload(); }}>
                <UserMinus className="h-4 w-4" /> Retirer
              </Button>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function Report() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const router = useRouter();
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  const load = useCallback(() => api.getAnalysis(id).then(setAnalysis).catch((e) => setError(e)), [id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (analysis?.status !== "pending") return;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [analysis?.status, load]);

  if (error) {
    return <div className="mx-auto max-w-3xl px-5 pb-24 pt-32"><Alert tone={error.isNetwork ? "offline" : "error"} title="Rapport indisponible">{error.message}</Alert></div>;
  }
  if (!analysis || !user) return <div className="pt-18"><PageLoader /></div>;

  // « shared » : un juriste lit l'analyse d'un client qui la lui a partagée ; il peut l'annoter.
  const isLawyerReader = analysis.access === "shared";
  const isOwner = analysis.access === "owner";
  const generalNotes = analysis.annotations.filter((a) => !a.clause_analysis_id);

  return (
    <>
      <PageHeader eyebrow="Rapport d'analyse" title={analysis.contract_title}>
        Analyse du {formatDate(analysis.created_at)}
      </PageHeader>
      <div className="mx-auto max-w-5xl px-5 py-10 sm:px-8">
        {analysis.status === "pending" && <AnalysisProgress phase="analyzing" background />}
        {analysis.status === "failed" && <Alert tone="error" title="L'analyse a échoué">{analysis.error_message}</Alert>}
        {analysis.status === "success" && (
          <>
            <ResultCard analysis={analysis} />
            <ClauseList analysis={analysis}
                        renderFooter={(clauseId) => isLawyerReader ? <AnnotationForm analysisId={analysis.id} clauseId={clauseId} onDone={load} /> : null} />
          </>
        )}

        <div className="mt-10 grid gap-6">
          {(generalNotes.length > 0 || isLawyerReader) && analysis.status === "success" && (
            <Card className="p-6">
              <h2 className="font-serif text-2xl text-ink-900">Avis des juristes</h2>
              <ul className="mt-4 space-y-3">
                {generalNotes.map((a) => (
                  <li key={a.id} className="rounded-lg border border-sky-200 bg-sky-50 p-4 text-sm">
                    <p className="font-semibold text-ink-900">{a.author_name} <span className="font-normal text-ink-500">· {formatDate(a.created_at)}</span></p>
                    <p className="mt-1 text-ink-700">{a.body}</p>
                  </li>
                ))}
                {generalNotes.length === 0 && <li className="text-sm text-ink-500">Aucun avis général pour le moment.</li>}
              </ul>
              {isLawyerReader && <div className="mt-4"><AnnotationForm analysisId={analysis.id} onDone={load} /></div>}
            </Card>
          )}

          {isOwner && <SharePanel analysis={analysis} />}

          {isOwner && (
            <div className="flex justify-end">
              <Button variant="ghost" className="text-red-700 hover:bg-red-50" onClick={async () => {
                if (!confirm("Supprimer définitivement cette analyse ?")) return;
                await api.deleteAnalysis(analysis.id);
                router.push("/historique");
              }}>
                <Trash2 className="h-4 w-4" /> Supprimer cette analyse
              </Button>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

export default function AnalysisReportPage() {
  return <RequireAuth><Report /></RequireAuth>;
}
