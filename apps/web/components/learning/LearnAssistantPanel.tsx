"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ChevronDown, MessageCircleQuestion, Send } from "lucide-react";

import { GlossaryPanel } from "@/components/learning/GlossaryPanel";
import { RelatedResources } from "@/components/learning/RelatedResources";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { SECTION_SUGGESTED_QUESTIONS } from "@/lib/learn-sections";
import { cn } from "@/lib/utils";
import type { GlossaryTerm } from "@/types/project";

interface LearnAssistantPanelProps {
  projectId: string;
  sectionId: string;
  sectionLabel: string;
  sectionTerms: GlossaryTerm[];
  allTerms: GlossaryTerm[];
  className?: string;
  collapsible?: boolean;
}

export function LearnAssistantPanel({
  projectId,
  sectionId,
  sectionLabel,
  sectionTerms,
  allTerms,
  className,
  collapsible = false,
}: LearnAssistantPanelProps) {
  const router = useRouter();
  const [quickQuestion, setQuickQuestion] = useState("");
  const [expanded, setExpanded] = useState(false);

  const suggested =
    SECTION_SUGGESTED_QUESTIONS[sectionId] ?? [
      `Explain ${sectionLabel.toLowerCase()} in simple words.`,
      "What should I focus on for viva?",
    ];

  const resources = sectionTerms
    .filter((term) => term.resourceUrl)
    .slice(0, 4)
    .map((term) => ({
      title: `Learn: ${term.term}`,
      url: term.resourceUrl!,
      type: "Reference",
    }));

  function handleQuickAsk(event: React.FormEvent) {
    event.preventDefault();
    const q = quickQuestion.trim();
    if (!q) return;
    const params = new URLSearchParams({ q });
    router.push(`/projects/${projectId}/ask?${params.toString()}`);
  }

  const panelBody = (
    <div className="space-y-4">
      <GlossaryPanel
        terms={sectionTerms.length > 0 ? sectionTerms : allTerms.slice(0, 8)}
        title={sectionTerms.length > 0 ? "Terms in this section" : "Key terms"}
        compact
      />

      {resources.length > 0 ? <RelatedResources resources={resources} /> : null}

      <Card className="border-primary/10 shadow-card">
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Suggested questions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {suggested.map((question) => (
            <Button
              key={question}
              asChild
              variant="outline"
              className="h-auto w-full justify-start whitespace-normal py-2.5 text-left text-xs"
            >
              <Link
                href={`/projects/${projectId}/ask?q=${encodeURIComponent(question)}`}
              >
                {question}
              </Link>
            </Button>
          ))}
        </CardContent>
      </Card>

      <Card className="border-highlight/30 bg-highlight/5 shadow-card">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <MessageCircleQuestion className="size-4" />
            Ask about this section
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleQuickAsk} className="flex gap-2">
            <Input
              value={quickQuestion}
              onChange={(event) => setQuickQuestion(event.target.value)}
              placeholder={`Ask about ${sectionLabel.toLowerCase()}…`}
              className="text-sm"
            />
            <Button type="submit" size="icon" aria-label="Ask">
              <Send className="size-4" />
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );

  if (collapsible) {
    return (
      <Card className={cn("border-primary/10 shadow-card", className)}>
        <button
          type="button"
          className="flex w-full items-center justify-between p-4 text-left"
          onClick={() => setExpanded((value) => !value)}
        >
          <span className="font-semibold">Study assistant</span>
          <ChevronDown
            className={cn("size-4 transition-transform", expanded && "rotate-180")}
          />
        </button>
        {expanded ? <div className="border-t px-4 pb-4 pt-2">{panelBody}</div> : null}
      </Card>
    );
  }

  return (
    <aside className={cn("xl:sticky xl:top-24 xl:self-start", className)}>
      <div className="glass-panel space-y-4 p-4">{panelBody}</div>
    </aside>
  );
}
