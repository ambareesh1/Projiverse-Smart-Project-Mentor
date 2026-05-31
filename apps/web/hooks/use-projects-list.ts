"use client";

import { useQuery } from "@tanstack/react-query";

import { DEMO_PROJECTS } from "@/lib/mock-data";
import { listProjects } from "@/services/projects";
import type { ProjectListItem } from "@/types/project";

const USE_MOCK_DATA = process.env.NEXT_PUBLIC_USE_MOCK_DATA === "true";

async function fetchProjects(): Promise<ProjectListItem[]> {
  const items = await listProjects();
  if (items.length === 0 && USE_MOCK_DATA) {
    return DEMO_PROJECTS;
  }
  return items;
}

export function useProjectsList() {
  return useQuery({
    queryKey: ["projects", "list"],
    queryFn: fetchProjects,
    staleTime: 30_000,
    retry: 1,
  });
}
