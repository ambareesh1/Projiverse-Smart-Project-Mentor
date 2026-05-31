/** Frontend project and learning types */

export type ProjectStatus =
  | "draft"
  | "uploaded"
  | "processing"
  | "completed"
  | "failed";

export type AnswerLevel = "beginner" | "viva" | "industry";

export interface TechStackSummary {
  frontend?: string[];
  backend?: string[];
  database?: string[];
  other?: string[];
}

export interface ProjectListItem {
  id: string;
  title: string;
  description?: string;
  status: ProjectStatus;
  sourceType: "zip" | "github";
  techStack?: TechStackSummary;
  updatedAt: string;
}

export interface ProcessingStep {
  key: string;
  label: string;
  progress: number;
}

export interface ExplanationSection {
  id: string;
  sectionType: string;
  title: string;
  simpleExplanation: string;
  vivaExplanation?: string;
  industryExplanation?: string;
  contentJson?: Record<string, unknown>;
}

export interface GlossaryTerm {
  id: string;
  term: string;
  simpleMeaning: string;
  technicalMeaning?: string;
  usedWhere?: string;
  resourceUrl?: string;
}

export interface DiagramItem {
  id: string;
  diagramType: string;
  title: string;
  mermaidCode: string;
  explanation?: string;
}

export interface ChatMessageData {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  relatedFiles?: string[];
}

export interface ProjectDetail extends ProjectListItem {
  processingProgress?: number;
  currentStep?: string;
}
