/** Shared domain types used by frontend (and optionally code-generated from OpenAPI). */

/** Lifecycle of a project analysis job */
export type AnalysisStatus =
  | "pending"
  | "uploading"
  | "extracting"
  | "analyzing"
  | "generating"
  | "completed"
  | "failed";

export interface ProjectSummary {
  id: string;
  name: string;
  sourceType: "zip" | "github";
  status: AnalysisStatus;
  createdAt: string;
  updatedAt: string;
}
