"use client";

import { Menu, X } from "lucide-react";
import { useEffect, useState } from "react";

import { LEARN_SECTION_CATALOG } from "@/lib/learn-sections";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export interface ProjectLearningSidebarProps {
  activeSectionId: string;
  onSectionChange: (sectionId: string) => void;
  availableSectionTypes: Set<string>;
  hasDiagrams: boolean;
  hasGlossary: boolean;
  className?: string;
}

function SectionNav({
  activeSectionId,
  onSectionChange,
  availableSectionTypes,
  hasDiagrams,
  hasGlossary,
  onNavigate,
}: ProjectLearningSidebarProps & { onNavigate?: () => void }) {
  return (
    <nav className="space-y-1" aria-label="Learning sections">
      {LEARN_SECTION_CATALOG.map((section) => {
        const isAvailable =
          section.kind === "diagrams"
            ? hasDiagrams
            : section.kind === "glossary"
              ? hasGlossary
              : section.sectionType
                ? availableSectionTypes.has(section.sectionType)
                : false;

        const isActive = activeSectionId === section.id;
        const Icon = section.icon;

        return (
          <button
            key={section.id}
            type="button"
            disabled={!isAvailable}
            onClick={() => {
              onSectionChange(section.id);
              onNavigate?.();
            }}
            className={cn(
              "flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition-colors",
              isActive && "bg-primary text-primary-foreground shadow-soft",
              !isActive && isAvailable && "text-foreground hover:bg-muted",
              !isAvailable && "cursor-not-allowed text-muted-foreground/50",
            )}
          >
            <Icon className="size-4 shrink-0" />
            <span className="truncate">{section.label}</span>
          </button>
        );
      })}
    </nav>
  );
}

export function ProjectLearningSidebar(props: ProjectLearningSidebarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    document.body.style.overflow = mobileOpen ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [mobileOpen]);

  return (
    <>
      <div className="mb-4 lg:hidden">
        <Button
          variant="outline"
          className="w-full justify-start gap-2"
          onClick={() => setMobileOpen(true)}
        >
          <Menu className="size-4" />
          Browse learning sections
        </Button>
      </div>

      <aside
        className={cn(
          "hidden lg:block lg:sticky lg:top-24 lg:self-start",
          props.className,
        )}
      >
        <div className="glass-panel rounded-2xl p-4">
          <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            Course sections
          </p>
          <SectionNav {...props} />
        </div>
      </aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-black/40"
            aria-label="Close section menu"
            onClick={() => setMobileOpen(false)}
          />
          <div className="absolute inset-y-0 left-0 w-[min(100%,20rem)] bg-white p-4 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <p className="font-semibold">Learning sections</p>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setMobileOpen(false)}
              >
                <X className="size-4" />
              </Button>
            </div>
            <SectionNav
              {...props}
              onNavigate={() => setMobileOpen(false)}
            />
          </div>
        </div>
      ) : null}
    </>
  );
}
