import { apiGetJson, apiPostJson } from "@/lib/api/http";
import type { ProjectRead, ProjectStatusRead } from "@/lib/api/types";

export async function fetchProjectStatus(
  projectId: string,
): Promise<ProjectStatusRead> {
  const response = await apiGetJson<ProjectStatusRead>(
    `/projects/${projectId}/status`,
  );
  return response.data;
}

export async function fetchProject(projectId: string): Promise<ProjectRead> {
  const response = await apiGetJson<ProjectRead>(`/projects/${projectId}`);
  return response.data;
}

export async function retryProjectProcessing(
  projectId: string,
): Promise<void> {
  await apiPostJson(`/projects/${projectId}/process?force=true`);
}
