"use client";

import { use } from "react";

import { ProjectVivaView } from "@/components/viva/ProjectVivaView";

export default function ProjectVivaPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = use(params);

  return <ProjectVivaView projectId={projectId} />;
}
