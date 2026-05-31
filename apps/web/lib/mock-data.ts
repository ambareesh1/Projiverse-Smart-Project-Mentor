import type {
  DiagramItem,
  ExplanationSection,
  GlossaryTerm,
  ProcessingStep,
  ProjectDetail,
  ProjectListItem,
} from "@/types/project";

export const PIPELINE_STEPS: ProcessingStep[] = [
  { key: "upload_validated", label: "Upload validated", progress: 5 },
  { key: "files_inventoried", label: "Files inventoried", progress: 15 },
  { key: "tech_stack_detected", label: "Tech stack detected", progress: 25 },
  { key: "structure_analyzed", label: "Structure analyzed", progress: 40 },
  { key: "code_intelligence_completed", label: "Code intelligence", progress: 55 },
  { key: "chunks_created", label: "Code chunks created", progress: 65 },
  { key: "explanations_generated", label: "Explanations generated", progress: 80 },
  { key: "diagrams_generated", label: "Diagrams generated", progress: 90 },
  { key: "glossary_generated", label: "Glossary generated", progress: 95 },
  { key: "completed", label: "Completed", progress: 100 },
];

export const DEMO_PROJECTS: ProjectListItem[] = [
  {
    id: "22222222-2222-4222-8222-222222222222",
    title: "Campus Shop App",
    description: "E-commerce demo with React frontend and FastAPI backend.",
    status: "completed",
    sourceType: "zip",
    techStack: {
      frontend: ["React", "TypeScript"],
      backend: ["FastAPI", "Python"],
      database: ["PostgreSQL"],
    },
    updatedAt: "2026-05-28T10:00:00Z",
  },
  {
    id: "33333333-3333-4333-8333-333333333333",
    title: "Attendance Tracker",
    description: "Student attendance system imported from GitHub.",
    status: "processing",
    sourceType: "github",
    techStack: {
      frontend: ["Vue"],
      backend: ["Node.js"],
      database: ["MongoDB"],
    },
    updatedAt: "2026-05-29T14:30:00Z",
  },
  {
    id: "44444444-4444-4444-8444-444444444444",
    title: "Library Management",
    description: "Draft project — upload pending.",
    status: "draft",
    sourceType: "zip",
    updatedAt: "2026-05-27T09:15:00Z",
  },
];

export function getDemoProject(projectId: string): ProjectDetail | undefined {
  const base = DEMO_PROJECTS.find((p) => p.id === projectId);
  if (!base) return undefined;

  return {
    ...base,
    processingProgress: base.status === "processing" ? 40 : base.status === "completed" ? 100 : 0,
    currentStep: base.status === "processing" ? "structure_analyzed" : undefined,
  };
}

export const DEMO_EXPLANATIONS: ExplanationSection[] = [
  {
    id: "1",
    sectionType: "overview",
    title: "Project Overview",
    simpleExplanation:
      "Campus Shop App is a simple online store where students can browse items, add them to a cart, and place orders. The frontend shows the shop UI, and the backend handles products, users, and orders.",
    vivaExplanation:
      "Explain the three layers: UI, API, and database. Mention one complete user journey from browse to checkout.",
    industryExplanation:
      "In production you would add authentication, payment integration, inventory sync, and monitoring.",
  },
  {
    id: "2",
    sectionType: "architecture",
    title: "Architecture",
    simpleExplanation:
      "The app follows a classic client-server pattern. React talks to FastAPI over REST. PostgreSQL stores products and orders.",
    vivaExplanation:
      "Draw the flow: Browser → React → FastAPI → PostgreSQL.",
  },
  {
    id: "3",
    sectionType: "api_flow",
    title: "API Flow",
    simpleExplanation:
      "When you open the shop, the frontend calls GET /api/items to load products. Adding to cart may call POST /api/cart with the item id.",
  },
];

export const DEMO_GLOSSARY: GlossaryTerm[] = [
  {
    id: "g1",
    term: "REST API",
    simpleMeaning: "A way for the frontend to request data from the backend using HTTP methods like GET and POST.",
    resourceUrl: "https://developer.mozilla.org/en-US/docs/Glossary/REST",
  },
  {
    id: "g2",
    term: "React",
    simpleMeaning: "A JavaScript library for building interactive user interfaces with components.",
    resourceUrl: "https://react.dev/learn",
  },
  {
    id: "g3",
    term: "PostgreSQL",
    simpleMeaning: "A reliable database that stores your app's data in tables.",
    resourceUrl: "https://www.postgresql.org/docs/",
  },
];

export const DEMO_DIAGRAMS: DiagramItem[] = [
  {
    id: "d1",
    diagramType: "architecture",
    title: "High-Level Architecture",
    mermaidCode: `flowchart LR
    User(["Student"])
    Frontend["React Frontend"]
    Backend["FastAPI Backend"]
    DB[("PostgreSQL")]
    User --> Frontend
    Frontend --> Backend
    Backend --> DB`,
    explanation: "Shows how the user, frontend, backend, and database connect.",
  },
];

export const SUGGESTED_QUESTIONS = [
  "What is this project about?",
  "Explain the architecture.",
  "How does frontend call backend?",
  "Where is database used?",
  "Explain login flow.",
  "How do I explain this project in viva?",
  "How can I make this project industry-ready?",
];
