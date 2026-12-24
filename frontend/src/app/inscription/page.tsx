"use client";

import { Briefcase, UserRound } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { ApiError } from "@/api/client";
import { AuthShell } from "@/components/auth/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { homeFor, useAuth } from "@/context/AuthContext";
import { cx } from "@/lib/format";

type Errors = Partial<Record<"full_name" | "email" | "password" | "confirm" | "form", string>>;

/** Même politique que le backend : retour immédiat, sans attendre l'API. */
function checkPassword(pw: string, email: string): string | undefined {
  if (pw.length < 10) return "Au moins 10 caractères.";
  if (!/[A-Za-zÀ-ÿ]/.test(pw) || !/\d/.test(pw)) return "Au moins une lettre et un chiffre.";
  const local = email.split("@")[0]?.toLowerCase() ?? "";
  if (local.length >= 4 && pw.toLowerCase().includes(local)) return "Ne doit pas contenir votre adresse e-mail.";
}

function RegisterForm() {
  const { register, login } = useAuth();
  const router = useRouter();
  const [role, setRole] = useState<"client" | "juriste">(useSearchParams().get("role") === "juriste" ? "juriste" : "client");
  const [form, setForm] = useState({ full_name: "", email: "", password: "", confirm: "", specialty: "", city: "" });
  const [errors, setErrors] = useState<Errors>({});
  const [loading, setLoading] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm((f) => ({ ...f, [k]: e.target.value }));

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const local: Errors = {};
    if (form.full_name.trim().length < 2) local.full_name = "Indiquez votre nom.";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) local.email = "Adresse e-mail invalide.";
    local.password = checkPassword(form.password, form.email);
    if (form.confirm !== form.password) local.confirm = "Les mots de passe ne correspondent pas.";
    if (Object.values(local).some(Boolean)) return setErrors(local);

    setErrors({});
    setLoading(true);
    try {
      await register({
        email: form.email.trim(), password: form.password, full_name: form.full_name.trim(), role,
        ...(role === "juriste" ? { specialty: form.specialty || undefined, city: form.city || undefined } : {}),
      });
      const user = await login(form.email.trim(), form.password);
      router.replace(homeFor(user));
    } catch (err) {
      const e = err instanceof ApiError ? err : new ApiError("Inscription impossible.", 0, "unknown");
      const next: Errors = { form: e.message };
      for (const fe of e.fieldErrors) {
        if (fe.field in form) next[fe.field as keyof Errors] = fe.message.replace(/^Value error, /, "");
      }
      if (e.status === 409) next.email = "Un compte existe déjà avec cette adresse.";
      setErrors(next);
    } finally {
      setLoading(false);
    }
  }

  const roleBtn = (r: "client" | "juriste", Icon: React.ElementType, title: string, text: string) => (
    <button type="button" onClick={() => setRole(r)} aria-pressed={role === r}
            className={cx("flex flex-1 items-start gap-3 rounded-lg border p-4 text-left transition",
              role === r ? "border-ink-900 bg-white shadow-sm" : "border-ink-200 bg-white/50 hover:border-ink-400")}>
      <Icon className={cx("mt-0.5 h-5 w-5", role === r ? "text-gold-600" : "text-ink-400")} />
      <span><span className="block font-medium text-ink-900">{title}</span><span className="text-xs text-ink-500">{text}</span></span>
    </button>
  );

  return (
    <form onSubmit={onSubmit} className="space-y-5" noValidate>
      {errors.form && <Alert tone="error">{errors.form}</Alert>}
      <div className="flex gap-3">
        {roleBtn("client", UserRound, "Client", "Salarié ou employeur")}
        {roleBtn("juriste", Briefcase, "Juriste", "Validé par un admin")}
      </div>
      <TextField id="full_name" label="Nom complet" autoComplete="name" value={form.full_name} onChange={set("full_name")} error={errors.full_name} />
      <TextField id="email" label="Adresse e-mail" type="email" autoComplete="email" value={form.email} onChange={set("email")} error={errors.email} />
      <TextField id="password" label="Mot de passe" type="password" autoComplete="new-password" value={form.password}
                 onChange={set("password")} error={errors.password} hint="10 caractères minimum, avec au moins une lettre et un chiffre." />
      <TextField id="confirm" label="Confirmer le mot de passe" type="password" autoComplete="new-password"
                 value={form.confirm} onChange={set("confirm")} error={errors.confirm} />
      {role === "juriste" && (
        <div className="grid gap-4 rounded-lg border border-gold-200 bg-gold-100/50 p-4 sm:grid-cols-2">
          <TextField id="specialty" label="Spécialité" placeholder="Droit social" value={form.specialty} onChange={set("specialty")} />
          <TextField id="city" label="Ville" placeholder="Paris" value={form.city} onChange={set("city")} />
          <p className="text-xs text-ink-600 sm:col-span-2">
            Votre compte sera actif tout de suite, mais vos fonctionnalités de juriste s'ouvriront après validation par un administrateur.
          </p>
        </div>
      )}
      <Button type="submit" variant="dark" size="lg" className="w-full" loading={loading}>
        {loading ? "Création du compte…" : "Créer mon compte"}
      </Button>
      <p className="text-center text-sm text-ink-500">
        Déjà inscrit ? <Link href="/connexion" className="font-medium text-gold-700 underline-offset-4 hover:underline">Se connecter</Link>
      </p>
    </form>
  );
}

export default function RegisterPage() {
  return (
    <AuthShell title="Créer un compte" subtitle="Analysez vos contrats de travail en quelques minutes.">
      <Suspense><RegisterForm /></Suspense>
    </AuthShell>
  );
}
