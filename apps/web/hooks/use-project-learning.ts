"use client";

import { useQuery } from "@tanstack/react-query";

import { fetchProject } from "@/services/project-status";
import {
  fetchLearningRoadmap,
  type LearningRoadmap,
} from "@/services/learning-roadmap";
import {
  fetchProjectDiagrams,
  fetchProjectExplanations,
  fetchProjectGlossary,
} from "@/services/project-learning";

export function useProjectLearning(projectId: string) {
  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => fetchProject(projectId),
  });

  const explanationsQuery = useQuery({
    queryKey: ["project-explanations", projectId],
    queryFn: () => fetchProjectExplanations(projectId),
  });

  const glossaryQuery = useQuery({
    queryKey: ["project-glossary", projectId],
    queryFn: () => fetchProjectGlossary(projectId),
  });

  const diagramsQuery = useQuery({
    queryKey: ["project-diagrams", projectId],
    queryFn: () => fetchProjectDiagrams(projectId),
  });

  const roadmapQuery = useQuery({
    queryKey: ["project-learning-roadmap", projectId],
    queryFn: () => fetchLearningRoadmap(projectId),
    retry: 1,
  });

  const isLoading =
    projectQuery.isLoading ||
    explanationsQuery.isLoading ||
    glossaryQuery.isLoading ||
    diagramsQuery.isLoading ||
    roadmapQuery.isLoading;

  return {
    project: projectQuery.data,
    explanations: explanationsQuery.data ?? [],
    glossary: glossaryQuery.data ?? [],
    diagrams: diagramsQuery.data ?? [],
    isLoading,
    isError:
      projectQuery.isError ||
      explanationsQuery.isError ||
      glossaryQuery.isError ||
      diagramsQuery.isError,
    roadmap: roadmapQuery.data as LearningRoadmap | undefined,
    roadmapError: roadmapQuery.isError,
    refetch: () => {
      projectQuery.refetch();
      explanationsQuery.refetch();
      glossaryQuery.refetch();
      diagramsQuery.refetch();
      roadmapQuery.refetch();
    },
  };
}
