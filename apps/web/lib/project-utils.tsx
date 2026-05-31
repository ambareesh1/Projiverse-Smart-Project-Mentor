import type { ProjectStatus } from "@/types/project";
import { Badge } from "@/components/ui/badge";

const STATUS_LABELS: Record<ProjectStatus, string> = {
  draft: "Draft",
  uploaded: "Uploaded",
  processing: "Processing",
  completed: "Ready",
  failed: "Failed",
};

const STATUS_VARIANT: Record<
  ProjectStatus,
  "muted" | "warning" | "success" | "destructive" | "default"
> = {
  draft: "muted",
  uploaded: "default",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

export function ProjectStatusBadge({ status }: { status: ProjectStatus }) {
  return (
    <Badge variant={STATUS_VARIANT[status]}>{STATUS_LABELS[status]}</Badge>
  );
}

export function formatRelativeDate(iso: string): string {
  const date = new Date(iso);
  return date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}
