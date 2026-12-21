"use client";

/**
 * Session de l'utilisateur. Au chargement de l'application, on tente de renouveler le token d'accès
 * grâce au cookie httpOnly (la session survit donc à un rechargement de page sans rien stocker en JS).
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import * as authApi from "@/api/auth";
import { refreshAccessToken, setAccessToken, setSessionExpiredHandler } from "@/api/client";
import type { RegisterPayload, User } from "@/api/types";

type Status = "loading" | "authenticated" | "anonymous";

interface AuthContextValue {
  user: User | null;
  status: Status;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  logout: () => Promise<void>;
  reload: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  const reload = useCallback(async () => {
    try {
      const u = await authApi.me();
      setUser(u);
      setStatus("authenticated");
    } catch {
      setUser(null);
      setStatus("anonymous");
    }
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => {
      setUser(null);
      setStatus("anonymous");
    });
    (async () => {
      if (await refreshAccessToken()) await reload();
      else setStatus("anonymous");
    })();
    return () => setSessionExpiredHandler(null);
  }, [reload]);

  const login = useCallback(async (email: string, password: string) => {
    await authApi.login(email, password);
    const u = await authApi.me();
    setUser(u);
    setStatus("authenticated");
    return u;
  }, []);

  const register = useCallback((payload: RegisterPayload) => authApi.register(payload), []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } finally {
      setAccessToken(null);
      setUser(null);
      setStatus("anonymous");
    }
  }, []);

  const value = useMemo(() => ({ user, status, login, register, logout, reload }), [user, status, login, register, logout, reload]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans <AuthProvider>");
  return ctx;
}

/** Page d'accueil de chaque rôle après connexion. */
export function homeFor(user: User | null): string {
  if (!user) return "/connexion";
  if (user.role === "admin") return "/admin";
  if (user.role === "juriste") return "/espace-juriste";
  return "/analyse";
}
