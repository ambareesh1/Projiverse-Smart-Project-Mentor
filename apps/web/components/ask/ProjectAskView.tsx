"use client";

import { ProjectAskPanel } from "@/components/ask/ProjectAskPanel";
import { ErrorState } from "@/components/common/ErrorState";
import { GlossaryPanel } from "@/components/learning/GlossaryPanel";
import { useProjectLearning } from "@/hooks/use-project-learning";
import { SUGGESTED_QUESTIONS } from "@/lib/mock-data";

interface ProjectAskViewProps {
  projectId: string;
}

export function ProjectAskView({ projectId }: ProjectAskViewProps) {
  const { glossary, isLoading, isError, refetch } = useProjectLearning(projectId);

  if (isLoading) {
    return (
      <div className="grid gap-6 xl:grid-cols-[1fr_320px]">
        <div className="min-h-[70vh] animate-pulse rounded-3xl border border-primary/10 bg-white/80 shadow-card" />
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Could not load ask page"
        message="We could not load project context for Q&A. Check that the API is running."
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_320px]">
      <ProjectAskPanel projectId={projectId} suggestedQuestions={SUGGESTED_QUESTIONS} />
      <div className="hidden xl:block">
        <GlossaryPanel
          terms={glossary.slice(0, 12)}
          title="Key terms"
          compact
          className="sticky top-24"
        />
      </div>
    </div>
  );
}
