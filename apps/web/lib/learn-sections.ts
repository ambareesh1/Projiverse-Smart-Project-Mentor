import type { LucideIcon } from "lucide-react";
import {
  BookOpen,
  Brain,
  Building2,
  Code2,
  Database,
  GitBranch,
  GraduationCap,
  Layers,
  LayoutTemplate,
  Lightbulb,
  Network,
  Server,
  Sparkles,
  Workflow,
} from "lucide-react";

export type LearnSectionKind = "explanation" | "diagrams" | "glossary";

export interface LearnSectionDefinition {
  id: string;
  label: string;
  icon: LucideIcon;
  kind: LearnSectionKind;
  /** Maps to ExplanationSectionType when kind is explanation */
  sectionType?: string;
  description: string;
}

export const LEARN_SECTION_CATALOG: LearnSectionDefinition[] = [
  {
    id: "overview",
    label: "Overview",
    icon: Sparkles,
    kind: "explanation",
    sectionType: "overview",
    description: "What this project does in plain language.",
  },
  {
    id: "basics",
    label: "Basics",
    icon: Lightbulb,
    kind: "explanation",
    sectionType: "basics",
    description: "Core ideas every student should know first.",
  },
  {
    id: "architecture",
    label: "Architecture",
    icon: Layers,
    kind: "explanation",
    sectionType: "architecture",
    description: "How the main parts connect together.",
  },
  {
    id: "structure",
    label: "Project Structure",
    icon: LayoutTemplate,
    kind: "explanation",
    sectionType: "structure",
    description: "Folders, modules, and organization.",
  },
  {
    id: "frontend",
    label: "Frontend",
    icon: Code2,
    kind: "explanation",
    sectionType: "frontend",
    description: "UI code and user-facing layers.",
  },
  {
    id: "backend",
    label: "Backend",
    icon: Server,
    kind: "explanation",
    sectionType: "backend",
    description: "APIs, services, and server logic.",
  },
  {
    id: "database",
    label: "Database",
    icon: Database,
    kind: "explanation",
    sectionType: "database",
    description: "Models, tables, and data storage.",
  },
  {
    id: "ai",
    label: "AI/ML",
    icon: Brain,
    kind: "explanation",
    sectionType: "ai",
    description: "Machine learning or AI features.",
  },
  {
    id: "api_flow",
    label: "API Flow",
    icon: Network,
    kind: "explanation",
    sectionType: "api_flow",
    description: "How requests move through the API.",
  },
  {
    id: "code_flow",
    label: "Code Flow",
    icon: Workflow,
    kind: "explanation",
    sectionType: "code_flow",
    description: "Important code paths and execution.",
  },
  {
    id: "diagrams",
    label: "Diagrams",
    icon: GitBranch,
    kind: "diagrams",
    description: "Visual architecture and flow diagrams.",
  },
  {
    id: "glossary",
    label: "Glossary",
    icon: BookOpen,
    kind: "glossary",
    description: "Key terms used in this project.",
  },
  {
    id: "viva",
    label: "Viva Prep",
    icon: GraduationCap,
    kind: "explanation",
    sectionType: "viva",
    description: "How to explain this in an exam.",
  },
  {
    id: "industry",
    label: "Industry Upgrade",
    icon: Building2,
    kind: "explanation",
    sectionType: "industry",
    description: "Professional improvements and best practices.",
  },
];

export const SECTION_SUGGESTED_QUESTIONS: Record<string, string[]> = {
  overview: ["What is this project about?", "Who is this app for?"],
  architecture: ["Explain the architecture.", "How do the layers connect?"],
  frontend: ["Which frontend files should I read first?"],
  backend: ["Walk me through the main backend routes."],
  database: ["Where is the database used?", "Explain the main tables."],
  api_flow: ["How does frontend call backend?"],
  code_flow: ["Explain the login flow.", "What happens when a user submits a form?"],
  viva: ["How do I explain this project in viva?"],
  industry: ["How can I make this project industry-ready?"],
};

export function getDiagramTypesForSection(sectionId: string): string[] {
  switch (sectionId) {
    case "architecture":
      return ["architecture", "module"];
    case "api_flow":
      return ["api_flow", "sequence"];
    case "database":
      return ["database"];
    case "diagrams":
      return ["architecture", "sequence", "module", "database", "api_flow"];
    default:
      return [];
  }
}
