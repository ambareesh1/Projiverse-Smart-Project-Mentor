/** API response envelopes — mirrors FastAPI ApiResponse / ApiErrorResponse. */

export interface ApiErrorDetail {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message: string;
}

export interface ApiErrorResponse {
  success: false;
  error: ApiErrorDetail;
}

export interface ProjectRead {
  id: string;
  owner_user_id: string;
  title: string;
  description: string | null;
  source_type: "zip" | "github" | "internal";
  status: string;
  tech_stack_summary: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface UploadResult {
  project_id: string;
  upload_id: string;
  total_files_detected: number;
  ignored_files_count: number;
  scan_status: string;
  secrets_detected_count: number;
  secrets_redacted_count: number;
  dangerous_files_count: number;
  next_step: string;
}

export interface ProcessProjectResult {
  project_id: string;
  job_id: string;
  status: string;
  message: string;
  already_running: boolean;
  progress_percentage: number;
  current_step: string | null;
}

export interface ProjectProcessingJobRead {
  id: string;
  project_id: string;
  job_type: string;
  status: string;
  current_step: string | null;
  progress_percentage: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectStatusRead {
  project_id: string;
  status: string;
  latest_job: ProjectProcessingJobRead | null;
}

export class ApiClientError extends Error {
  code: string;
  status: number;
  details?: Record<string, unknown>;

  constructor(
    message: string,
    options: { code: string; status: number; details?: Record<string, unknown> },
  ) {
    super(message);
    this.name = "ApiClientError";
    this.code = options.code;
    this.status = options.status;
    this.details = options.details;
  }
}

export function isApiErrorResponse(body: unknown): body is ApiErrorResponse {
  return (
    typeof body === "object" &&
    body !== null &&
    "success" in body &&
    (body as ApiErrorResponse).success === false &&
    "error" in body
  );
}
