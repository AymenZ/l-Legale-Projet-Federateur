"use client";

import { ShieldAlert } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";

import type { Role } from "@/api/types";
import { ButtonLink } from "@/components/ui/Button";
import { PageLoader } from "@/components/ui/Spinner";
import { homeFor, useAuth } from "@/context/AuthContext";

/** Protège une page : redirige vers la connexion si besoin, et vérifie le rôle.
 *  (Le vrai contrôle d'accès est fait par l'API ; ceci n'est que l'expérience utilisateur.) */
export function RequireAuth({ roles, children }: { roles?: Role[]; children: React.ReactNode }) {
  const { user, status } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous") router.replace(`/connexion?next=${encodeURIComponent(pathname)}`);
  }, [status, router, pathname]);

  if (status !== "authenticated" || !user) return <div className="pt-18"><PageLoader /></div>;
  if (roles && !roles.includes(user.role)) {
    return (
      <div className="mx-auto max-w-lg px-5 pb-24 pt-40 text-center">
        <ShieldAlert className="mx-auto h-10 w-10 text-gold-500" />
        <h1 className="mt-4 font-serif text-3xl">Accès réservé</h1>
        <p className="mt-2 text-ink-500">Cette page n'est pas disponible pour votre profil.</p>
        <ButtonLink href={homeFor(user)} className="mt-6">Retour à mon espace</ButtonLink>
      </div>
    );
  }
  return <>{children}</>;
}
