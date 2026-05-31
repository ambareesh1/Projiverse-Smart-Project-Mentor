"use client";

import { use } from "react";

import { ProjectAskView } from "@/components/ask/ProjectAskView";

export default function ProjectAskPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = use(params);
  return <ProjectAskView projectId={projectId} />;
}
