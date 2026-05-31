import { apiGetJson, apiPostJson } from "@/lib/api/http";

export type VivaCategory =
  | "basic"
  | "architecture"
  | "code"
  | "database"
  | "api"
  | "ai_ml"
  | "deployment"
  | "follow_up";

export type VivaDifficulty = "beginner" | "intermediate" | "advanced";

export interface VivaQuestion {
  question_key: string;
  category: VivaCategory;
  order: number;
  question: string;
  suggested_answer: string;
  common_mistakes: string;
  confidence_tip: string;
  difficulty: VivaDifficulty;
  follow_up_questions: string[];
}

export interface VivaPrep {
  id: string;
  project_id: string;
  title: string;
  introduction: string;
  categories: VivaCategory[];
  questions: VivaQuestion[];
  total_questions: number;
}

export async function fetchVivaPrep(projectId: string): Promise<VivaPrep> {
  const response = await apiGetJson<VivaPrep>(`/projects/${projectId}/viva`);
  return response.data;
}

export async function generateVivaPrep(projectId: string): Promise<VivaPrep> {
  const response = await apiPostJson<VivaPrep>(`/projects/${projectId}/viva/generate`);
  return response.data;
}
