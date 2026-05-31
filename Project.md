You are a senior full-stack architect and production engineer helping build Projiverse Project Mentor AI.

Product:
Projiverse is an academic project platform for college students. Students upload project source code as ZIP files or GitHub URLs. The system analyzes the codebase and generates a complete beginner-friendly explanation of the project.

Goal:
Build a production-ready Project Intelligence Engine that helps students understand any uploaded project from basics to industry-level architecture.

Core user problem:
Students often download or build projects but do not understand:
- What the project does
- How the project is structured
- How frontend, backend, database, and AI modules interact
- What each important file does
- How to explain the project in viva
- What basics they should learn first
- How the project can be improved to industry level

Main feature:
When a student uploads code, the system should:
1. Accept ZIP upload or GitHub repository URL.
2. Safely extract and scan the code.
3. Detect tech stack.
4. Analyze folder structure.
5. Detect frontend, backend, database, API, authentication, AI/ML, deployment files.
6. Generate project overview.
7. Generate basics section.
8. Generate architecture explanation.
9. Generate project structure explanation.
10. Generate module-wise explanation.
11. Generate frontend/backend/database/AI interaction explanation.
12. Generate Mermaid diagrams.
13. Generate glossary with highlighted technical words.
14. Generate learning resources for each term.
15. Store all generated output in database.
16. Allow students to ask questions about the uploaded code later.
17. Use RAG with embeddings/vector search for code Q&A.
18. Add optional voice explanation later using ElevenLabs.
19. Build a clean, modern, professional UI using React/Next.js, Tailwind CSS, and shadcn/ui.

Important:
This is not an MVP. Build it with production-quality architecture, clear separation of concerns, validation, error handling, background processing, status tracking, retry logic, logs, DB schema, clean UI, and extensible service design.

Target users:
College students, beginners, final-year students, mini/medium/major project learners.

Tone of generated explanations:
Simple, clear, mentor-like, student-friendly.
Every explanation should support:
- Beginner level
- Viva level
- Industry level

Do not create generic code. Create maintainable, production-ready code.
Use strong typing, reusable components, clean APIs, meaningful database tables, and scalable service boundaries.

Use the following production-ready stack:

Frontend:
- Next.js with App Router
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- lucide-react icons
- Mermaid.js for diagrams
- React Markdown for explanation rendering
- TanStack Query for API data fetching
- Zustand or React Context for light UI state
- Clean responsive UI for desktop and mobile

Backend:
- Python FastAPI
- Pydantic models
- SQLAlchemy ORM
- Alembic migrations
- PostgreSQL database
- Redis for job queue/status caching if needed
- Celery or RQ workers for background code analysis
- OpenRouter API for LLM calls
- Optional pgvector or Qdrant for vector search
- Object storage abstraction for uploaded ZIPs and generated audio later

Security:
- File upload validation
- Max file size limit
- ZIP slip protection
- Ignore dangerous folders and files
- Secret scanning basics
- Never execute uploaded code
- Only statically analyze files
- Rate limiting hooks
- Structured logging
- Error handling

Project architecture:
- Frontend app separated from backend API
- Backend should have routes, services, repositories, workers, models, schemas, and utilities
- AI prompt templates should be stored separately
- Generated explanations should be persisted in DB
- Long-running tasks should not block API requests