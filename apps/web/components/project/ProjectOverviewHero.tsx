import Link from "next/link";
import { ArrowRight, Mic, MessageCircleQuestion, Sparkles } from "lucide-react";

import { DifficultyToggle } from "@/components/learning/DifficultyToggle";
import { TechStackBadges } from "@/components/project/TechStackBadges";
import { ProjectStatusBadge } from "@/lib/project-utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { AnswerLevel, ProjectDetail, TechStackSummary } from "@/types/project";

type ProjectOverviewHeroProps =
  | {
      mode?: "overview";
      project: ProjectDetail;
    }
  | {
      mode: "learn";
      projectId: string;
      title: string;
      summary: string;
      techStack: TechStackSummary | null;
      level: AnswerLevel;
      onLevelChange: (level: AnswerLevel) => void;
    };

const LEVEL_BADGE: Record<AnswerLevel, string> = {
  beginner: "Beginner mode",
  viva: "Viva mode",
  industry: "Industry mode",
};

export function ProjectOverviewHero(props: ProjectOverviewHeroProps) {
  if (props.mode === "learn") {
    const { projectId, title, summary, techStack, level, onLevelChange } = props;

    return (
      <Card className="overflow-hidden border-primary/10 bg-gradient-to-br from-primary/5 via-white to-highlight/10 shadow-card">
        <CardContent className="p-6 sm:p-8">
          <div className="flex flex-col gap-6">
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="highlight" className="gap-1">
                  <Sparkles className="size-3" />
                  Guided learning
                </Badge>
                <Badge variant="outline">{LEVEL_BADGE[level]}</Badge>
              </div>
              <div>
                <p className="text-sm font-medium text-primary">Your project course</p>
                <h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
                  {title}
                </h1>
                <p className="mt-3 max-w-3xl text-sm leading-7 text-muted-foreground sm:text-base">
                  {summary}
                </p>
              </div>
              {techStack ? <TechStackBadges stack={techStack} max={8} /> : null}
            </div>

            <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Understanding level
                </p>
                <DifficultyToggle value={level} onChange={onLevelChange} />
              </div>
              <div className="flex flex-wrap gap-2">
                <Button asChild>
                  <Link href={`/projects/${projectId}/ask`}>
                    <MessageCircleQuestion className="size-4" />
                    Ask AI
                  </Link>
                </Button>
                <Button variant="outline" disabled title="Voice explanations coming soon">
                  <Mic className="size-4" />
                  Voice (soon)
                </Button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    );
  }

  const { project } = props;
  const primaryAction =
    project.status === "completed"
      ? { href: `/projects/${project.id}/learn`, label: "Start learning" }
      : project.status === "processing"
        ? { href: `/projects/${project.id}/processing`, label: "View processing" }
        : { href: `/projects/${project.id}/processing`, label: "Start analysis" };

  return (
    <Card className="overflow-hidden border-primary/10 bg-gradient-to-br from-white via-white to-primary/5 shadow-card">
      <CardContent className="p-6 sm:p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <ProjectStatusBadge status={project.status} />
              <span className="rounded-full bg-highlight/20 px-2.5 py-0.5 text-xs font-medium text-highlight-foreground">
                AI Learning Cockpit
              </span>
            </div>
            <div>
              <div className="mb-2 flex items-center gap-2 text-primary">
                <Sparkles className="size-5" />
                <span className="text-sm font-medium">Your project workspace</span>
              </div>
              <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
                {project.title}
              </h1>
              <p className="mt-2 max-w-2xl text-muted-foreground">
                {project.description ??
                  "Upload and analyze your project to unlock beginner-friendly explanations, diagrams, and viva prep."}
              </p>
            </div>
            {project.techStack ? <TechStackBadges stack={project.techStack} /> : null}
          </div>
          <div className="flex flex-col gap-2 sm:flex-row lg:flex-col">
            <Button asChild size="lg">
              <Link href={primaryAction.href}>
                {primaryAction.label}
                <ArrowRight className="size-4" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="lg">
              <Link href={`/projects/${project.id}/ask`}>Ask a question</Link>
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
