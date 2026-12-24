"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { ApiError } from "@/api/client";
import { AuthShell } from "@/components/auth/AuthShell";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { homeFor, useAuth } from "@/context/AuthContext";

function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const next = useSearchParams().get("next");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [error, setError] = useState<ApiError | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setStatus("loading");
    setError(null);
    try {
      const user = await login(email.trim(), password);
      // `next` n'accepte qu'un chemin interne (pas de redirection vers un autre site).
      router.replace(next && next.startsWith("/") && !next.startsWith("//") ? next : homeFor(user));
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError("Connexion impossible.", 0, "unknown"));
      setStatus("error");
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5" noValidate>
      {error && (
        <Alert tone={error.isNetwork ? "offline" : error.status === 429 ? "warning" : "error"}
               title={error.status === 401 ? "Identifiants incorrects" : undefined}>
          {error.message}
        </Alert>
      )}
      <TextField id="email" label="Adresse e-mail" type="email" autoComplete="email" required
                 value={email} onChange={(e) => setEmail(e.target.value)} />
      <TextField id="password" label="Mot de passe" type="password" autoComplete="current-password" required
                 value={password} onChange={(e) => setPassword(e.target.value)} />
      <Button type="submit" variant="dark" size="lg" className="w-full" loading={status === "loading"}
              disabled={!email || !password}>
        {status === "loading" ? "Connexion…" : "Se connecter"}
      </Button>
      <p className="text-center text-sm text-ink-500">
        Pas encore de compte ?{" "}
        <Link href="/inscription" className="font-medium text-gold-700 underline-offset-4 hover:underline">Créer un compte</Link>
      </p>
    </form>
  );
}

export default function LoginPage() {
  return (
    <AuthShell title="Connexion" subtitle="Accédez à vos analyses de contrats.">
      <Suspense><LoginForm /></Suspense>
    </AuthShell>
  );
}
