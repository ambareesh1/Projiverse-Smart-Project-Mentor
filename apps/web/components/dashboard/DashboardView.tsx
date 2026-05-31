"use client";

import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Clock3,
  FolderPlus,
  Loader2,
  Sparkles,
} from "lucide-react";

import { AppShell } from "@/components/layout/AppShell";
import { ErrorState } from "@/components/common/ErrorState";
import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { ProjectCardSkeleton } from "@/components/common/LoadingSkeleton";
import { StatCard } from "@/components/common/StatCard";
import { ProjectCard } from "@/components/project/ProjectCard";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useProjectsList } from "@/hooks/use-projects-list";

export function DashboardView() {
  const { data: projects = [], isLoading, isError, isFetching, refetch } = useProjectsList();

  const readyCount = projects.filter((p) => p.status === "completed").length;
  const processingCount = projects.filter((p) => p.status === "processing").length;
  const recent = projects.slice(0, 3);

  return (
    <AppShell>
      <div className="page-shell">
        <PageHeader
          eyebrow="Welcome back"
          eyebrowIcon={Sparkles}
          title="Your learning space"
          description="Pick up where you left off, upload a new project, or ask your AI mentor about your code."
        />

        {isError ? (
          <ErrorState
            title="Could not load projects"
            message="We could not reach the API. Start the backend or check your connection."
            onRetry={() => refetch()}
          />
        ) : null}

        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard label="Total projects" value={projects.length} icon={BookOpen} tone="primary" />
          <StatCard
            label="Ready to learn"
            value={readyCount}
            hint="Fully analyzed projects"
            tone="success"
          />
          <StatCard
            label="In progress"
            value={processingCount}
            hint="Still being analyzed"
            icon={Clock3}
            tone="warning"
          />
        </div>

        <Card className="overflow-hidden border-primary/15 bg-gradient-to-br from-primary/[0.07] via-white to-highlight/10 shadow-card">
          <CardContent className="flex flex-col gap-5 p-6 sm:flex-row sm:items-center sm:justify-between sm:p-8">
            <div className="flex items-start gap-4">
              <div className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-primary text-primary-foreground shadow-soft">
                <Sparkles className="size-6" />
              </div>
              <div>
                <h2 className="text-lg font-semibold tracking-tight">
                  Your AI mentor is ready
                </h2>
                <p className="mt-1 max-w-lg text-sm leading-6 text-muted-foreground">
                  Upload a college project ZIP and get step-by-step explanations — from basics
                  to viva prep and industry upgrades.
                </p>
              </div>
            </div>
            <Button asChild size="lg" className="shrink-0">
              <Link href="/projects/new">
                <FolderPlus className="size-4" />
                Upload new project
              </Link>
            </Button>
          </CardContent>
        </Card>

        <section className="space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Continue learning</h2>
              <p className="text-sm text-muted-foreground">
                {isFetching && !isLoading ? (
                  <span className="inline-flex items-center gap-1.5">
                    <Loader2 className="size-3 animate-spin" />
                    Refreshing…
                  </span>
                ) : (
                  "Your most recent projects"
                )}
              </p>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href="/projects">
                View all
                <ArrowRight className="size-4" />
              </Link>
            </Button>
          </div>

          {isLoading ? (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {Array.from({ length: 3 }).map((_, index) => (
                <ProjectCardSkeleton key={index} />
              ))}
            </div>
          ) : recent.length === 0 ? (
            <EmptyState
              icon={FolderPlus}
              title="No projects yet"
              description="Upload your first project to start learning with your AI mentor."
              actionLabel="Upload project"
              href="/projects/new"
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {recent.map((project) => (
                <ProjectCard key={project.id} project={project} />
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
