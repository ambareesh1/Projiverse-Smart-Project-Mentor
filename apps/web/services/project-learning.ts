import { apiGetJson } from "@/lib/api/http";
import type { ProjectRead } from "@/lib/api/types";
import type {
  DiagramItem,
  ExplanationSection,
  GlossaryTerm,
} from "@/types/project";

export interface PaginatedData<T> {
  items: T[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
  };
}

interface ApiExplanation {
  id: string;
  project_id: string;
  section_type: string;
  title: string;
  simple_explanation: string;
  viva_explanation: string | null;
  industry_explanation: string | null;
  content_json: Record<string, unknown> | null;
  display_order: number;
}

interface ApiGlossaryTerm {
  id: string;
  term: string;
  simple_meaning: string;
  technical_meaning: string;
  used_where_in_project: string | null;
  resource_url: string | null;
}

interface ApiDiagram {
  id: string;
  diagram_type: string;
  title: string;
  mermaid_code: string;
  explanation: string | null;
}

interface GlossaryResponse {
  project_id: string;
  terms: ApiGlossaryTerm[];
  total: number;
}

interface DiagramsResponse {
  project_id: string;
  diagrams: ApiDiagram[];
  total: number;
}

function mapExplanation(row: ApiExplanation): ExplanationSection {
  return {
    id: row.id,
    sectionType: row.section_type,
    title: row.title,
    simpleExplanation: row.simple_explanation,
    vivaExplanation: row.viva_explanation ?? undefined,
    industryExplanation: row.industry_explanation ?? undefined,
    contentJson: row.content_json ?? undefined,
  };
}

function mapGlossaryTerm(row: ApiGlossaryTerm): GlossaryTerm {
  return {
    id: row.id,
    term: row.term,
    simpleMeaning: row.simple_meaning,
    technicalMeaning: row.technical_meaning,
    usedWhere: row.used_where_in_project ?? undefined,
    resourceUrl: row.resource_url ?? undefined,
  };
}

function mapDiagram(row: ApiDiagram): DiagramItem {
  return {
    id: row.id,
    diagramType: row.diagram_type,
    title: row.title,
    mermaidCode: row.mermaid_code,
    explanation: row.explanation ?? undefined,
  };
}

export async function fetchProjectExplanations(
  projectId: string,
): Promise<ExplanationSection[]> {
  const response = await apiGetJson<PaginatedData<ApiExplanation>>(
    `/projects/${projectId}/explanations?page=1&page_size=50`,
  );
  return response.data.items.map(mapExplanation);
}

export async function fetchProjectGlossary(
  projectId: string,
): Promise<GlossaryTerm[]> {
  const response = await apiGetJson<GlossaryResponse>(
    `/projects/${projectId}/glossary`,
  );
  return response.data.terms.map(mapGlossaryTerm);
}

export async function fetchProjectDiagrams(
  projectId: string,
): Promise<DiagramItem[]> {
  const response = await apiGetJson<DiagramsResponse>(
    `/projects/${projectId}/diagrams`,
  );
  return response.data.diagrams.map(mapDiagram);
}

export { type ProjectRead };
