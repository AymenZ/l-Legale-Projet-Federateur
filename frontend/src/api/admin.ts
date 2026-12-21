import { apiRequest } from "./client";
import type { AuditLog, Health, LawyerStatus, Page, Role, Stats, User } from "./types";

export const listUsers = (q: { page?: number; role?: Role | ""; lawyer_status?: LawyerStatus | ""; search?: string; is_active?: boolean }) =>
  apiRequest<Page<User>>("/admin/users", { query: { size: 20, ...q } });
export const updateUser = (id: string, data: { is_active?: boolean; role?: Role }) =>
  apiRequest<User>(`/admin/users/${id}`, { method: "PATCH", json: data });
export const reviewLawyer = (id: string, decision: "approve" | "reject" | "suspend", note?: string) =>
  apiRequest<User>(`/admin/lawyers/${id}/review`, { method: "POST", json: { decision, note } });
export const stats = () => apiRequest<Stats>("/admin/stats");
export const auditLogs = (q: { page?: number; action?: string }) =>
  apiRequest<Page<AuditLog>>("/admin/audit-logs", { query: { size: 25, ...q } });
export const health = () => apiRequest<Health>("/health", { auth: false, timeoutMs: 5000 });
