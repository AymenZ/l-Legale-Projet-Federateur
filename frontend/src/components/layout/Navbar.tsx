"use client";

import { ChevronDown, LogOut, Menu, UserRound, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { buttonClass } from "@/components/ui/Button";
import { useAuth } from "@/context/AuthContext";
import { cx } from "@/lib/format";
import { ROLE_LABEL } from "@/lib/labels";

/** Barre de navigation : transparente au-dessus des photos (accueil), puis sombre au défilement. */
export function Navbar() {
  const { user, status, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  useEffect(() => { setOpen(false); setMenu(false); }, [pathname]);

  const links = [
    { href: "/", label: "Accueil", show: true },
    { href: "/#fonctionnement", label: "Fonctionnement", show: !user },
    { href: "/analyse", label: "Analyser", show: !!user },
    { href: "/historique", label: "Historique", show: !!user },
    { href: "/juristes", label: "Juristes", show: user?.role === "client" || user?.role === "admin" },
    { href: "/espace-juriste", label: "Espace juriste", show: user?.role === "juriste" },
    { href: "/admin", label: "Administration", show: user?.role === "admin" },
  ].filter((l) => l.show);

  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : !href.includes("#") && (pathname === href || pathname.startsWith(`${href}/`));

  return (
    <header className={cx("fixed inset-x-0 top-0 z-50 transition-colors duration-300",
      scrolled || open ? "bg-ink-950/92 shadow-lg shadow-black/10 backdrop-blur" : "bg-transparent")}>
      <nav className="mx-auto flex h-18 max-w-7xl items-center justify-between px-5 sm:px-8" aria-label="Navigation principale">
        <Link href="/" className="font-serif text-2xl tracking-wide text-white">
          i-légale<sup className="ml-0.5 text-xs">®</sup>
        </Link>

        <ul className="hidden items-center gap-9 md:flex">
          {links.map((l) => (
            <li key={l.href}>
              <Link href={l.href} className={cx("text-[15px] font-medium transition-colors",
                isActive(l.href) ? "text-white" : "text-white/70 hover:text-white")}>
                {l.label}
              </Link>
            </li>
          ))}
        </ul>

        <div className="hidden items-center gap-3 md:flex">
          {status === "loading" ? null : user ? (
            <div className="relative">
              <button onClick={() => setMenu((m) => !m)} aria-expanded={menu}
                      className="flex items-center gap-2 rounded-md border border-white/25 px-3.5 py-2 text-sm text-white hover:bg-white/10">
                <UserRound className="h-4 w-4" />
                <span className="max-w-40 truncate">{user.full_name}</span>
                <ChevronDown className="h-4 w-4 opacity-70" />
              </button>
              {menu && (
                <div className="absolute right-0 mt-2 w-60 overflow-hidden rounded-lg border border-ink-200 bg-white py-1 text-sm shadow-xl animate-fade-in">
                  <p className="border-b border-ink-100 px-4 py-2.5 text-xs text-ink-500">
                    {ROLE_LABEL[user.role]} · {user.email}
                  </p>
                  <Link href="/compte" className="block px-4 py-2.5 text-ink-700 hover:bg-paper">Mon compte</Link>
                  <button onClick={() => { router.push("/"); void logout(); }}
                          className="flex w-full items-center gap-2 px-4 py-2.5 text-left text-red-700 hover:bg-red-50">
                    <LogOut className="h-4 w-4" /> Se déconnecter
                  </button>
                </div>
              )}
            </div>
          ) : (
            <>
              <Link href="/connexion" className="text-[15px] font-medium text-white/80 hover:text-white">Connexion</Link>
              <Link href="/inscription" className={buttonClass({ variant: "light", size: "md" })}>Créer un compte</Link>
            </>
          )}
        </div>

        <button className="text-white md:hidden" onClick={() => setOpen((o) => !o)} aria-label="Menu" aria-expanded={open}>
          {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </nav>

      {open && (
        <div className="border-t border-white/10 px-5 pb-6 md:hidden">
          <ul className="space-y-1 pt-3">
            {links.map((l) => (
              <li key={l.href}><Link href={l.href} className="block py-2.5 text-white/85">{l.label}</Link></li>
            ))}
          </ul>
          <div className="mt-4 flex gap-3">
            {user ? (
              <>
                <Link href="/compte" className={buttonClass({ variant: "outlineLight", size: "sm" })}>Mon compte</Link>
                <button onClick={() => { router.push("/"); void logout(); }}
                        className={buttonClass({ variant: "light", size: "sm" })}>Se déconnecter</button>
              </>
            ) : (
              <>
                <Link href="/connexion" className={buttonClass({ variant: "outlineLight", size: "sm" })}>Connexion</Link>
                <Link href="/inscription" className={buttonClass({ variant: "light", size: "sm" })}>Créer un compte</Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
