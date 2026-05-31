import { getApiBaseUrl } from "@/lib/api-client";

/** Browser-safe admin proxy — never expose ADMIN_API_KEY to the client. */
export function getAdminApiUrl(path: string): string {
  const normalized = path.startsWith("/") ? path.slice(1) : path;
  const adminPath = normalized.startsWith("admin/") ? normalized : `admin/${normalized}`;
  if (typeof window !== "undefined") {
    return `/api/${adminPath}`;
  }
  const base = getApiBaseUrl();
  return `${base}/api/v1/${adminPath}`;
}

export function getAdminHeaders(): HeadersInit {
  return {};
}

export type ReviewStatus = "pending" | "approved" | "needs_changes";

export interface AdminProjectListItem {
  id: string;
  title: string;
  owner_name: string;
  owner_email: string;
  status: string;
  review_status: ReviewStatus;
  tech_stack_summary: Record<string, unknown> | null;
  sections_count: number;
  created_at: string;
}

export interface AdminExplanation {
  id: string;
  project_id: string;
  section_type: string;
  title: string;
  simple_explanation: string;
  viva_explanation?: string | null;
  industry_explanation?: string | null;
  review_status: ReviewStatus;
  ai_confidence: number | null;
  low_confidence: boolean;
  quality_badge?: "good" | "needs_review" | "low_confidence" | null;
  quality_score?: number | null;
  quality_notes?: string[];
  display_order: number;
}

export function qualityBadgeLabel(badge: AdminExplanation["quality_badge"]): string {
  switch (badge) {
    case "good":
      return "Good";
    case "needs_review":
      return "Needs Review";
    case "low_confidence":
      return "Low Confidence";
    default:
      return "Needs Review";
  }
}

export function qualityBadgeVariant(
  badge: AdminExplanation["quality_badge"],
): "default" | "secondary" | "destructive" | "outline" {
  switch (badge) {
    case "good":
      return "default";
    case "needs_review":
      return "secondary";
    case "low_confidence":
      return "destructive";
    default:
      return "outline";
  }
}

export interface AdminGlossaryTerm {
  id: string;
  term: string;
  simple_meaning: string;
  technical_meaning: string;
  is_hidden: boolean;
}

export interface ProcessingJobLog {
  id: string;
  job_type: string;
  status: string;
  current_step: string | null;
  progress_percentage: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface AdminReviewDetail {
  project_id: string;
  title: string;
  description: string | null;
  status: string;
  review_status: ReviewStatus;
  owner_name: string;
  owner_email: string;
  tech_stack_summary: Record<string, unknown> | null;
  explanations: AdminExplanation[];
  diagrams: Array<{ id: string; title: string; diagram_type: string; explanation?: string }>;
  glossary: AdminGlossaryTerm[];
  code_intelligence: {
    summary: string;
    api_endpoints_count: number;
    database_entities_count: number;
    relationships_count: number;
  } | null;
  processing_jobs: ProcessingJobLog[];
}

interface ApiResponse<T> {
  success: boolean;
  data: T;
}

interface Paginated<T> {
  items: T[];
  pagination: { total: number; page: number; page_size: number };
}

async function adminFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(getAdminApiUrl(path), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...getAdminHeaders(),
      ...init?.headers,
    },
    cache: "no-store",
  });
  const body = (await response.json()) as ApiResponse<T> | { error?: { message: string } };
  if (!response.ok) {
    const message =
      "error" in body && body.error?.message
        ? body.error.message
        : `Admin request failed (${response.status})`;
    throw new Error(message);
  }
  return (body as ApiResponse<T>).data;
}

export async function fetchAdminProjects(params: {
  page?: number;
  status?: string;
  review_status?: string;
  tech_stack?: string;
}): Promise<Paginated<AdminProjectListItem>> {
  const search = new URLSearchParams();
  if (params.page) search.set("page", String(params.page));
  if (params.status) search.set("status", params.status);
  if (params.review_status) search.set("review_status", params.review_status);
  if (params.tech_stack) search.set("tech_stack", params.tech_stack);
  const qs = search.toString();
  return adminFetch(`/admin/projects${qs ? `?${qs}` : ""}`);
}

export async function fetchAdminReview(projectId: string): Promise<AdminReviewDetail> {
  return adminFetch(`/admin/projects/${projectId}/review`);
}

export async function approveAdminProject(projectId: string) {
  return adminFetch(`/admin/projects/${projectId}/approve`, { method: "POST" });
}

export async function markAdminProjectNeedsChanges(projectId: string) {
  return adminFetch(`/admin/projects/${projectId}/needs-changes`, { method: "POST" });
}

export async function approveAdminExplanation(projectId: string, explanationId: string) {
  return adminFetch(
    `/admin/projects/${projectId}/explanations/${explanationId}/approve`,
    { method: "POST" },
  );
}

export async function markAdminExplanationNeedsChanges(
  projectId: string,
  explanationId: string,
) {
  return adminFetch(
    `/admin/projects/${projectId}/explanations/${explanationId}/needs-changes`,
    { method: "POST" },
  );
}

export async function editAdminExplanation(
  projectId: string,
  explanationId: string,
  payload: {
    title?: string;
    simple_explanation?: string;
    viva_explanation?: string;
    industry_explanation?: string;
  },
): Promise<AdminExplanation> {
  return adminFetch(`/admin/projects/${projectId}/explanations/${explanationId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function regenerateAdminExplanation(
  projectId: string,
  explanationId: string,
): Promise<{ explanation: AdminExplanation }> {
  return adminFetch(
    `/admin/projects/${projectId}/explanations/${explanationId}/regenerate`,
    { method: "POST" },
  );
}

export async function hideAdminGlossaryTerm(projectId: string, termId: string) {
  return adminFetch(`/admin/projects/${projectId}/glossary/${termId}/hide`, {
    method: "POST",
  });
}
