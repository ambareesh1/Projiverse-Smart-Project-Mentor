"use client";

import { mapTechStackSummary } from "@/lib/tech-stack-mapper";
import { ProjectOverviewHero } from "@/components/project/ProjectOverviewHero";
import { DiagramViewer } from "@/components/learning/DiagramViewer";
import { RelatedResources } from "@/components/learning/RelatedResources";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LearnPageSkeleton } from "@/components/common/LoadingSkeleton";
import { useProjectLearning } from "@/hooks/use-project-learning";
import type { ProjectDetail, ProjectStatus } from "@/types/project";
import { BookOpen } from "lucide-react";

interface ProjectOverviewViewProps {
  projectId: string;
}

export function ProjectOverviewView({ projectId }: ProjectOverviewViewProps) {
  const { project, diagrams, glossary, isLoading, isError, refetch } =
    useProjectLearning(projectId);

  if (isLoading) {
    return <LearnPageSkeleton />;
  }

  if (isError || !project) {
    return (
      <ErrorState
        title="Could not load project"
        message="We could not fetch this project. Check that the API is running and the project exists."
        onRetry={() => refetch()}
      />
    );
  }

  const techStack = mapTechStackSummary(project.tech_stack_summary);
  const detail: ProjectDetail = {
    id: project.id,
    title: project.title,
    description: project.description ?? undefined,
    status: project.status as ProjectStatus,
    sourceType: project.source_type === "github" ? "github" : "zip",
    techStack: techStack ?? undefined,
    updatedAt: project.updated_at,
  };

  const resources = glossary
    .filter((term) => term.resourceUrl)
    .slice(0, 4)
    .map((term) => ({
      title: term.term,
      url: term.resourceUrl!,
      type: "Glossary",
    }));

  return (
    <div className="space-y-6 pb-10">
      <ProjectOverviewHero project={detail} />
      {diagrams.length > 0 ? (
        <div className="grid gap-6 xl:grid-cols-3">
          <div className="xl:col-span-2">
            <DiagramViewer diagrams={diagrams} />
          </div>
          {resources.length > 0 ? (
            <RelatedResources resources={resources} />
          ) : null}
        </div>
      ) : (
        <EmptyState
          icon={BookOpen}
          title="Diagrams will appear here"
          description="Once analysis completes, architecture diagrams show up on this overview."
          actionLabel="View processing"
          href={`/projects/${projectId}/processing`}
        />
      )}
    </div>
  );
}
