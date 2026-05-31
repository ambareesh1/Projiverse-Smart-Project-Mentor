"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { LearningPathTimeline } from "@/components/learning/LearningPathTimeline";
import { DiagramViewer } from "@/components/learning/DiagramViewer";
import { ExplanationSection } from "@/components/learning/ExplanationSection";
import { GlossaryPanel } from "@/components/learning/GlossaryPanel";
import { LearnAssistantPanel } from "@/components/learning/LearnAssistantPanel";
import { ProjectLearningSidebar } from "@/components/layout/ProjectLearningSidebar";
import { ProjectOverviewHero } from "@/components/project/ProjectOverviewHero";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LearnPageSkeleton } from "@/components/common/LoadingSkeleton";
import { useProjectLearning } from "@/hooks/use-project-learning";
import { matchTermsForSection } from "@/lib/explanation-utils";
import {
  getDiagramTypesForSection,
  LEARN_SECTION_CATALOG,
} from "@/lib/learn-sections";
import { mapTechStackSummary } from "@/lib/tech-stack-mapper";
import { truncateText } from "@/lib/text-utils";
import type { AnswerLevel } from "@/types/project";
import { BookOpen, Loader2 } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

interface ProjectLearnViewProps {
  projectId: string;
}

export function ProjectLearnView({ projectId }: ProjectLearnViewProps) {
  const { project, explanations, glossary, diagrams, roadmap, isLoading, isError, refetch } =
    useProjectLearning(projectId);

  const [level, setLevel] = useState<AnswerLevel>("beginner");
  const [activeSectionId, setActiveSectionId] = useState("overview");
  const contentRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    contentRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [activeSectionId]);

  const explanationRows = useMemo(
    () =>
      explanations.filter(
        (row) =>
          row.sectionType !== "learning_roadmap" &&
          row.sectionType !== "viva" &&
          row.sectionType !== "industry",
      ),
    [explanations],
  );

  const explanationMap = useMemo(
    () => new Map(explanationRows.map((row) => [row.sectionType, row])),
    [explanationRows],
  );

  const availableSectionTypes = useMemo(
    () => new Set(explanationRows.map((row) => row.sectionType)),
    [explanationRows],
  );

  const activeDefinition =
    LEARN_SECTION_CATALOG.find((section) => section.id === activeSectionId) ??
    LEARN_SECTION_CATALOG[0];

  const activeExplanation =
    activeDefinition.sectionType && activeDefinition.kind === "explanation"
      ? explanationMap.get(activeDefinition.sectionType)
      : undefined;

  const rawSummary =
    explanationMap.get("overview")?.simpleExplanation ??
    project?.description ??
    "Explore your project one section at a time with beginner-friendly explanations.";

  const summary = truncateText(rawSummary);

  const techStack = mapTechStackSummary(project?.tech_stack_summary);

  const sectionDiagrams = useMemo(() => {
    const types = getDiagramTypesForSection(activeSectionId);
    if (types.length === 0) return [];
    return diagrams.filter((diagram) => types.includes(diagram.diagramType));
  }, [activeSectionId, diagrams]);

  const sectionText = activeExplanation
    ? [
        activeExplanation.simpleExplanation,
        activeExplanation.vivaExplanation,
        activeExplanation.industryExplanation,
      ]
        .filter(Boolean)
        .join(" ")
    : "";

  const sectionTerms = useMemo(
    () =>
      activeDefinition.sectionType
        ? matchTermsForSection(sectionText, activeDefinition.sectionType, glossary)
        : glossary.slice(0, 8),
    [activeDefinition.sectionType, glossary, sectionText],
  );

  if (isLoading) {
    return <LearnPageSkeleton />;
  }

  if (isError || !project) {
    return (
      <ErrorState
        message="We could not load your learning content. Make sure the project is processed and the API is running."
        onRetry={() => refetch()}
      />
    );
  }

  if (explanationRows.length === 0 && !roadmap) {
    return (
      <EmptyState
        icon={BookOpen}
        title="Learning content is not ready yet"
        description="Your project is still being analyzed, or explanations have not been generated. Check processing status first."
        actionLabel="View processing"
        href={`/projects/${projectId}/processing`}
      />
    );
  }

  return (
    <div className="space-y-6 pb-10">
      <ProjectOverviewHero
        mode="learn"
        projectId={projectId}
        title={project.title}
        summary={summary}
        techStack={techStack}
        level={level}
        onLevelChange={setLevel}
      />

      {roadmap ? <LearningPathTimeline projectId={projectId} roadmap={roadmap} /> : null}

      <div className="grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)] xl:grid-cols-[240px_minmax(0,1fr)_320px]">
        <ProjectLearningSidebar
          activeSectionId={activeSectionId}
          onSectionChange={setActiveSectionId}
          availableSectionTypes={availableSectionTypes}
          hasDiagrams={diagrams.length > 0}
          hasGlossary={glossary.length > 0}
        />

        <div ref={contentRef} className="min-w-0 scroll-mt-24 space-y-4">
          {project.status === "processing" ? (
            <Card className="border-amber-200 bg-amber-50/80">
              <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-2 text-sm text-amber-900">
                  <Loader2 className="size-4 animate-spin" />
                  Analysis is still running — some sections may update soon.
                </div>
                <Button asChild variant="outline" size="sm">
                  <Link href={`/projects/${projectId}/processing`}>View progress</Link>
                </Button>
              </CardContent>
            </Card>
          ) : null}

          {activeDefinition.kind === "explanation" && activeExplanation ? (
            <ExplanationSection
              projectId={projectId}
              section={activeExplanation}
              level={level}
              glossaryTerms={glossary}
              diagrams={sectionDiagrams}
              onLevelChange={setLevel}
            />
          ) : null}

          {activeDefinition.kind === "explanation" && !activeExplanation ? (
            <EmptyState
              icon={BookOpen}
              title={`${activeDefinition.label} is not available yet`}
              description={activeDefinition.description}
            />
          ) : null}

          {activeDefinition.kind === "diagrams" ? (
            <DiagramViewer diagrams={diagrams} />
          ) : null}

          {activeDefinition.kind === "glossary" ? (
            <GlossaryPanel terms={glossary} title="Project glossary" />
          ) : null}
        </div>

        <LearnAssistantPanel
          projectId={projectId}
          sectionId={activeSectionId}
          sectionLabel={activeDefinition.label}
          sectionTerms={sectionTerms}
          allTerms={glossary}
          className="hidden xl:block"
        />
      </div>

      <LearnAssistantPanel
        projectId={projectId}
        sectionId={activeSectionId}
        sectionLabel={activeDefinition.label}
        sectionTerms={sectionTerms}
        allTerms={glossary}
        className="xl:hidden"
        collapsible
      />
    </div>
  );
}
