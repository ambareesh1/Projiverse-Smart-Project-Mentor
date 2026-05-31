"use client";

import { use } from "react";

import { ProjectLearnView } from "@/components/project/ProjectLearnView";

export default function ProjectLearnPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = use(params);

  return <ProjectLearnView projectId={projectId} />;
}
