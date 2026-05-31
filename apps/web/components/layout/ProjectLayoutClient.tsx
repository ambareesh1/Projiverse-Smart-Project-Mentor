"use client";

import { usePathname } from "next/navigation";

import { AppShell } from "@/components/layout/AppShell";
import { ProjectNavSidebar } from "@/components/layout/ProjectNavSidebar";

interface ProjectLayoutClientProps {
  projectId: string;
  children: React.ReactNode;
}

export function ProjectLayoutClient({
  projectId,
  children,
}: ProjectLayoutClientProps) {
  const pathname = usePathname();
  const isLearnPage = pathname.includes("/learn");

  if (isLearnPage) {
    return <AppShell>{children}</AppShell>;
  }

  return (
    <AppShell
      sidebar={
        <ProjectNavSidebar projectId={projectId} projectTitle="Your project" />
      }
    >
      {children}
    </AppShell>
  );
}
