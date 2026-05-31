"use client";

import Link from "next/link";
import {
  ArrowUpRight,
  CheckCircle2,
  Lightbulb,
  RefreshCw,
  Rocket,
  Shield,
  Sparkles,
  TrendingUp,
  Wrench,
} from "lucide-react";
import { useMemo } from "react";

import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LearnPageSkeleton } from "@/components/common/LoadingSkeleton";
import { Callout } from "@/components/ui/callout";
import { CodeFileBlock } from "@/components/learning/CodeFileBlock";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { useProjectIndustryUpgrade } from "@/hooks/use-project-industry-upgrade";
import {
  DIFFICULTY_BADGE,
  maturityScoreColor,
  PRIORITY_BADGE,
  UI_GROUP_LABELS,
  UI_GROUP_ORDER,
} from "@/lib/industry-upgrade-utils";
import { cn } from "@/lib/utils";
import type { IndustryImprovement, ImprovementUiGroup } from "@/services/industry-upgrade";

interface ProjectIndustryUpgradeViewProps {
  projectId: string;
}

const GROUP_ICONS: Record<ImprovementUiGroup, typeof Shield> = {
  priority: Rocket,
  security: Shield,
  scalability: TrendingUp,
  code_quality: Wrench,
  deployment: ArrowUpRight,
};

function buildAskUrl(projectId: string, prompt: string): string {
  return `/projects/${projectId}/ask?${new URLSearchParams({ q: prompt }).toString()}`;
}

function ImprovementCard({
  projectId,
  item,
}: {
  projectId: string;
  item: IndustryImprovement;
}) {
  const priorityBadge = PRIORITY_BADGE[item.priority];
  const difficultyBadge = DIFFICULTY_BADGE[item.difficulty];

  return (
    <Card
      className={cn(
        "border-primary/10 shadow-card",
        item.already_present && "border-emerald-200 bg-emerald-50/40",
      )}
    >
      <CardHeader className="space-y-3 pb-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <CardTitle className="text-base leading-snug">{item.title}</CardTitle>
          <div className="flex flex-wrap gap-2">
            {item.already_present ? (
              <Badge variant="secondary" className="gap-1 text-emerald-700">
                <CheckCircle2 className="size-3" />
                Already in project
              </Badge>
            ) : (
              <Badge variant={priorityBadge.variant}>{priorityBadge.label}</Badge>
            )}
            <Badge variant={difficultyBadge.variant}>{difficultyBadge.label}</Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        <Callout variant="industry" title="Why it matters">
          {item.why_it_matters}
        </Callout>

        {!item.already_present ? (
          <Callout variant="tip" title="How to add it">
            {item.how_to_add}
          </Callout>
        ) : (
          <Callout variant="usage">
            Nice — your project already includes signals of this practice. You can still refine
            and document it for viva or interviews.
          </Callout>
        )}

        <CodeFileBlock path={item.example_file_location} />

        {!item.already_present ? (
          <Button asChild variant="outline" size="sm">
            <Link
              href={buildAskUrl(
                projectId,
                `Help me add this industry improvement to my project: ${item.title}. ${item.how_to_add}`,
              )}
            >
              <Lightbulb className="size-3.5" />
              Ask AI how to implement
            </Link>
          </Button>
        ) : null}
      </CardContent>
    </Card>
  );
}

function ImprovementSection({
  projectId,
  group,
  items,
}: {
  projectId: string;
  group: ImprovementUiGroup;
  items: IndustryImprovement[];
}) {
  if (items.length === 0) return null;
  const Icon = GROUP_ICONS[group];

  return (
    <section className="space-y-4">
      <div className="flex items-center gap-2">
        <div className="flex size-9 items-center justify-center rounded-xl bg-primary/10 text-primary">
          <Icon className="size-4" />
        </div>
        <h2 className="text-lg font-semibold">{UI_GROUP_LABELS[group]}</h2>
      </div>
      <div className="grid gap-4">
        {items.map((item) => (
          <ImprovementCard key={item.improvement_key} projectId={projectId} item={item} />
        ))}
      </div>
    </section>
  );
}

export function ProjectIndustryUpgradeView({ projectId }: ProjectIndustryUpgradeViewProps) {
  const { upgrade, isLoading, isError, refetch, regenerate, isRegenerating } =
    useProjectIndustryUpgrade(projectId);

  const grouped = useMemo(() => {
    if (!upgrade) return new Map<ImprovementUiGroup, IndustryImprovement[]>();

    const map = new Map<ImprovementUiGroup, IndustryImprovement[]>(
      UI_GROUP_ORDER.map((group) => [group, []]),
    );

    const missing = upgrade.improvements.filter((item) => !item.already_present);
    const priorityItems = missing
      .filter((item) => item.priority === "high")
      .slice(0, 5);

    map.set("priority", priorityItems);

    for (const item of missing) {
      if (item.ui_group === "security") map.get("security")!.push(item);
      if (item.ui_group === "scalability") map.get("scalability")!.push(item);
      if (item.ui_group === "code_quality") map.get("code_quality")!.push(item);
      if (item.ui_group === "deployment") map.get("deployment")!.push(item);
    }

    return map;
  }, [upgrade]);

  if (isLoading) return <LearnPageSkeleton />;
  if (isError || !upgrade) {
    return (
      <ErrorState
        title="Could not load industry upgrade advisor"
        description="We could not fetch upgrade recommendations for this project."
        onRetry={() => refetch()}
      />
    );
  }

  if (upgrade.total_improvements === 0) {
    return (
      <EmptyState
        icon={Rocket}
        title="No recommendations yet"
        description="Generate industry upgrade guidance from your latest project analysis."
        action={
          <Button onClick={() => regenerate()} disabled={isRegenerating}>
            {isRegenerating ? "Generating..." : "Generate advisor"}
          </Button>
        }
      />
    );
  }

  const presentCount = upgrade.improvements.filter((item) => item.already_present).length;

  return (
    <div className="mx-auto max-w-4xl space-y-8 pb-10">
      <Card className="overflow-hidden border-primary/10 bg-gradient-to-br from-primary/5 via-white to-highlight/10 shadow-card">
        <CardContent className="space-y-5 p-6 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <Badge variant="highlight" className="gap-1">
                <Sparkles className="size-3" />
                Industry upgrade
              </Badge>
              <h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">{upgrade.title}</h1>
              <p className="mt-2 max-w-2xl text-sm leading-7 text-muted-foreground sm:text-base">
                {upgrade.introduction}
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => regenerate()}
              disabled={isRegenerating}
            >
              <RefreshCw className={cn("size-3.5", isRegenerating && "animate-spin")} />
              Regenerate
            </Button>
          </div>

          <div className="grid gap-4 sm:grid-cols-[1fr_auto] sm:items-end">
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">Maturity score</span>
                <span className={cn("font-semibold", maturityScoreColor(upgrade.maturity_score))}>
                  {upgrade.maturity_score}/100
                </span>
              </div>
              <Progress value={upgrade.maturity_score} className="h-2.5" />
              <p className="text-sm font-medium text-foreground">{upgrade.maturity_label}</p>
            </div>
            <Badge variant="outline" className="h-fit px-3 py-1.5 text-sm">
              {presentCount}/{upgrade.total_improvements} practices detected
            </Badge>
          </div>

          <Callout variant="simple">{upgrade.encouragement}</Callout>
        </CardContent>
      </Card>

      {UI_GROUP_ORDER.map((group) => (
        <ImprovementSection
          key={group}
          projectId={projectId}
          group={group}
          items={grouped.get(group) ?? []}
        />
      ))}

      {upgrade.missing_count === 0 ? (
        <Card className="border-emerald-200 bg-emerald-50/50">
          <CardContent className="p-5 text-sm leading-7 text-emerald-900">
            You already cover the main industry practices we look for. Focus on demo polish, README
            documentation, and being ready to explain your architecture confidently.
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
