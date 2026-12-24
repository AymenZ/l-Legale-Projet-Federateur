/** Types des échanges avec l'API (miroir des DTOs Pydantic du backend, voir docs/openapi.json). */

export type Role = "client" | "juriste" | "admin";
export type LawyerStatus = "pending" | "approved" | "rejected" | "suspended";
export type AnalysisStatus = "pending" | "success" | "failed";
export type RiskLevel = "faible" | "moyen" | "eleve";
export type Verdict = "conforme" | "non_conforme" | "a_verifier";
export type Comparison = "respecte" | "contredit" | "non_precise" | "aucune_regle";

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
}

export interface LawyerProfile {
  status: LawyerStatus;
  specialty: string | null;
  city: string | null;
  is_listed: boolean;
  reviewed_at: string | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
  lawyer_profile: LawyerProfile | null;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
  role: "client" | "juriste";
  specialty?: string;
  city?: string;
}

export interface Contract {
  id: string;
  title: string;
  source_type: "pdf" | "docx" | "text";
  file_name: string | null;
  file_size_bytes: number | null;
  content_hash: string;
  uploaded_at: string;
}

export interface Source {
  article_ref: string;
  extract: string;
  retrieval_score: number | null;
}

export interface Clause {
  id: string;
  position: number;
  title: string | null;
  clause_text: string;
  category: string;
  status: Verdict;
  risk_level: RiskLevel;
  explanation: string;
  suggested_correction: string | null;
  rule_quote: string | null;
  clause_value: string | null;
  comparison: Comparison | null;
  sources: Source[];
}

export interface Annotation {
  id: string;
  clause_analysis_id: string | null;
  author_id: string;
  author_name: string;
  decision: "valide" | "conteste" | null;
  body: string;
  created_at: string;
  updated_at: string;
}

export interface AnalysisSummary {
  id: string;
  contract_id: string;
  contract_title: string;
  status: AnalysisStatus;
  mode: "client" | "pro";
  global_risk_level: RiskLevel | null;
  needs_professional: boolean;
  latency_ms: number | null;
  created_at: string;
  updated_at: string;
}

export interface AnalysisDetail extends AnalysisSummary {
  access: "owner" | "shared";
  error_message: string | null;
  llm_model: string | null;
  embedding_model: string | null;
  prompt_version: string | null;
  verdict_counts: Record<Verdict, number>;
  source_backed_rate: number | null;
  clauses: Clause[];
  annotations: Annotation[];
  disclaimer: string;
}

export interface AnalyzePayload {
  contract_id?: string;
  title?: string;
  text?: string;
  synchronous?: boolean;
}

export interface LawyerEntry {
  id: string;
  full_name: string;
  email: string;
  specialty: string | null;
  city: string | null;
}

export interface Share {
  lawyer_id: string;
  lawyer_name: string;
  lawyer_email: string;
  created_at: string;
}

export interface Stats {
  users_by_role: Record<string, number>;
  active_users: number;
  lawyers_by_status: Record<string, number>;
  contracts: number;
  analyses_by_status: Record<string, number>;
  clause_verdicts: Record<string, number>;
  average_latency_ms: number | null;
  analyses_last_30_days: { day: string; count: number }[];
}

export interface AuditLog {
  id: string;
  actor_id: string | null;
  action: string;
  target_type: string | null;
  target_id: string | null;
  ip: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface Health {
  status: "ok" | "degraded";
  database: string;
  ai_service: string;
}
