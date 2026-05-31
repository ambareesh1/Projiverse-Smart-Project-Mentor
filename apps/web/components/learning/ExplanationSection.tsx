import type { AnswerLevel, DiagramItem, ExplanationSection, GlossaryTerm } from "@/types/project";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Callout } from "@/components/ui/callout";
import { CodeFileList } from "@/components/learning/CodeFileBlock";
import { GlossaryHighlighter } from "@/components/learning/GlossaryHighlighter";
import { DiagramViewer } from "@/components/learning/DiagramViewer";
import { VoiceExplanationPlayer } from "@/components/learning/VoiceExplanationPlayer";
import {
  extractFileReferences,
  extractHighlights,
} from "@/lib/explanation-utils";
import { GraduationCap } from "lucide-react";

interface ExplanationSectionProps {
  projectId: string;
  section: ExplanationSection;
  level: AnswerLevel;
  glossaryTerms: GlossaryTerm[];
  diagrams?: DiagramItem[];
  onLevelChange?: (level: AnswerLevel) => void;
}

function pickExplanation(section: ExplanationSection, level: AnswerLevel): string {
  if (level === "viva" && section.vivaExplanation) return section.vivaExplanation;
  if (level === "industry" && section.industryExplanation) {
    return section.industryExplanation;
  }
  return section.simpleExplanation;
}

const LEVEL_LABEL: Record<AnswerLevel, string> = {
  beginner: "Beginner",
  viva: "Viva",
  industry: "Industry",
};

export function ExplanationSection({
  projectId,
  section,
  level,
  glossaryTerms,
  diagrams = [],
  onLevelChange,
}: ExplanationSectionProps) {
  const body = pickExplanation(section, level);
  const fileRefs = extractFileReferences(section.contentJson);
  const highlights = extractHighlights(section.contentJson);
  const usedWhere = section.contentJson?.used_where as string | undefined;

  return (
    <Card id={`section-${section.sectionType}`} className="scroll-mt-28 overflow-hidden border-primary/10 shadow-card">
      <CardHeader className="space-y-4 border-b border-border/50 bg-gradient-to-r from-white via-white to-primary/[0.03] pb-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle className="text-xl sm:text-2xl">{section.title}</CardTitle>
            <p className="mt-1.5 text-sm text-muted-foreground">
              Your mentor explains this part clearly — take it one step at a time.
            </p>
          </div>
          <Badge variant="outline" className="rounded-full px-3">
            {LEVEL_LABEL[level]} view
          </Badge>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            size="sm"
            variant={level === "beginner" ? "default" : "outline"}
            className="rounded-full"
            onClick={() => onLevelChange?.("beginner")}
          >
            Simpler
          </Button>
          <Button
            type="button"
            size="sm"
            variant={level === "viva" ? "default" : "outline"}
            className="rounded-full"
            onClick={() => onLevelChange?.("viva")}
          >
            Viva angle
          </Button>
          <Button
            type="button"
            size="sm"
            variant={level === "industry" ? "default" : "outline"}
            className="rounded-full"
            onClick={() => onLevelChange?.("industry")}
          >
            Industry view
          </Button>
        </div>
      </CardHeader>

      <CardContent className="mx-auto max-w-3xl space-y-6 py-6 sm:py-8">
        <Callout variant={level === "industry" ? "industry" : level === "viva" ? "viva" : "simple"}>
          <GlossaryHighlighter text={body} terms={glossaryTerms} className="mentor-prose" />
        </Callout>

        {usedWhere ? (
          <Callout variant="usage" title="Where this is used in your project">
            {usedWhere}
          </Callout>
        ) : null}

        <VoiceExplanationPlayer
          projectId={projectId}
          explanationId={section.id}
          sectionTitle={section.title}
        />

        {highlights.length > 0 ? (
          <Callout variant="tip" title="Remember these points">
            <ul>
              {highlights.map((point) => (
                <li key={point}>{point}</li>
              ))}
            </ul>
          </Callout>
        ) : null}

        {section.vivaExplanation && level !== "viva" ? (
          <Callout variant="viva" icon={GraduationCap}>
            {section.vivaExplanation}
          </Callout>
        ) : null}

        {section.industryExplanation && level !== "industry" ? (
          <Callout variant="industry">{section.industryExplanation}</Callout>
        ) : null}

        {fileRefs.length > 0 ? <CodeFileList paths={fileRefs} /> : null}

        {diagrams.length > 0 ? (
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-foreground">Visual guide</h3>
            <DiagramViewer diagrams={diagrams} compact />
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}

/** @deprecated Use ExplanationSection */
export const ExplanationSectionCard = ExplanationSection;
