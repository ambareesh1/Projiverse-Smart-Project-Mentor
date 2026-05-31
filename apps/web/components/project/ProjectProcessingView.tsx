"use client";

import Link from "next/link";
import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Loader2,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";

import { ProcessingStatusTimeline } from "@/components/project/ProcessingStatusTimeline";
import { TechStackBadges } from "@/components/project/TechStackBadges";
import { ErrorState } from "@/components/common/ErrorState";
import { PageHeaderSkeleton } from "@/components/common/LoadingSkeleton";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useProjectProcessingStatus } from "@/hooks/use-project-processing-status";
import { resolveVisualStatus } from "@/lib/processing-steps";
import { mapTechStackSummary } from "@/lib/tech-stack-mapper";
import { retryProjectProcessing } from "@/services/project-status";
import { ApiClientError } from "@/lib/api/types";

interface ProjectProcessingViewProps {
  projectId: string;
}

export function ProjectProcessingView({ projectId }: ProjectProcessingViewProps) {
  const { status, project, isLoading, isError, error, refetch } =
    useProjectProcessingStatus(projectId);
  const [isRetrying, setIsRetrying] = useState(false);

  const job = status?.latest_job;
  const progress = job?.progress_percentage ?? 0;
  const currentStep = job?.current_step;
  const visualStatus = status
    ? resolveVisualStatus(status.status, job?.status)
    : "processing";
  const techStack = mapTechStackSummary(project?.tech_stack_summary);

  async function handleRetry() {
    setIsRetrying(true);
    try {
      await retryProjectProcessing(projectId);
      toast.success("Processing restarted", {
        description: "We are analyzing your project again.",
      });
      await refetch();
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Could not restart processing. Please try again.";
      toast.error("Retry failed", { description: message });
    } finally {
      setIsRetrying(false);
    }
  }

  if (isLoading && !status) {
    return (
      <div className="mx-auto max-w-3xl space-y-6">
        <PageHeaderSkeleton />
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="size-4 animate-spin" />
              Loading processing status…
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (isError && !status) {
    return (
      <div className="mx-auto max-w-3xl">
        <ErrorState
          message={
            error?.message ??
            "We could not load processing status. Check that the API is running."
          }
          onRetry={() => refetch()}
        />
      </div>
    );
  }

  const isCompleted = visualStatus === "completed";
  const isFailed = visualStatus === "failed";
  const isProcessing = visualStatus === "processing";

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <section
        className={
          isCompleted
            ? "rounded-3xl border border-emerald-200/80 bg-gradient-to-br from-emerald-50 via-white to-primary/5 p-6 shadow-card sm:p-8"
            : isFailed
              ? "rounded-3xl border border-destructive/20 bg-gradient-to-br from-red-50/80 via-white to-primary/5 p-6 shadow-card sm:p-8"
              : "rounded-3xl border border-primary/15 bg-gradient-to-br from-primary/5 via-white to-highlight/10 p-6 shadow-card sm:p-8"
        }
      >
        <div className="flex items-start gap-4">
          <div
            className={
              isCompleted
                ? "flex size-12 shrink-0 items-center justify-center rounded-2xl bg-emerald-600 text-white"
                : isFailed
                  ? "flex size-12 shrink-0 items-center justify-center rounded-2xl bg-destructive text-white"
                  : "flex size-12 shrink-0 items-center justify-center rounded-2xl bg-primary text-primary-foreground"
            }
          >
            {isCompleted ? (
              <Sparkles className="size-6 animate-pulse" />
            ) : isFailed ? (
              <AlertCircle className="size-6" />
            ) : (
              <Loader2 className="size-6 animate-spin" />
            )}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs font-medium uppercase tracking-wide text-primary">
              Step 2 · Your mentor is reading your code
            </p>
            <h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
              {isCompleted
                ? "Your project is ready!"
                : isFailed
                  ? "Analysis needs another try"
                  : "Analyzing your project…"}
            </h1>
            <p className="mt-2 text-sm leading-6 text-muted-foreground sm:text-base">
              {isCompleted
                ? "Explanations, diagrams, and glossary are ready. Start learning whenever you are."
                : isFailed
                  ? "Something went wrong during analysis. You can retry without uploading again."
                  : "We are reading the code, detecting architecture, and preparing student-friendly explanations."}
            </p>
            {project?.title ? (
              <p className="mt-3 text-sm font-medium">{project.title}</p>
            ) : null}
            {techStack ? (
              <div className="mt-4">
                <p className="mb-2 text-xs font-medium text-muted-foreground">
                  Detected tech stack
                </p>
                <TechStackBadges stack={techStack} />
              </div>
            ) : null}
          </div>
        </div>

        {isCompleted ? (
          <div className="mt-6 flex flex-col gap-3 sm:flex-row">
            <Button asChild size="lg">
              <Link href={`/projects/${projectId}/learn`}>
                Start Learning
                <ArrowRight className="size-4" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="lg">
              <Link href={`/projects/${projectId}`}>View overview</Link>
            </Button>
          </div>
        ) : null}
      </section>

      {isFailed ? (
        <Card className="border-destructive/30 bg-destructive/5">
          <CardContent className="space-y-4 p-6">
            <div>
              <h2 className="font-semibold text-destructive">Processing failed</h2>
              <p className="mt-2 text-sm text-muted-foreground">
                {job?.error_message ??
                  "We could not finish analyzing this project. This can happen if files are missing or the repository is too large."}
              </p>
              <p className="mt-2 text-sm text-muted-foreground">
                Tip: Make sure your upload completed successfully, then click retry. If the
                problem continues, try re-uploading the project.
              </p>
            </div>
            <Button onClick={handleRetry} disabled={isRetrying}>
              {isRetrying ? (
                <>
                  <Loader2 className="animate-spin" />
                  Retrying…
                </>
              ) : (
                <>
                  <RefreshCw className="size-4" />
                  Retry analysis
                </>
              )}
            </Button>
          </CardContent>
        </Card>
      ) : null}

      <Card className="overflow-hidden border-primary/10 shadow-card">
        <CardContent className="p-6 sm:p-8">
          <ProcessingStatusTimeline
            currentStep={currentStep}
            progress={isCompleted ? 100 : progress}
            status={visualStatus}
          />
        </CardContent>
      </Card>

      {isProcessing ? (
        <p className="text-center text-xs text-muted-foreground">
          Updating every 3 seconds · please keep this tab open
        </p>
      ) : null}
    </div>
  );
}
