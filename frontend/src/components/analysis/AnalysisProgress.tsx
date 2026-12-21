"use client";

import { Check } from "lucide-react";
import { useEffect, useState } from "react";

import { Skeleton } from "@/components/ui/Misc";
import { Spinner } from "@/components/ui/Spinner";
import { cx } from "@/lib/format";

const STEPS = [
  { label: "Lecture et découpage du contrat en clauses", after: 0 },
  { label: "Recherche des articles du Code du travail", after: 2 },
  { label: "Raisonnement du modèle, clause par clause", after: 4 },
  { label: "Vérification des citations et rédaction du rapport", after: 0 },
];

/** État « loading » : jamais d'effet tunnel (consigne) — étapes, chronomètre et squelette du rapport. */
export function AnalysisProgress({ phase, background }: { phase: "uploading" | "analyzing"; background: boolean }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, []);
  const current = phase === "uploading" ? 0 : seconds < 2 ? 0 : seconds < 4 ? 1 : 2;

  return (
    <div className="animate-fade-in" role="status" aria-live="polite">
      <div className="rounded-xl border border-ink-200/80 bg-white p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Spinner className="h-5 w-5 text-gold-600" />
            <p className="font-serif text-2xl text-ink-900">
              {phase === "uploading" ? "Envoi du fichier…" : "Analyse en cours par le modèle…"}
            </p>
          </div>
          <span className="rounded-full bg-ink-100 px-3 py-1 font-mono text-sm text-ink-600">{seconds} s</span>
        </div>
        <ol className="mt-6 space-y-3">
          {STEPS.map((s, i) => (
            <li key={s.label} className={cx("flex items-center gap-3 text-sm", i <= current ? "text-ink-800" : "text-ink-400")}>
              <span className={cx("flex h-6 w-6 items-center justify-center rounded-full border",
                i < current ? "border-emerald-500 bg-emerald-500 text-white" : i === current ? "border-gold-500 text-gold-600" : "border-ink-200")}>
                {i < current ? <Check className="h-3.5 w-3.5" /> : i === current ? <Spinner className="h-3 w-3" /> : i + 1}
              </span>
              {s.label}
            </li>
          ))}
        </ol>
        <p className="mt-6 text-xs text-ink-500">
          {background
            ? "Contrat complet : environ 5 secondes par clause. Vous pouvez quitter la page, l'analyse continue et apparaîtra dans votre historique."
            : "Texte court : le résultat arrive en quelques secondes."}
        </p>
      </div>
      <div className="mt-6 space-y-4" aria-hidden="true">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-20 w-full" />
      </div>
    </div>
  );
}
