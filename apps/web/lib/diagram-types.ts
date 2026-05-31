import type { DiagramItem } from "@/types/project";

export interface DiagramTypeTab {
  type: string;
  label: string;
  description: string;
}

export const DIAGRAM_TYPE_TABS: DiagramTypeTab[] = [
  {
    type: "architecture",
    label: "Architecture",
    description: "How the main parts of your project connect.",
  },
  {
    type: "sequence",
    label: "Sequence Flow",
    description: "Step-by-step order of actions between components.",
  },
  {
    type: "module",
    label: "Module Interaction",
    description: "How folders and modules depend on each other.",
  },
  {
    type: "database",
    label: "Database",
    description: "Tables, models, and how data is stored.",
  },
  {
    type: "api_flow",
    label: "API Flow",
    description: "How requests travel through your API.",
  },
];

export function groupDiagramsByType(
  diagrams: DiagramItem[],
): Map<string, DiagramItem> {
  const map = new Map<string, DiagramItem>();
  for (const diagram of diagrams) {
    if (!map.has(diagram.diagramType)) {
      map.set(diagram.diagramType, diagram);
    }
  }
  return map;
}

export function getDefaultDiagramTab(
  diagrams: DiagramItem[],
): string {
  const byType = groupDiagramsByType(diagrams);
  for (const tab of DIAGRAM_TYPE_TABS) {
    if (byType.has(tab.type)) return tab.type;
  }
  return DIAGRAM_TYPE_TABS[0].type;
}

export function slugifyDiagramFilename(title: string): string {
  return title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 48);
}
