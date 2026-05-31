"use client";

import { useEffect, useMemo, useState } from "react";

import { MermaidDiagramPanel } from "@/components/learning/MermaidDiagramPanel";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  DIAGRAM_TYPE_TABS,
  getDefaultDiagramTab,
  groupDiagramsByType,
} from "@/lib/diagram-types";
import { cn } from "@/lib/utils";
import type { DiagramItem } from "@/types/project";

interface DiagramViewerProps {
  diagrams: DiagramItem[];
  compact?: boolean;
}

export function DiagramViewer({ diagrams, compact = false }: DiagramViewerProps) {
  const byType = useMemo(() => groupDiagramsByType(diagrams), [diagrams]);
  const [activeType, setActiveType] = useState(() => getDefaultDiagramTab(diagrams));

  useEffect(() => {
    setActiveType(getDefaultDiagramTab(diagrams));
  }, [diagrams]);

  if (diagrams.length === 0) {
    return (
      <Card>
        <CardContent className="py-10 text-center text-sm text-muted-foreground">
          Diagrams will appear here after project analysis.
        </CardContent>
      </Card>
    );
  }

  if (compact && diagrams.length === 1) {
    return (
      <MermaidDiagramPanel diagram={diagrams[0]} compact className="mt-2" />
    );
  }

  if (compact) {
    return (
      <div className="space-y-4">
        {diagrams.map((diagram) => (
          <MermaidDiagramPanel key={diagram.id} diagram={diagram} compact />
        ))}
      </div>
    );
  }

  return (
    <Card className="border-primary/10 shadow-card">
      <CardHeader className="pb-3">
        <CardTitle className="text-lg">Project diagrams</CardTitle>
        <p className="text-sm text-muted-foreground">
          Visual guides to help you understand structure, flow, and data — read the
          explanation under each diagram first.
        </p>
      </CardHeader>
      <CardContent>
        <Tabs value={activeType} onValueChange={setActiveType}>
          <TabsList className="mb-4 flex h-auto w-full flex-wrap justify-start gap-1 bg-muted/60 p-1">
            {DIAGRAM_TYPE_TABS.map((tab) => {
              const available = byType.has(tab.type);
              return (
                <TabsTrigger
                  key={tab.type}
                  value={tab.type}
                  disabled={!available}
                  className={cn(
                    "text-xs sm:text-sm",
                    !available && "opacity-40",
                  )}
                >
                  {tab.label}
                </TabsTrigger>
              );
            })}
          </TabsList>

          {DIAGRAM_TYPE_TABS.map((tab) => {
            const diagram = byType.get(tab.type);
            return (
              <TabsContent key={tab.type} value={tab.type} className="space-y-4">
                {diagram ? (
                  <MermaidDiagramPanel diagram={diagram} />
                ) : (
                  <div className="rounded-2xl border border-dashed bg-muted/20 px-4 py-10 text-center">
                    <p className="text-sm font-medium">{tab.label} not available yet</p>
                    <p className="mt-1 text-sm text-muted-foreground">
                      {tab.description}
                    </p>
                  </div>
                )}
              </TabsContent>
            );
          })}
        </Tabs>
      </CardContent>
    </Card>
  );
}
