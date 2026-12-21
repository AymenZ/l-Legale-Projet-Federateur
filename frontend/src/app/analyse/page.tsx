"use client";

import { RotateCcw } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { SYNC_MAX_CHARS, analyze, uploadContract, waitForAnalysis } from "@/api/analyses";
import { ApiError } from "@/api/client";
import type { AnalysisDetail } from "@/api/types";
import { AnalysisProgress } from "@/components/analysis/AnalysisProgress";
import { ClauseList } from "@/components/analysis/ClauseList";
import { type AnalysisInput, InputForm } from "@/components/analysis/InputForm";
import { ResultCard } from "@/components/analysis/ResultCard";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { Button, buttonClass } from "@/components/ui/Button";
import { useAuth } from "@/context/AuthContext";

/** Les 4 états imposés par la consigne : idle → loading → success | error. */
type Status = "idle" | "loading" | "success" | "error";

function Console() {
  const { user } = useAuth();
  const [status, setStatus] = useState<Status>("idle");
  const [phase, setPhase] = useState<"uploading" | "analyzing">("analyzing");
  const [background, setBackground] = useState(false);
  const [result, setResult] = useState<AnalysisDetail | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const abortRef = useRef<AbortController | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => () => abortRef.current?.abort(), []); // arrêt de l'attente si l'on quitte la page

  async function handleSubmit(input: AnalysisInput) {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setStatus("loading");
    setError(null);
    setFieldErrors({});
    setResult(null);

    try {
      let analysisId: string;
      if (input.kind === "file") {
        setBackground(true);
        setPhase("uploading");
        let contractId: string;
        try {
          contractId = (await uploadContract(input.title, input.file)).id;
        } catch (err) {
          // Contrat déjà déposé : on réutilise celui qui existe.
          if (err instanceof ApiError && err.status === 409 && err.existingId) contractId = err.existingId;
          else throw err;
        }
        setPhase("analyzing");
        analysisId = (await analyze({ contract_id: contractId })).id;
      } else {
        const synchronous = input.text.trim().length <= SYNC_MAX_CHARS;
        setBackground(!synchronous);
        setPhase("analyzing");
        const res = await analyze({ title: input.title, text: input.text, synchronous });
        if (synchronous) {
          finish(res as AnalysisDetail);
          return;
        }
        analysisId = res.id;
      }
      finish(await waitForAnalysis(analysisId, controller.signal));
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      const e = err instanceof ApiError ? err : new ApiError((err as Error).message || "Erreur inattendue.", 0, "unknown");
      if (e.status === 422 && e.fieldErrors.length) {
        setFieldErrors(Object.fromEntries(e.fieldErrors.map((f) => [f.field || "text", f.message.replace(/^Value error, /, "")])));
      }
      setError(e);
      setStatus("error");
    }
  }

  function finish(analysis: AnalysisDetail) {
    if (analysis.status === "failed") {
      setError(new ApiError(analysis.error_message || "L'analyse a échoué.", 0, "analysis_failed"));
      setStatus("error");
      return;
    }
    setResult(analysis);
    setStatus("success");
    setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  }

  return (
    <>
      <PageHeader eyebrow="Analyse de contrat" title="Vérifiez votre contrat, clause par clause.">
        Collez un contrat ou une clause, ou déposez un fichier. Chaque verdict s'appuie sur les articles du Code du travail en vigueur.
      </PageHeader>

      <div className="mx-auto max-w-5xl px-5 py-10 sm:px-8 sm:py-14">
        {status !== "success" && (
          <InputForm onSubmit={handleSubmit} isLoading={status === "loading"} serverErrors={fieldErrors} />
        )}

        {status === "error" && error && (
          <Alert className="mt-6" tone={error.isNetwork ? "offline" : "error"}
                 title={error.isNetwork ? "Serveur injoignable" : error.status === 422 ? "Données refusées" : "L'analyse n'a pas abouti"}
                 action={<Button variant="outline" size="sm" onClick={() => { setStatus("idle"); setError(null); }}>Fermer</Button>}>
            {error.message}
          </Alert>
        )}

        {status === "loading" && <div className="mt-8"><AnalysisProgress phase={phase} background={background} /></div>}

        {status === "success" && result && (
          <div ref={resultRef} className="scroll-mt-24">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <h2 className="font-serif text-3xl text-ink-900">Résultat</h2>
              <div className="flex gap-3">
                <Link href={`/analyses/${result.id}`} className={buttonClass({ variant: "outline", size: "sm" })}>Ouvrir le rapport</Link>
                <Button variant="dark" size="sm" onClick={() => { setStatus("idle"); setResult(null); }}>
                  <RotateCcw className="h-4 w-4" /> Nouvelle analyse
                </Button>
              </div>
            </div>
            <ResultCard analysis={result} showShareHint={user?.role === "client"} />
            <ClauseList analysis={result} />
          </div>
        )}
      </div>
    </>
  );
}

export default function AnalysePage() {
  return <RequireAuth><Console /></RequireAuth>;
}
