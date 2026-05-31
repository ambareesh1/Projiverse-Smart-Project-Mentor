import { apiGetJson } from "@/lib/api/http";

export interface LearningRoadmapStep {
  step_key: string;
  order: number;
  concept_title: string;
  simple_explanation: string;
  why_it_matters: string;
  project_usage: string;
  difficulty: "beginner" | "intermediate" | "advanced" | string;
  resource_url: string;
  resource_label: string;
}

export interface LearningRoadmap {
  id: string;
  project_id: string;
  title: string;
  introduction: string;
  steps: LearningRoadmapStep[];
  total_steps: number;
}

export async function fetchLearningRoadmap(projectId: string): Promise<LearningRoadmap> {
  const response = await apiGetJson<LearningRoadmap>(
    `/projects/${projectId}/learning-roadmap`,
  );
  return response.data;
}
