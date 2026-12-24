/**
 * Client HTTP central : le SEUL endroit qui appelle `fetch` (aucune URL en dur dans les composants).
 *
 * - URL de base : NEXT_PUBLIC_API_URL (.env.local). Vide en production : même adresse que le site, voir next.config.ts.
 * - Token d'accès gardé en mémoire uniquement (jamais dans localStorage).
 * - Refresh token dans un cookie httpOnly posé par le backend : illisible ici, envoyé grâce à
 *   `credentials: "include"`. Sur un 401, une seule tentative de renouvellement, puis la requête est rejouée.
 * - Toutes les erreurs deviennent des `ApiError` avec un message en français prêt à afficher.
 */

export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const API = `${API_BASE_URL}/api/v1`;
const DEFAULT_TIMEOUT_MS = 30_000;

export interface FieldError {
  field: string;
  message: string;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number, // 0 = réseau injoignable ou délai dépassé
    public code: string,
    public fieldErrors: FieldError[] = [],
    public existingId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }

  get isNetwork() {
    return this.code === "network" || this.code === "timeout";
  }
}

// --------------------------------------------------------------------------- session
let accessToken: string | null = null;
let onSessionExpired: (() => void) | null = null;
let refreshing: Promise<boolean> | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function setSessionExpiredHandler(handler: (() => void) | null) {
  onSessionExpired = handler;
}

/** Échange le cookie de refresh contre un nouveau token d'accès. Partagé si plusieurs requêtes échouent en même temps. */
export function refreshAccessToken(): Promise<boolean> {
  if (!refreshing) {
    refreshing = (async () => {
      try {
        const res = await fetch(`${API}/auth/refresh`, { method: "POST", credentials: "include" });
        if (!res.ok) return false;
        const data = await res.json();
        accessToken = data.access_token;
        return true;
      } catch {
        return false;
      } finally {
        setTimeout(() => (refreshing = null), 0);
      }
    })();
  }
  return refreshing;
}

// --------------------------------------------------------------------------- requêtes
export interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  json?: unknown;
  form?: FormData;
  urlencoded?: Record<string, string>;
  query?: Record<string, string | number | boolean | undefined | null>;
  auth?: boolean;
  timeoutMs?: number;
  signal?: AbortSignal;
}

const FRIENDLY: Record<number, string> = {
  401: "Votre session a expiré : reconnectez-vous.",
  403: "Vous n'avez pas accès à cette fonctionnalité.",
  404: "Élément introuvable.",
  413: "Fichier trop volumineux.",
  429: "Trop de tentatives : patientez quelques minutes.",
  500: "Erreur interne du serveur.",
  503: "Le service d'analyse est indisponible pour le moment.",
  504: "Le service d'analyse a mis trop de temps à répondre.",
};

function buildUrl(path: string, query?: RequestOptions["query"]) {
  const url = new URL(`${API}${path}`, window.location.origin);
  Object.entries(query ?? {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, String(v));
  });
  return url.toString();
}

function unreachable() {
  return new ApiError(
    "Serveur inaccessible : réessayez dans une minute. En local, vérifiez que le backend est démarré (port 8000).",
    0,
    "network",
  );
}

async function send(path: string, opts: RequestOptions): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json" };
  let body: BodyInit | undefined;
  if (opts.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.json);
  } else if (opts.urlencoded) {
    body = new URLSearchParams(opts.urlencoded);
  } else if (opts.form) {
    body = opts.form; // le navigateur pose lui-même le Content-Type multipart
  }
  if (opts.auth !== false && accessToken) headers.Authorization = `Bearer ${accessToken}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort("timeout"), opts.timeoutMs ?? DEFAULT_TIMEOUT_MS);
  opts.signal?.addEventListener("abort", () => controller.abort("cancelled"));
  try {
    return await fetch(buildUrl(path, opts.query), {
      method: opts.method ?? (body ? "POST" : "GET"),
      headers,
      body,
      credentials: "include",
      signal: controller.signal,
    });
  } catch {
    if (controller.signal.reason === "timeout") {
      throw new ApiError("Délai dépassé : le serveur n'a pas répondu à temps.", 0, "timeout");
    }
    if (controller.signal.reason === "cancelled") throw new ApiError("Requête annulée.", 0, "cancelled");
    throw unreachable();
  } finally {
    clearTimeout(timer);
  }
}

/** Messages de validation Pydantic (en anglais) traduits pour l'utilisateur. */
function translate(message: string): string {
  const m = message.replace(/^Value error, /, "");
  const rules: [RegExp, (x: RegExpMatchArray) => string][] = [
    [/String should have at least (\d+) characters?/, (x) => `Au moins ${x[1]} caractères requis.`],
    [/String should have at most (\d+) characters?/, (x) => `Au maximum ${x[1]} caractères.`],
    [/Field required/, () => "Champ obligatoire."],
    [/value is not a valid email address.*/, () => "Adresse e-mail invalide."],
    [/Input should be a valid UUID.*/, () => "Identifiant invalide."],
  ];
  for (const [re, fn] of rules) {
    const x = m.match(re);
    if (x) return fn(x);
  }
  return m;
}

async function toApiError(res: Response): Promise<ApiError> {
  let data: { detail?: unknown; code?: string; errors?: FieldError[]; existing_id?: string } = {};
  try {
    data = await res.json();
  } catch {
    // L'API répond toujours en JSON : une erreur 5xx sans JSON vient du relais, qui ne joint pas le backend.
    if (res.status >= 500) return unreachable();
  }
  const detail = typeof data.detail === "string" ? data.detail : FRIENDLY[res.status] ?? `Erreur ${res.status}.`;
  const fieldErrors = (data.errors ?? []).map((e) => ({ field: e.field, message: translate(e.message) }));
  return new ApiError(detail, res.status, data.code ?? String(res.status), fieldErrors, data.existing_id);
}

export async function apiRequest<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  let res = await send(path, opts);
  if (res.status === 401 && opts.auth !== false) {
    if (await refreshAccessToken()) {
      res = await send(path, opts);
    } else {
      accessToken = null;
      onSessionExpired?.();
    }
  }
  if (!res.ok) throw await toApiError(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

/** Adresse directe d'une ressource (ex. téléchargement d'un fichier), à appeler via apiBlob. */
export async function apiBlob(path: string): Promise<Blob> {
  let res = await send(path, {});
  if (res.status === 401 && (await refreshAccessToken())) res = await send(path, {});
  if (!res.ok) throw await toApiError(res);
  return res.blob();
}
