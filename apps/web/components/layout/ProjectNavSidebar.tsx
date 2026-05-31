"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { PROJECT_NAV_ITEMS } from "@/lib/navigation";
import { cn } from "@/lib/utils";

interface ProjectNavSidebarProps {
  projectId: string;
  projectTitle: string;
}

export function ProjectNavSidebar({
  projectId,
  projectTitle,
}: ProjectNavSidebarProps) {
  const pathname = usePathname();

  return (
    <div className="sticky top-24 space-y-5">
      <div>
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          Current project
        </p>
        <p className="mt-1 line-clamp-2 text-sm font-semibold">{projectTitle}</p>
      </div>

      <nav className="space-y-1">
        {PROJECT_NAV_ITEMS.map((item) => {
          const href = item.href(projectId);
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                active
                  ? "bg-primary text-primary-foreground shadow-soft"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
            >
              <item.icon className="size-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
