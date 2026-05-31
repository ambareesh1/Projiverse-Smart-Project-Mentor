import type { VivaCategory, VivaDifficulty } from "@/services/viva";

export const VIVA_CATEGORY_LABELS: Record<VivaCategory, string> = {
  basic: "Basic",
  architecture: "Architecture",
  code: "Code",
  database: "Database",
  api: "API",
  ai_ml: "AI / ML",
  deployment: "Deployment",
  follow_up: "Tricky follow-ups",
};

export const VIVA_DIFFICULTY_LABELS: Record<VivaDifficulty, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};

export function difficultyVariant(
  difficulty: VivaDifficulty,
): "default" | "secondary" | "outline" {
  if (difficulty === "beginner") return "secondary";
  if (difficulty === "advanced") return "outline";
  return "default";
}

export type VivaViewMode = "flashcard" | "list" | "practice";

export const VIVA_VIEW_MODES: { id: VivaViewMode; label: string; description: string }[] = [
  {
    id: "flashcard",
    label: "Flashcards",
    description: "One question at a time — great for quick revision.",
  },
  {
    id: "list",
    label: "Question list",
    description: "Browse all questions with expandable answers.",
  },
  {
    id: "practice",
    label: "Practice mode",
    description: "Random order — try answering before revealing.",
  },
];
