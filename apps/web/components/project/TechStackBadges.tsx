import { Badge } from "@/components/ui/badge";
import type { TechStackSummary } from "@/types/project";

interface TechStackBadgesProps {
  stack: TechStackSummary;
  max?: number;
}

export function TechStackBadges({ stack, max = 6 }: TechStackBadgesProps) {
  const items = [
    ...(stack.frontend ?? []).map((item) => ({ label: item, kind: "frontend" as const })),
    ...(stack.backend ?? []).map((item) => ({ label: item, kind: "backend" as const })),
    ...(stack.database ?? []).map((item) => ({ label: item, kind: "database" as const })),
    ...(stack.other ?? []).map((item) => ({ label: item, kind: "other" as const })),
  ].slice(0, max);

  if (items.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1.5">
      {items.map((item) => (
        <Badge
          key={`${item.kind}-${item.label}`}
          variant={item.kind === "frontend" ? "highlight" : "secondary"}
        >
          {item.label}
        </Badge>
      ))}
    </div>
  );
}
