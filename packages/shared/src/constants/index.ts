/** Shared constants — keep in sync with backend enums where applicable. */

export const APP_NAME = "Projiverse Project Mentor";

export const API_V1_PREFIX = "/api/v1";

/** Max upload size in bytes (50 MB) — mirror apps/api MAX_UPLOAD_SIZE_MB */
export const MAX_UPLOAD_SIZE_BYTES = 50 * 1024 * 1024;

export const ALLOWED_UPLOAD_EXTENSIONS = [".zip"] as const;
