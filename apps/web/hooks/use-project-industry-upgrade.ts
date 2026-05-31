"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  fetchIndustryUpgrade,
  generateIndustryUpgrade,
  type IndustryUpgrade,
} from "@/services/industry-upgrade";

export function useProjectIndustryUpgrade(projectId: string) {
  const queryClient = useQueryClient();

  const upgradeQuery = useQuery({
    queryKey: ["project-industry-upgrade", projectId],
    queryFn: () => fetchIndustryUpgrade(projectId),
    enabled: Boolean(projectId),
  });

  const regenerateMutation = useMutation({
    mutationFn: () => generateIndustryUpgrade(projectId),
    onSuccess: (data: IndustryUpgrade) => {
      queryClient.setQueryData(["project-industry-upgrade", projectId], data);
    },
  });

  return {
    upgrade: upgradeQuery.data,
    isLoading: upgradeQuery.isLoading,
    isError: upgradeQuery.isError,
    refetch: upgradeQuery.refetch,
    regenerate: regenerateMutation.mutateAsync,
    isRegenerating: regenerateMutation.isPending,
  };
}
