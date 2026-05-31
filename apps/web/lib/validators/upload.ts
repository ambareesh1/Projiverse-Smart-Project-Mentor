import { MAX_UPLOAD_SIZE_BYTES } from "@projiverse/shared";

export interface ZipValidationResult {
  valid: boolean;
  error?: string;
}

export function validateZipFile(file: File): ZipValidationResult {
  const name = file.name.toLowerCase();
  if (!name.endsWith(".zip")) {
    return {
      valid: false,
      error: "Only .zip files are supported. Please compress your project as a ZIP archive.",
    };
  }

  if (file.size > MAX_UPLOAD_SIZE_BYTES) {
    const maxMb = Math.round(MAX_UPLOAD_SIZE_BYTES / (1024 * 1024));
    return {
      valid: false,
      error: `File is too large. Maximum upload size is ${maxMb} MB.`,
    };
  }

  if (file.size === 0) {
    return { valid: false, error: "The selected file is empty." };
  }

  return { valid: true };
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function titleFromZipFilename(filename: string): string {
  return filename.replace(/\.zip$/i, "").replace(/[-_]/g, " ").trim() || "Uploaded Project";
}
