import { ExternalLink } from "lucide-react";

import type { GlossaryTerm } from "@/types/project";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface GlossaryPanelProps {
  terms: GlossaryTerm[];
  title?: string;
  compact?: boolean;
  className?: string;
}

export function GlossaryPanel({
  terms,
  title = "Glossary assistant",
  compact = false,
  className,
}: GlossaryPanelProps) {
  return (
    <Card className={cn("border-primary/10 bg-white/90 shadow-card", className)}>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">{title}</CardTitle>
        {!compact ? (
          <p className="text-xs text-muted-foreground">
            Tap a term to learn what it means in your project.
          </p>
        ) : null}
      </CardHeader>
      <CardContent className={compact ? "p-0 px-4 pb-4" : "p-0 pb-4"}>
        <ScrollArea className={compact ? "max-h-64" : "h-[calc(100vh-12rem)] px-6"}>
          <div className="space-y-3 pr-3">
            {terms.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                No glossary terms for this section yet.
              </p>
            ) : (
              terms.map((term) => (
                <div
                  key={term.id}
                  className="rounded-xl border border-border/70 bg-white p-3 shadow-sm"
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-semibold text-primary">{term.term}</p>
                    {term.resourceUrl ? (
                      <a
                        href={term.resourceUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="text-muted-foreground hover:text-primary"
                        aria-label={`Learn more about ${term.term}`}
                      >
                        <ExternalLink className="size-3.5" />
                      </a>
                    ) : null}
                  </div>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">
                    {term.simpleMeaning}
                  </p>
                </div>
              ))
            )}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
