"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { fetchVivaPrep, generateVivaPrep, type VivaPrep } from "@/services/viva";

export function useProjectViva(projectId: string) {
  const queryClient = useQueryClient();

  const vivaQuery = useQuery({
    queryKey: ["project-viva", projectId],
    queryFn: () => fetchVivaPrep(projectId),
    enabled: Boolean(projectId),
  });

  const regenerateMutation = useMutation({
    mutationFn: () => generateVivaPrep(projectId),
    onSuccess: (data: VivaPrep) => {
      queryClient.setQueryData(["project-viva", projectId], data);
    },
  });

  return {
    viva: vivaQuery.data,
    isLoading: vivaQuery.isLoading,
    isError: vivaQuery.isError,
    refetch: vivaQuery.refetch,
    regenerate: regenerateMutation.mutateAsync,
    isRegenerating: regenerateMutation.isPending,
  };
}
