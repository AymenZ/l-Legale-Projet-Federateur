"use client";

import { ClipboardType, FileUp, Upload, X } from "lucide-react";
import { useRef, useState } from "react";

import { SYNC_MAX_CHARS } from "@/api/analyses";
import { Button } from "@/components/ui/Button";
import { TextArea, TextField } from "@/components/ui/Field";
import { Tabs } from "@/components/ui/Misc";
import { cx, formatBytes } from "@/lib/format";

export type AnalysisInput =
  | { kind: "text"; title: string; text: string }
  | { kind: "file"; title: string; file: File };

const MIN_CHARS = 50;
const MAX_CHARS = 60_000;
const MAX_MB = 10;
const SAMPLE = `Article 4 : Période d'essai
Le présent contrat ne deviendra définitif qu'à l'issue d'une période d'essai de huit mois, durant laquelle chacune des parties pourra y mettre fin librement. La salariée est engagée en qualité d'employée administrative.

Article 5 : Durée du travail
La durée hebdomadaire de travail est fixée à 35 heures, réparties du lundi au vendredi.`;

/** Formulaire de saisie : texte collé ou fichier, validation locale avant tout appel réseau. */
export function InputForm({
  onSubmit, isLoading, serverErrors = {},
}: { onSubmit: (input: AnalysisInput) => void; isLoading: boolean; serverErrors?: Record<string, string> }) {
  const [mode, setMode] = useState<"text" | "file">("text");
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const inputRef = useRef<HTMLInputElement>(null);

  const allErrors = { ...serverErrors, ...errors };
  const length = text.trim().length;

  function pickFile(f: File | undefined) {
    if (!f) return;
    const ok = /\.(pdf|docx)$/i.test(f.name);
    if (!ok) return setErrors({ file: "Formats acceptés : PDF (texte) ou Word (.docx)." });
    if (f.size > MAX_MB * 1024 * 1024) return setErrors({ file: `Fichier trop volumineux (maximum ${MAX_MB} Mo).` });
    setErrors({});
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.(pdf|docx)$/i, ""));
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    const local: Record<string, string> = {};
    const t = title.trim() || (mode === "text" ? `Contrat du ${new Date().toLocaleDateString("fr-FR")}` : "");
    if (t.length < 3) local.title = "Donnez un titre d'au moins 3 caractères.";
    // Texte vide : bloqué ici. Texte trop court : c'est l'API qui le refuse (422), message affiché sous le champ.
    if (mode === "text" && length === 0) local.text = "Collez le texte du contrat ou d'une clause.";
    if (mode === "text" && length > MAX_CHARS) local.text = `Texte trop long (maximum ${MAX_CHARS.toLocaleString("fr-FR")} caractères).`;
    if (mode === "file" && !file) local.file = "Choisissez un fichier PDF ou Word.";
    setErrors(local);
    if (Object.keys(local).length) return;
    onSubmit(mode === "text" ? { kind: "text", title: t, text } : { kind: "file", title: t, file: file! });
  }

  return (
    <form onSubmit={submit} className="rounded-xl border border-ink-200/80 bg-white p-6 shadow-sm sm:p-8" noValidate>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <Tabs value={mode} onChange={(m) => { setMode(m); setErrors({}); }}
              tabs={[
                { id: "text", label: <><ClipboardType className="h-4 w-4" /> Coller un texte</> },
                { id: "file", label: <><FileUp className="h-4 w-4" /> Déposer un fichier</> },
              ]} />
        {mode === "text" && (
          <button type="button" onClick={() => { setText(SAMPLE); setTitle("Exemple : CDI employée administrative"); setErrors({}); }}
                  className="text-sm font-medium text-gold-700 underline-offset-4 hover:underline" disabled={isLoading}>
            Remplir avec un exemple
          </button>
        )}
      </div>

      <TextField id="title" label="Titre du contrat" className="mt-6" placeholder="Ex. CDI Sarah Ben Ali"
                 value={title} onChange={(e) => setTitle(e.target.value)} error={allErrors.title} disabled={isLoading} maxLength={255} />

      {mode === "text" ? (
        <TextArea id="text" label="Texte du contrat ou d'une clause" rows={12} className="mt-5"
                  placeholder="Collez ici le contrat de travail, ou seulement les clauses à vérifier…"
                  value={text} onChange={(e) => { setText(e.target.value); if (errors.text) setErrors({}); }}
                  error={allErrors.text} disabled={isLoading}
                  hint={
                    <span className="flex flex-wrap justify-between gap-2">
                      <span>{length.toLocaleString("fr-FR")} caractères (min. {MIN_CHARS})</span>
                      <span>{length <= SYNC_MAX_CHARS
                        ? "Texte court : résultat en quelques secondes."
                        : "Contrat complet : analyse en arrière-plan (environ 5 s par clause)."}</span>
                    </span>
                  } />
      ) : (
        <div className="mt-5">
          <p className="mb-1.5 text-sm font-medium text-ink-700">Fichier</p>
          <div onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
               onDrop={(e) => { e.preventDefault(); setDragging(false); pickFile(e.dataTransfer.files[0]); }}
               className={cx("flex flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-12 text-center transition",
                 dragging ? "border-gold-500 bg-gold-100/60" : allErrors.file ? "border-red-300 bg-red-50/50" : "border-ink-200 bg-paper/60")}>
            {file ? (
              <div className="flex items-center gap-3 rounded-lg border border-ink-200 bg-white px-4 py-3">
                <FileUp className="h-5 w-5 text-gold-600" />
                <span className="text-sm font-medium text-ink-800">{file.name}</span>
                <span className="text-xs text-ink-500">{formatBytes(file.size)}</span>
                <button type="button" onClick={() => setFile(null)} disabled={isLoading} aria-label="Retirer le fichier"
                        className="ml-2 text-ink-400 hover:text-ink-800"><X className="h-4 w-4" /></button>
              </div>
            ) : (
              <>
                <Upload className="h-8 w-8 text-ink-400" />
                <p className="mt-3 text-sm text-ink-700">Glissez votre contrat ici, ou</p>
                <button type="button" onClick={() => inputRef.current?.click()}
                        className="mt-1 text-sm font-semibold text-gold-700 underline-offset-4 hover:underline">parcourez vos fichiers</button>
                <p className="mt-2 text-xs text-ink-500">PDF (texte, non scanné) ou Word .docx · {MAX_MB} Mo maximum</p>
              </>
            )}
            <input ref={inputRef} type="file" accept=".pdf,.docx" className="hidden" onChange={(e) => pickFile(e.target.files?.[0])} />
          </div>
          {allErrors.file && <p className="mt-1.5 text-xs font-medium text-red-700">{allErrors.file}</p>}
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
        <p className="max-w-md text-xs text-ink-500">
          Information juridique non contractuelle, qui ne remplace pas l'avis d'un professionnel.
        </p>
        <Button type="submit" variant="dark" size="lg" loading={isLoading} disabled={isLoading}>
          {isLoading ? "Analyse en cours…" : "Lancer l'analyse"}
        </Button>
      </div>
    </form>
  );
}
