import type { TechStackSummary } from "@/types/project";

type ApiTechStack = {
  frontend?: { framework?: string; language?: string };
  backend?: { framework?: string; language?: string };
  database?: { type?: string };
  ai_ml?: { detected?: boolean; libraries?: string[] };
  package_managers?: string[];
};

export function mapTechStackSummary(raw: unknown): TechStackSummary | null {
  if (!raw || typeof raw !== "object") return null;

  const stack = raw as ApiTechStack;
  const frontend: string[] = [];
  const backend: string[] = [];
  const database: string[] = [];
  const other: string[] = [];

  if (stack.frontend?.framework && stack.frontend.framework !== "Unknown") {
    frontend.push(stack.frontend.framework);
  } else if (stack.frontend?.language && stack.frontend.language !== "Unknown") {
    frontend.push(stack.frontend.language);
  }

  if (stack.backend?.framework && stack.backend.framework !== "Unknown") {
    backend.push(stack.backend.framework);
  } else if (stack.backend?.language && stack.backend.language !== "Unknown") {
    backend.push(stack.backend.language);
  }

  if (stack.database?.type && stack.database.type !== "Unknown") {
    database.push(stack.database.type);
  }

  if (stack.ai_ml?.detected && stack.ai_ml.libraries?.length) {
    other.push(...stack.ai_ml.libraries.slice(0, 2));
  }

  if (stack.package_managers?.length) {
    other.push(...stack.package_managers.slice(0, 2));
  }

  if (
    frontend.length === 0 &&
    backend.length === 0 &&
    database.length === 0 &&
    other.length === 0
  ) {
    return null;
  }

  return { frontend, backend, database, other };
}
