"use client";

import { useQuery } from "@tanstack/react-query";

import { ApiClientError } from "@/lib/api/types";
import {
  fetchProject,
  fetchProjectStatus,
} from "@/services/project-status";

const POLL_INTERVAL_MS = 3000;

function isTerminalStatus(projectStatus: string, jobStatus?: string | null) {
  if (projectStatus === "completed" || projectStatus === "failed") return true;
  if (jobStatus === "completed" || jobStatus === "failed") return true;
  return false;
}

export function useProjectProcessingStatus(projectId: string) {
  const statusQuery = useQuery({
    queryKey: ["project-status", projectId],
    queryFn: () => fetchProjectStatus(projectId),
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return POLL_INTERVAL_MS;
      return isTerminalStatus(data.status, data.latest_job?.status)
        ? false
        : POLL_INTERVAL_MS;
    },
    retry: 2,
  });

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => fetchProject(projectId),
    refetchInterval: (query) => {
      const statusData = statusQuery.data;
      if (!statusData) return POLL_INTERVAL_MS;
      if (isTerminalStatus(statusData.status, statusData.latest_job?.status)) {
        return false;
      }
      if (query.state.data?.tech_stack_summary) return false;
      return POLL_INTERVAL_MS;
    },
    retry: 1,
  });

  return {
    status: statusQuery.data,
    project: projectQuery.data,
    isLoading: statusQuery.isLoading,
    isError: statusQuery.isError || projectQuery.isError,
    error:
      (statusQuery.error as ApiClientError | null) ??
      (projectQuery.error as ApiClientError | null),
    refetch: async () => {
      await Promise.all([statusQuery.refetch(), projectQuery.refetch()]);
    },
  };
}
