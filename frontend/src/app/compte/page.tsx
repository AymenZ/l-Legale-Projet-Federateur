"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import * as authApi from "@/api/auth";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/layout/PageHeader";
import { RequireAuth } from "@/components/layout/RequireAuth";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";
import { Card } from "@/components/ui/Misc";
import { useAuth } from "@/context/AuthContext";
import { formatDateTime } from "@/lib/format";
import { ROLE_LABEL } from "@/lib/labels";

function Account() {
  const { user, reload, logout } = useAuth();
  const router = useRouter();
  const [name, setName] = useState(user?.full_name ?? "");
  const [pw, setPw] = useState({ current: "", next: "" });
  const [delPw, setDelPw] = useState("");
  const [msg, setMsg] = useState<{ tone: "success" | "error"; text: string; section: string } | null>(null);

  async function run(section: string, fn: () => Promise<unknown>, ok: string) {
    setMsg(null);
    try { await fn(); setMsg({ tone: "success", text: ok, section }); }
    catch (e) {
      const err = e as ApiError;
      setMsg({ tone: "error", text: err.fieldErrors[0]?.message.replace(/^Value error, /, "") ?? err.message, section });
    }
  }
  const note = (s: string) => msg?.section === s && <Alert tone={msg.tone} className="mb-4">{msg.text}</Alert>;
  if (!user) return null;

  return (
    <>
      <PageHeader eyebrow="Mon compte" title={user.full_name}>
        {ROLE_LABEL[user.role]} · {user.email}{user.last_login_at && ` · dernière connexion le ${formatDateTime(user.last_login_at)}`}
      </PageHeader>
      <div className="mx-auto grid max-w-5xl gap-6 px-5 py-10 sm:px-8 lg:grid-cols-2">
        <Card className="p-6">
          <h2 className="font-serif text-2xl">Profil</h2>
          <div className="mt-4">{note("profile")}</div>
          <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); run("profile", async () => { await authApi.updateMe(name); await reload(); }, "Profil mis à jour."); }}>
            <TextField id="name" label="Nom complet" value={name} onChange={(e) => setName(e.target.value)} />
            <Button type="submit">Enregistrer</Button>
          </form>
        </Card>
        <Card className="p-6">
          <h2 className="font-serif text-2xl">Mot de passe</h2>
          <p className="mt-1 text-sm text-ink-500">Toutes vos sessions seront fermées : il faudra vous reconnecter.</p>
          <div className="mt-4">{note("password")}</div>
          <form className="space-y-4" onSubmit={(e) => {
            e.preventDefault();
            run("password", async () => { await authApi.changePassword(pw.current, pw.next); await logout(); router.push("/connexion"); }, "Mot de passe modifié.");
          }}>
            <TextField id="current" label="Mot de passe actuel" type="password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} />
            <TextField id="next" label="Nouveau mot de passe" type="password" autoComplete="new-password" hint="10 caractères minimum, avec lettres et chiffres."
                       value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} />
            <Button type="submit" disabled={!pw.current || !pw.next}>Changer le mot de passe</Button>
          </form>
        </Card>
        <Card className="border-red-200 p-6 lg:col-span-2">
          <h2 className="font-serif text-2xl text-red-800">Supprimer mon compte</h2>
          <p className="mt-1 text-sm text-ink-600">Suppression définitive de votre compte, de vos contrats, fichiers et analyses. Cette action est irréversible.</p>
          <div className="mt-4">{note("delete")}</div>
          <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => {
            e.preventDefault();
            if (!confirm("Supprimer définitivement votre compte et toutes vos données ?")) return;
            run("delete", async () => { await authApi.deleteAccount(delPw); await logout(); router.push("/"); }, "Compte supprimé.");
          }}>
            <TextField id="delpw" label="Confirmez avec votre mot de passe" type="password" value={delPw} onChange={(e) => setDelPw(e.target.value)} className="min-w-64 flex-1" />
            <Button type="submit" variant="danger" disabled={!delPw}>Supprimer définitivement</Button>
          </form>
        </Card>
      </div>
    </>
  );
}

export default function ComptePage() {
  return <RequireAuth><Account /></RequireAuth>;
}
