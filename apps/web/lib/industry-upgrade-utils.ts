import type {
  ImprovementDifficulty,
  ImprovementPriority,
  ImprovementUiGroup,
  MaturityLevel,
} from "@/services/industry-upgrade";

export const MATURITY_LABELS: Record<MaturityLevel, string> = {
  basic_college_project: "Basic college project",
  good_academic_project: "Good academic project",
  industry_ready_foundation: "Industry-ready foundation",
  production_ready: "Production-ready",
};

export const PRIORITY_BADGE: Record<
  ImprovementPriority,
  { label: string; variant: "default" | "secondary" | "outline" }
> = {
  high: { label: "High Priority", variant: "default" },
  medium: { label: "Medium Priority", variant: "secondary" },
  optional: { label: "Optional", variant: "outline" },
};

export const DIFFICULTY_BADGE: Record<
  ImprovementDifficulty,
  { label: string; variant: "secondary" | "outline" }
> = {
  beginner_friendly: { label: "Beginner Friendly", variant: "secondary" },
  advanced: { label: "Advanced", variant: "outline" },
};

export const UI_GROUP_LABELS: Record<ImprovementUiGroup, string> = {
  priority: "Priority improvements",
  security: "Security improvements",
  scalability: "Scalability improvements",
  code_quality: "Code quality improvements",
  deployment: "Deployment improvements",
};

export const UI_GROUP_ORDER: ImprovementUiGroup[] = [
  "priority",
  "security",
  "scalability",
  "code_quality",
  "deployment",
];

export function maturityScoreColor(score: number): string {
  if (score >= 80) return "text-emerald-600";
  if (score >= 60) return "text-primary";
  if (score >= 40) return "text-amber-600";
  return "text-muted-foreground";
}
