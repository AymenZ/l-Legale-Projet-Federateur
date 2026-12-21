import { apiRequest } from "./client";
import type { AnalysisSummary, LawyerEntry, LawyerProfile, Page } from "./types";

export const directory = (specialty?: string, city?: string) =>
  apiRequest<LawyerEntry[]>("/lawyers", { query: { specialty, city } });
export const myProfile = () => apiRequest<LawyerProfile>("/lawyers/me/profile");
export const updateMyProfile = (data: Partial<Pick<LawyerProfile, "specialty" | "city" | "is_listed">>) =>
  apiRequest<LawyerProfile>("/lawyers/me/profile", { method: "PATCH", json: data });
export const sharedWithMe = (page = 1) =>
  apiRequest<Page<AnalysisSummary>>("/lawyers/me/shared-analyses", { query: { page, size: 20 } });
