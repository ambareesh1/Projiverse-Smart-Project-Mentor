"use client";

import { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Circle, ExternalLink, Map, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  loadUnderstoodStepKeys,
  toggleUnderstoodStep,
} from "@/lib/learning-roadmap-progress";
import type { LearningRoadmap, LearningRoadmapStep } from "@/services/learning-roadmap";
import { cn } from "@/lib/utils";

interface LearningPathTimelineProps {
  projectId: string;
  roadmap: LearningRoadmap;
}

const DIFFICULTY_LABEL: Record<string, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};

function difficultyVariant(difficulty: string): "default" | "secondary" | "outline" {
  if (difficulty === "beginner") return "secondary";
  if (difficulty === "advanced") return "outline";
  return "default";
}

export function LearningPathTimeline({ projectId, roadmap }: LearningPathTimelineProps) {
  const [understood, setUnderstood] = useState<Set<string>>(new Set());

  useEffect(() => {
    setUnderstood(loadUnderstoodStepKeys(projectId));
  }, [projectId]);

  const completedCount = useMemo(
    () => roadmap.steps.filter((step) => understood.has(step.step_key)).length,
    [roadmap.steps, understood],
  );

  function handleToggle(stepKey: string, next: boolean) {
    setUnderstood(toggleUnderstoodStep(projectId, stepKey, next));
  }

  return (
    <Card className="border-primary/15 shadow-card">
      <CardHeader className="space-y-3 pb-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex size-11 items-center justify-center rounded-2xl bg-primary/10 text-primary">
              <Map className="size-5" />
            </div>
            <div>
              <CardTitle className="text-xl">{roadmap.title}</CardTitle>
              <p className="mt-1 text-sm text-muted-foreground">{roadmap.introduction}</p>
            </div>
          </div>
          <Badge variant="outline" className="shrink-0">
            {completedCount}/{roadmap.total_steps} understood
          </Badge>
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Sparkles className="size-3.5" />
          Follow these steps in order — each one links a concept to your actual project files.
        </div>
      </CardHeader>
      <CardContent>
        <ol className="relative space-y-0">
          {roadmap.steps.map((step, index) => (
            <RoadmapStepCard
              key={step.step_key}
              step={step}
              isLast={index === roadmap.steps.length - 1}
              understood={understood.has(step.step_key)}
              onToggle={(next) => handleToggle(step.step_key, next)}
            />
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}

function RoadmapStepCard({
  step,
  isLast,
  understood,
  onToggle,
}: {
  step: LearningRoadmapStep;
  isLast: boolean;
  understood: boolean;
  onToggle: (understood: boolean) => void;
}) {
  return (
    <li className="relative flex gap-4 pb-8 last:pb-0">
      {!isLast ? (
        <span
          aria-hidden
          className="absolute left-[15px] top-8 h-[calc(100%-1rem)] w-px bg-border"
        />
      ) : null}

      <div
        className={cn(
          "relative z-10 mt-1 flex size-8 shrink-0 items-center justify-center rounded-full border bg-background",
          understood ? "border-emerald-400 text-emerald-600" : "border-primary/30 text-primary",
        )}
      >
        {understood ? <CheckCircle2 className="size-4" /> : <span className="text-xs font-semibold">{step.order}</span>}
      </div>

      <div
        className={cn(
          "min-w-0 flex-1 rounded-2xl border p-4 transition-colors",
          understood ? "border-emerald-200 bg-emerald-50/50" : "bg-white",
        )}
      >
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
              Step {step.order}
            </p>
            <h3 className="text-base font-semibold">{step.concept_title}</h3>
          </div>
          <Badge variant={difficultyVariant(step.difficulty)}>
            {DIFFICULTY_LABEL[step.difficulty] ?? step.difficulty}
          </Badge>
        </div>

        <p className="mt-3 text-sm leading-7 text-foreground">{step.simple_explanation}</p>

        <div className="mt-4 space-y-2 rounded-xl bg-muted/40 p-3 text-sm">
          <p>
            <span className="font-medium text-foreground">Why it matters: </span>
            {step.why_it_matters}
          </p>
          <p>
            <span className="font-medium text-foreground">In this project: </span>
            {step.project_usage}
          </p>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <Button asChild variant="outline" size="sm">
            <a href={step.resource_url} target="_blank" rel="noreferrer noopener">
              <ExternalLink className="size-3.5" />
              {step.resource_label}
            </a>
          </Button>
          <Button
            type="button"
            size="sm"
            variant={understood ? "secondary" : "default"}
            onClick={() => onToggle(!understood)}
          >
            {understood ? (
              <>
                <CheckCircle2 className="size-3.5" />
                Understood
              </>
            ) : (
              <>
                <Circle className="size-3.5" />
                Mark as understood
              </>
            )}
          </Button>
        </div>
      </div>
    </li>
  );
}
