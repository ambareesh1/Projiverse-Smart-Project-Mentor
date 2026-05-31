import Link from "next/link";
import { ArrowRight, FolderGit2 } from "lucide-react";

import { ProjectStatusBadge, formatRelativeDate } from "@/lib/project-utils";
import { TechStackBadges } from "@/components/project/TechStackBadges";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { ProjectListItem } from "@/types/project";
import { cn } from "@/lib/utils";

interface ProjectCardProps {
  project: ProjectListItem;
}

export function ProjectCard({ project }: ProjectCardProps) {
  const href =
    project.status === "processing"
      ? `/projects/${project.id}/processing`
      : project.status === "completed"
        ? `/projects/${project.id}/learn`
        : `/projects/${project.id}`;

  return (
    <Card className="group overflow-hidden border-primary/10 bg-white/85 shadow-card transition-all hover:-translate-y-0.5 hover:border-primary/20 hover:shadow-soft">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex size-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-primary/15 to-primary/5 text-primary">
              <FolderGit2 className="size-5" />
            </div>
            <div>
              <CardTitle className="text-base leading-snug">{project.title}</CardTitle>
              <p className="mt-1.5 text-xs text-muted-foreground">
                Updated {formatRelativeDate(project.updatedAt)}
              </p>
            </div>
          </div>
          <ProjectStatusBadge status={project.status} />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="line-clamp-2 min-h-[2.5rem] text-sm leading-6 text-muted-foreground">
          {project.description ?? "Your mentor will summarize this project after analysis."}
        </p>
        {project.techStack ? <TechStackBadges stack={project.techStack} max={4} /> : null}
        <Button
          asChild
          variant="outline"
          className={cn(
            "w-full justify-between rounded-xl border-primary/15 bg-white/80",
            "group-hover:border-primary/30 group-hover:bg-primary/[0.03]",
          )}
        >
          <Link href={href}>
            {project.status === "completed" ? "Continue learning" : "Open project"}
            <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" />
          </Link>
        </Button>
      </CardContent>
    </Card>
  );
}
