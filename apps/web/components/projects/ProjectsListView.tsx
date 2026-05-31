"use client";

import Link from "next/link";
import { FolderPlus } from "lucide-react";

import { AppShell } from "@/components/layout/AppShell";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { PageHeader } from "@/components/common/PageHeader";
import { ProjectCardSkeleton } from "@/components/common/LoadingSkeleton";
import { ProjectCard } from "@/components/project/ProjectCard";
import { Button } from "@/components/ui/button";
import { useProjectsList } from "@/hooks/use-projects-list";

export function ProjectsListView() {
  const { data: projects = [], isLoading, isError, refetch } = useProjectsList();

  return (
    <AppShell>
      <div className="page-shell">
        <PageHeader
          title="Your projects"
          description="Every uploaded or imported college project — explained step by step by your AI mentor."
          actions={
            <Button asChild>
              <Link href="/projects/new">
                <FolderPlus className="size-4" />
                New project
              </Link>
            </Button>
          }
        />

        {isError ? (
          <ErrorState
            title="Could not load projects"
            message="We could not reach the API. Start the backend or check your connection."
            onRetry={() => refetch()}
          />
        ) : isLoading ? (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 6 }).map((_, index) => (
              <ProjectCardSkeleton key={index} />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <EmptyState
            icon={FolderPlus}
            title="No projects yet"
            description="Upload your first project as a ZIP file or import from GitHub. We'll explain it like a patient mentor."
            actionLabel="Upload your first project"
            href="/projects/new"
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {projects.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
