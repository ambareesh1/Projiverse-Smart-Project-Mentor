/**
 * Mock API E2E expectations for the learn flow.
 *
 *   npm run test:e2e-mock
 *
 * See docs/e2e-test-plan.md
 */

import { describe, expect, it } from "vitest";

const EXPECTED_LEARN_SECTIONS = [
  "overview",
  "basics",
  "architecture",
  "structure",
  "frontend",
  "backend",
  "database",
  "viva",
];

const MOCK_EXPLANATIONS_RESPONSE = {
  success: true,
  data: {
    items: EXPECTED_LEARN_SECTIONS.map((section_type, index) => ({
      id: `00000000-0000-4000-8000-${String(index).padStart(12, "0")}`,
      section_type,
      title: section_type.replace("_", " "),
      simple_explanation: `Explanation for ${section_type}.`,
    })),
    pagination: { page: 1, page_size: 50, total: 8, total_pages: 1 },
  },
};

const MOCK_ASK_RESPONSE = {
  success: true,
  data: {
    answer:
      "The React frontend uses fetch() in App.tsx to call GET /api/v1/items on the FastAPI backend.",
    simple_summary: "Frontend fetch → backend REST API.",
    related_files: [
      { path: "frontend/src/App.tsx", role: "frontend" },
      { path: "backend/app/routes/items.py", role: "backend" },
    ],
    related_terms: ["fetch", "REST API"],
    suggested_followup_questions: ["What JSON does the API return?"],
    answer_level: "beginner",
  },
};

describe("E2E mock — learn flow expectations", () => {
  it("includes all required learn sections", () => {
    const types = MOCK_EXPLANATIONS_RESPONSE.data.items.map((row) => row.section_type);
    for (const section of EXPECTED_LEARN_SECTIONS) {
      expect(types).toContain(section);
    }
  });

  it("ask response references frontend and backend", () => {
    const answer = MOCK_ASK_RESPONSE.data.answer.toLowerCase();
    expect(answer).toMatch(/frontend/);
    expect(answer).toMatch(/backend|api|fetch/);
    expect(MOCK_ASK_RESPONSE.data.related_files.length).toBeGreaterThanOrEqual(1);
  });

  it("viva section is present for oral exam prep", () => {
    expect(EXPECTED_LEARN_SECTIONS).toContain("viva");
  });
});
