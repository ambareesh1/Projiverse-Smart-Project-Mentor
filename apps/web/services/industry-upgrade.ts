import { apiGetJson, apiPostJson } from "@/lib/api/http";

export type MaturityLevel =
  | "basic_college_project"
  | "good_academic_project"
  | "industry_ready_foundation"
  | "production_ready";

export type ImprovementArea =
  | "validation"
  | "error_handling"
  | "authentication"
  | "authorization"
  | "logging"
  | "testing"
  | "docker"
  | "ci_cd"
  | "database_indexing"
  | "security"
  | "monitoring"
  | "caching"
  | "api_documentation";

export type ImprovementUiGroup =
  | "priority"
  | "security"
  | "scalability"
  | "code_quality"
  | "deployment";

export type ImprovementPriority = "high" | "medium" | "optional";
export type ImprovementDifficulty = "beginner_friendly" | "advanced";

export interface IndustryImprovement {
  improvement_key: string;
  area: ImprovementArea;
  ui_group: ImprovementUiGroup;
  title: string;
  why_it_matters: string;
  how_to_add: string;
  difficulty: ImprovementDifficulty;
  priority: ImprovementPriority;
  example_file_location: string;
  already_present: boolean;
}

export interface IndustryUpgrade {
  id: string;
  project_id: string;
  title: string;
  introduction: string;
  maturity_level: MaturityLevel;
  maturity_label: string;
  maturity_score: number;
  encouragement: string;
  present_areas: ImprovementArea[];
  improvements: IndustryImprovement[];
  total_improvements: number;
  missing_count: number;
}

export async function fetchIndustryUpgrade(projectId: string): Promise<IndustryUpgrade> {
  const response = await apiGetJson<IndustryUpgrade>(`/projects/${projectId}/industry-upgrade`);
  return response.data;
}

export async function generateIndustryUpgrade(projectId: string): Promise<IndustryUpgrade> {
  const response = await apiPostJson<IndustryUpgrade>(
    `/projects/${projectId}/industry-upgrade/generate`,
  );
  return response.data;
}
