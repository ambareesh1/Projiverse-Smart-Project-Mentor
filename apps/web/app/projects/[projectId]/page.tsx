"use client";

import { use } from "react";

import { ProjectOverviewView } from "@/components/project/ProjectOverviewView";

export default function ProjectOverviewPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = use(params);
  return <ProjectOverviewView projectId={projectId} />;
}
