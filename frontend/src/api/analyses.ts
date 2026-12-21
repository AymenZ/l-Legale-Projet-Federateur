import { apiRequest } from "./client";
import type {
  AnalysisDetail, AnalysisStatus, AnalysisSummary, AnalyzePayload, Annotation, Contract, Page, Share,
} from "./types";

/** Texte court : analyse synchrone (201). Au-delà, tâche de fond (202) suivie par interrogation. */
export const SYNC_MAX_CHARS = 4000;

export async function analyze(payload: AnalyzePayload): Promise<AnalysisDetail | AnalysisSummary> {
  return apiRequest("/analyze", {
    method: "POST",
    json: payload,
    timeoutMs: payload.synchronous ? 150_000 : 30_000,
  });
}

export const getAnalysis = (id: string) => apiRequest<AnalysisDetail>(`/analyses/${id}`);

export const listAnalyses = (params: {
  page?: number; size?: number; status?: AnalysisStatus | ""; date_from?: string; date_to?: string; contract_id?: string;
}) => apiRequest<Page<AnalysisSummary>>("/analyses", { query: params });

export const deleteAnalysis = (id: string) => apiRequest<void>(`/analyses/${id}`, { method: "DELETE" });

/** Attend la fin d'une analyse lancée en tâche de fond (interrogation toutes les 3 s). */
export async function waitForAnalysis(
  id: string, signal: AbortSignal, onTick?: (a: AnalysisDetail) => void, intervalMs = 3000,
): Promise<AnalysisDetail> {
  const deadline = Date.now() + 15 * 60_000;
  while (Date.now() < deadline) {
    const a = await apiRequest<AnalysisDetail>(`/analyses/${id}`, { signal });
    onTick?.(a);
    if (a.status !== "pending") return a;
    await new Promise<void>((resolve, reject) => {
      const t = setTimeout(resolve, intervalMs);
      signal.addEventListener("abort", () => { clearTimeout(t); reject(new DOMException("annulé", "AbortError")); });
    });
  }
  throw new Error("L'analyse prend anormalement longtemps : consultez l'historique plus tard.");
}

// Contrats
export function uploadContract(title: string, file: File) {
  const form = new FormData();
  form.append("title", title);
  form.append("file", file);
  return apiRequest<Contract>("/contracts", { method: "POST", form, timeoutMs: 120_000 });
}

// Partage avec un juriste
export const listShares = (id: string) => apiRequest<Share[]>(`/analyses/${id}/shares`);
export const shareAnalysis = (id: string, lawyer_id: string) =>
  apiRequest<Share>(`/analyses/${id}/shares`, { method: "POST", json: { lawyer_id } });
export const unshareAnalysis = (id: string, lawyerId: string) =>
  apiRequest<void>(`/analyses/${id}/shares/${lawyerId}`, { method: "DELETE" });

// Annotations
export const addAnnotation = (id: string, body: string, clause_id?: string | null, decision?: "valide" | "conteste" | null) =>
  apiRequest<Annotation>(`/analyses/${id}/annotations`, {
    method: "POST", json: { body, clause_id: clause_id ?? null, decision: decision ?? null },
  });
export const deleteAnnotation = (annotationId: string) =>
  apiRequest<void>(`/annotations/${annotationId}`, { method: "DELETE" });
