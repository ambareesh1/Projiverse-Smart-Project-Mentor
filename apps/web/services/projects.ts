import { apiGetJson } from "@/lib/api/http";
import type { ProjectRead } from "@/lib/api/types";
import { mapTechStackSummary } from "@/lib/tech-stack-mapper";
import type { ProjectListItem, ProjectStatus } from "@/types/project";

interface PaginatedProjects {
  items: ProjectRead[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
  };
}

function mapSimpleTechStack(raw: unknown) {
  if (!raw || typeof raw !== "object") return null;
  const stack = raw as Record<string, unknown>;
  const pick = (key: string) => {
    const value = stack[key];
    if (Array.isArray(value)) return value.map(String).filter(Boolean);
    return [];
  };
  const frontend = pick("frontend");
  const backend = pick("backend");
  const database = pick("database");
  const other = pick("other");
  if (!frontend.length && !backend.length && !database.length && !other.length) {
    return mapTechStackSummary(raw);
  }
  return {
    frontend: frontend.length ? frontend : undefined,
    backend: backend.length ? backend : undefined,
    database: database.length ? database : undefined,
    other: other.length ? other : undefined,
  };
}

export function mapProjectListItem(project: ProjectRead): ProjectListItem {
  return {
    id: project.id,
    title: project.title,
    description: project.description ?? undefined,
    status: project.status as ProjectStatus,
    sourceType: project.source_type === "github" ? "github" : "zip",
    techStack: mapSimpleTechStack(project.tech_stack_summary) ?? undefined,
    updatedAt: project.updated_at,
  };
}

export async function listProjects(pageSize = 50): Promise<ProjectListItem[]> {
  const response = await apiGetJson<PaginatedProjects>(
    `/projects?page=1&page_size=${pageSize}`,
  );
  return response.data.items.map(mapProjectListItem);
}
