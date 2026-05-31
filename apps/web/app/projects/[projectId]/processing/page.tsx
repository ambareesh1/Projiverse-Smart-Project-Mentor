import { ProjectProcessingView } from "@/components/project/ProjectProcessingView";

export default async function ProjectProcessingPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;

  return <ProjectProcessingView projectId={projectId} />;
}
