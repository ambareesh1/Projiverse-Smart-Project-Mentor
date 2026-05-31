"use client";

import type { AnswerLevel } from "@/types/project";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const LEVELS: { value: AnswerLevel; label: string; hint: string }[] = [
  { value: "beginner", label: "Beginner", hint: "Simple words" },
  { value: "viva", label: "Viva", hint: "Exam-ready" },
  { value: "industry", label: "Industry", hint: "Pro level" },
];

interface DifficultyToggleProps {
  value: AnswerLevel;
  onChange: (value: AnswerLevel) => void;
}

export function DifficultyToggle({ value, onChange }: DifficultyToggleProps) {
  return (
    <div className="inline-flex rounded-xl border bg-muted/60 p-1">
      {LEVELS.map((level) => (
        <Button
          key={level.value}
          type="button"
          size="sm"
          variant={value === level.value ? "default" : "ghost"}
          className={cn(
            "h-8 rounded-lg px-3",
            value === level.value && "shadow-sm",
          )}
          onClick={() => onChange(level.value)}
        >
          <span>{level.label}</span>
          <span className="ml-1 hidden text-xs opacity-80 sm:inline">
            · {level.hint}
          </span>
        </Button>
      ))}
    </div>
  );
}
