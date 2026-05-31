/**
 * API contract shapes — mirror FastAPI Pydantic schemas in apps/api/app/schemas/.
 * When OpenAPI codegen is added, this file may be generated; until then, maintain manually.
 */

import type { AnalysisStatus, ProjectSummary } from "../types";

export interface HealthResponse {
  status: string;
  version?: string;
}

export interface ApiErrorResponse {
  detail: string;
  code?: string;
}

/** Placeholder — expand as routes are implemented */
export interface ProjectListResponse {
  items: ProjectSummary[];
  total: number;
}

export type { AnalysisStatus, ProjectSummary };
