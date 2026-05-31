/**
 * Domain service layer — thin wrappers over lib/api-client.
 * One file per API resource (projects, analysis, chat, etc.).
 */

export { getApiBaseUrl, apiFetch } from "@/lib/api-client";
export {
  createProject,
  importProjectFromGitHub,
  runGitHubImportFlow,
  runZipUploadFlow,
  startProjectProcessing,
  uploadProjectZip,
} from "@/services/project-upload";
export {
  fetchProject,
  fetchProjectStatus,
  retryProjectProcessing,
} from "@/services/project-status";
