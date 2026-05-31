import {
  CheckCircle2,
  Circle,
  Loader2,
  XCircle,
} from "lucide-react";

import {
  PROCESSING_UI_STEPS,
  resolveActiveStepIndex,
  type ProcessingVisualStatus,
} from "@/lib/processing-steps";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";

interface ProcessingStatusTimelineProps {
  currentStep?: string | null;
  progress?: number;
  status?: ProcessingVisualStatus;
}

export function ProcessingStatusTimeline({
  currentStep,
  progress = 0,
  status = "processing",
}: ProcessingStatusTimelineProps) {
  const activeIndex = resolveActiveStepIndex(currentStep, progress);

  return (
    <div className="space-y-6">
      <div>
        <div className="mb-2 flex items-center justify-between text-sm">
          <span className="font-medium">Overall progress</span>
          <span className="tabular-nums text-muted-foreground">{progress}%</span>
        </div>
        <Progress value={progress} className="h-3" />
      </div>

      <ol className="space-y-2 sm:space-y-3">
        {PROCESSING_UI_STEPS.map((step, index) => {
          const isComplete =
            status === "completed"
              ? true
              : status === "failed"
                ? index < activeIndex
                : index < activeIndex;
          const isCurrent = status === "processing" && index === activeIndex;
          const isFailed = status === "failed" && index === activeIndex;

          const Icon = step.icon;

          return (
            <li
              key={step.id}
              className={cn(
                "flex items-start gap-3 rounded-2xl border px-4 py-3 transition-all",
                isCurrent && "border-primary/40 bg-primary/5 shadow-soft",
                isFailed && "border-destructive/40 bg-destructive/5",
                isComplete && !isCurrent && "border-border/60 bg-white/80",
                !isComplete && !isCurrent && !isFailed && "border-transparent bg-muted/20",
              )}
            >
              <div
                className={cn(
                  "mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-xl",
                  isComplete && "bg-emerald-100 text-emerald-700",
                  isCurrent && "bg-primary/15 text-primary",
                  isFailed && "bg-destructive/10 text-destructive",
                  !isComplete && !isCurrent && !isFailed && "bg-muted text-muted-foreground",
                )}
              >
                {isComplete ? (
                  <CheckCircle2 className="size-4" />
                ) : isCurrent ? (
                  <Loader2 className="size-4 animate-spin" />
                ) : isFailed ? (
                  <XCircle className="size-4" />
                ) : (
                  <Icon className="size-4" />
                )}
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">{step.label}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">{step.description}</p>
              </div>
              {!isComplete && !isCurrent && !isFailed ? (
                <Circle className="mt-2 size-4 shrink-0 text-muted-foreground/30" />
              ) : null}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
