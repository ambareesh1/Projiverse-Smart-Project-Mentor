import type { GlossaryTerm } from "@/types/project";
import { cn } from "@/lib/utils";

interface GlossaryHighlighterProps {
  text: string;
  terms: GlossaryTerm[];
  className?: string;
}

export function GlossaryHighlighter({
  text,
  terms,
  className,
}: GlossaryHighlighterProps) {
  const paragraphs = text.split(/\n{2,}/).filter(Boolean);

  if (terms.length === 0) {
    return (
      <div className={cn("mentor-prose", className)}>
        {paragraphs.map((paragraph, index) => (
          <p key={index}>{paragraph}</p>
        ))}
      </div>
    );
  }

  const sortedTerms = [...terms].sort((a, b) => b.term.length - a.term.length);

  function highlightParagraph(paragraph: string) {
    let highlighted = paragraph;
    for (const term of sortedTerms) {
      const regex = new RegExp(`\\b(${escapeRegex(term.term)})\\b`, "gi");
      highlighted = highlighted.replace(regex, `<<TERM:${term.id}:$1>>`);
    }
    const segments = highlighted.split(/(<<TERM:[^:]+:[^>]+>>)/g);
    return segments.map((segment, index) => {
      const match = segment.match(/^<<TERM:([^:]+):(.+)>>$/);
      if (!match) return <span key={index}>{segment}</span>;

      const termId = match[1];
      const label = match[2];
      const term = terms.find((item) => item.id === termId);

      return (
        <mark
          key={index}
          className="rounded-md bg-highlight/25 px-1.5 py-0.5 font-medium text-highlight-foreground"
          title={term?.simpleMeaning}
        >
          {label}
        </mark>
      );
    });
  }

  return (
    <div className={cn("mentor-prose", className)}>
      {paragraphs.map((paragraph, index) => (
        <p key={index}>{highlightParagraph(paragraph)}</p>
      ))}
    </div>
  );
}

function escapeRegex(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
