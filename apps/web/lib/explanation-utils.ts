import type { GlossaryTerm } from "@/types/project";

export function extractFileReferences(
  contentJson?: Record<string, unknown>,
): string[] {
  if (!contentJson) return [];

  const refs = contentJson.file_references;
  if (Array.isArray(refs)) {
    return refs.map(String).filter(Boolean);
  }

  const files = contentJson.files;
  if (Array.isArray(files)) {
    return files.map(String).filter(Boolean);
  }

  return [];
}

export function extractHighlights(contentJson?: Record<string, unknown>): string[] {
  if (!contentJson) return [];
  const highlights = contentJson.highlights;
  if (!Array.isArray(highlights)) return [];
  return highlights.map(String).filter(Boolean);
}

export function matchTermsInText(text: string, terms: GlossaryTerm[]): GlossaryTerm[] {
  if (!text.trim() || terms.length === 0) return [];

  const lowerText = text.toLowerCase();
  const matched: GlossaryTerm[] = [];

  for (const term of terms) {
    const pattern = new RegExp(
      `\\b${term.term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`,
      "i",
    );
    if (pattern.test(lowerText)) {
      matched.push(term);
    }
  }

  return matched.slice(0, 12);
}

export function matchTermsForSection(
  sectionText: string,
  sectionType: string,
  terms: GlossaryTerm[],
): GlossaryTerm[] {
  const inText = matchTermsInText(sectionText, terms);
  const inSection = terms.filter((term) =>
    term.usedWhere?.toLowerCase().includes(sectionType.replace("_", " ")),
  );

  const seen = new Set<string>();
  const combined = [...inText, ...inSection].filter((term) => {
    if (seen.has(term.id)) return false;
    seen.add(term.id);
    return true;
  });

  return combined.slice(0, 12);
}
