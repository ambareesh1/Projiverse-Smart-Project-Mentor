"use client";

import { use } from "react";

import { ProjectIndustryUpgradeView } from "@/components/industry/ProjectIndustryUpgradeView";

export default function ProjectIndustryUpgradePage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = use(params);

  return <ProjectIndustryUpgradeView projectId={projectId} />;
}
