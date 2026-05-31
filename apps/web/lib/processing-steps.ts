/** Student-facing processing timeline — mapped to backend pipeline steps. */

import type { LucideIcon } from "lucide-react";
import {
  BookOpen,
  Brain,
  FileSearch,
  FolderArchive,
  GitBranch,
  Layers,
  PenLine,
  Sparkles,
  Upload,
} from "lucide-react";

export interface ProcessingUiStep {
  id: string;
  label: string;
  description: string;
  icon: LucideIcon;
  minProgress: number;
  backendKeys: string[];
}

export const PROCESSING_UI_STEPS: ProcessingUiStep[] = [
  {
    id: "upload",
    label: "Upload received",
    description: "Your project files were received safely.",
    icon: Upload,
    minProgress: 0,
    backendKeys: ["queued", "starting", "upload_validated"],
  },
  {
    id: "extract",
    label: "Extracting files",
    description: "Reading and indexing project files.",
    icon: FolderArchive,
    minProgress: 15,
    backendKeys: ["files_inventoried"],
  },
  {
    id: "tech_stack",
    label: "Detecting tech stack",
    description: "Finding languages, frameworks, and tools.",
    icon: Layers,
    minProgress: 25,
    backendKeys: ["tech_stack_detected"],
  },
  {
    id: "structure",
    label: "Understanding project structure",
    description: "Mapping modules, folders, and layers.",
    icon: GitBranch,
    minProgress: 40,
    backendKeys: ["structure_analyzed"],
  },
  {
    id: "code_flow",
    label: "Analyzing code flow",
    description: "Studying APIs, models, and code paths.",
    icon: FileSearch,
    minProgress: 55,
    backendKeys: ["code_intelligence_completed", "chunks_created"],
  },
  {
    id: "explanations",
    label: "Generating explanations",
    description: "Writing beginner-friendly learning sections and viva prep.",
    icon: PenLine,
    minProgress: 80,
    backendKeys: [
      "explanations_generated",
      "learning_roadmap_generated",
      "viva_prep_generated",
      "industry_upgrade_generated",
    ],
  },
  {
    id: "diagrams",
    label: "Creating diagrams",
    description: "Building architecture and flow diagrams.",
    icon: Brain,
    minProgress: 90,
    backendKeys: ["diagrams_generated"],
  },
  {
    id: "glossary",
    label: "Building glossary",
    description: "Extracting terms students should know.",
    icon: BookOpen,
    minProgress: 95,
    backendKeys: ["glossary_generated"],
  },
  {
    id: "finalize",
    label: "Finalizing learning page",
    description: "Preparing your personalized study workspace.",
    icon: Sparkles,
    minProgress: 100,
    backendKeys: ["completed"],
  },
];

export function resolveActiveStepIndex(
  currentStep: string | null | undefined,
  progress: number,
): number {
  if (currentStep === "completed" || progress >= 100) {
    return PROCESSING_UI_STEPS.length - 1;
  }

  if (currentStep?.startsWith("generating_")) {
    return PROCESSING_UI_STEPS.findIndex((step) => step.id === "explanations");
  }

  if (currentStep) {
    const byKey = PROCESSING_UI_STEPS.findIndex((step) =>
      step.backendKeys.includes(currentStep),
    );
    if (byKey >= 0) return byKey;
  }

  let index = 0;
  for (let i = 0; i < PROCESSING_UI_STEPS.length; i += 1) {
    if (progress >= PROCESSING_UI_STEPS[i].minProgress) {
      index = i;
    }
  }
  return index;
}

export type ProcessingVisualStatus = "processing" | "completed" | "failed";

export function resolveVisualStatus(
  projectStatus: string,
  jobStatus?: string | null,
): ProcessingVisualStatus {
  if (projectStatus === "failed" || jobStatus === "failed") return "failed";
  if (projectStatus === "completed" || jobStatus === "completed") return "completed";
  return "processing";
}
