import { apiPostJson, apiUploadMultipart } from "@/lib/api/http";
import type {
  ProcessProjectResult,
  ProjectRead,
  UploadResult,
} from "@/lib/api/types";

const DEFAULT_OWNER_USER_ID =
  process.env.NEXT_PUBLIC_DEMO_USER_ID ??
  "11111111-1111-4111-8111-111111111111";

export type UploadFlowPhase =
  | "idle"
  | "creating"
  | "uploading"
  | "starting"
  | "success";

export interface UploadFlowProgress {
  phase: UploadFlowPhase;
  uploadPercent: number;
  message: string;
}

export async function createProject(input: {
  title: string;
  sourceType: "zip" | "github";
  description?: string;
}): Promise<ProjectRead> {
  const response = await apiPostJson<ProjectRead>("/projects", {
    owner_user_id: DEFAULT_OWNER_USER_ID,
    title: input.title,
    description: input.description ?? null,
    source_type: input.sourceType,
    status: "draft",
  });
  return response.data;
}

export async function uploadProjectZip(
  projectId: string,
  file: File,
  onProgress?: (percent: number) => void,
): Promise<UploadResult> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await apiUploadMultipart<UploadResult>(
    `/projects/${projectId}/upload/zip`,
    formData,
    onProgress,
  );
  return response.data;
}

export async function importProjectFromGitHub(
  projectId: string,
  repoUrl: string,
): Promise<UploadResult> {
  const response = await apiPostJson<UploadResult>(
    `/projects/${projectId}/upload/github`,
    { repo_url: repoUrl },
  );
  return response.data;
}

export async function startProjectProcessing(
  projectId: string,
): Promise<ProcessProjectResult> {
  const response = await apiPostJson<ProcessProjectResult>(
    `/projects/${projectId}/process`,
  );
  return response.data;
}

export async function runZipUploadFlow(
  file: File,
  title: string,
  onProgress: (progress: UploadFlowProgress) => void,
  onSecretsDetected?: (count: number) => void,
): Promise<string> {
  onProgress({
    phase: "creating",
    uploadPercent: 5,
    message: "Creating your project…",
  });

  const project = await createProject({ title, sourceType: "zip" });

  onProgress({
    phase: "uploading",
    uploadPercent: 10,
    message: "Uploading and extracting files…",
  });

  const upload = await uploadProjectZip(project.id, file, (percent) => {
    onProgress({
      phase: "uploading",
      uploadPercent: 10 + Math.round(percent * 0.7),
      message: "Uploading and extracting files…",
    });
  });

  if (upload.secrets_detected_count > 0) {
    onSecretsDetected?.(upload.secrets_detected_count);
  }

  onProgress({
    phase: "starting",
    uploadPercent: 90,
    message: "Starting AI analysis…",
  });

  await startProjectProcessing(project.id);

  onProgress({
    phase: "success",
    uploadPercent: 100,
    message: "Upload complete! Redirecting…",
  });

  return project.id;
}

export async function runGitHubImportFlow(
  repoUrl: string,
  title: string,
  onProgress: (progress: UploadFlowProgress) => void,
  onSecretsDetected?: (count: number) => void,
): Promise<string> {
  onProgress({
    phase: "creating",
    uploadPercent: 10,
    message: "Creating your project…",
  });

  const project = await createProject({ title, sourceType: "github" });

  onProgress({
    phase: "uploading",
    uploadPercent: 40,
    message: "Importing repository from GitHub…",
  });

  const upload = await importProjectFromGitHub(project.id, repoUrl);

  if (upload.secrets_detected_count > 0) {
    onSecretsDetected?.(upload.secrets_detected_count);
  }

  onProgress({
    phase: "starting",
    uploadPercent: 85,
    message: "Starting AI analysis…",
  });

  await startProjectProcessing(project.id);

  onProgress({
    phase: "success",
    uploadPercent: 100,
    message: "Import complete! Redirecting…",
  });

  return project.id;
}
