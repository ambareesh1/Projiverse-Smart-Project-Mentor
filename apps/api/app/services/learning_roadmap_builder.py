"""Build ordered learning roadmap steps from project analysis context."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.explanation_context import ExplanationContext


@dataclass(frozen=True)
class RoadmapStepDraft:
    step_key: str
    order: int
    concept_title: str
    simple_explanation: str
    why_it_matters: str
    project_usage: str
    difficulty: str
    resource_url: str
    resource_label: str


def build_learning_roadmap_steps(context: ExplanationContext) -> list[RoadmapStepDraft]:
    """Return a guided zero-to-project learning path tailored to detected stack."""
    steps: list[RoadmapStepDraft] = []
    order = 1

    def add(**kwargs: object) -> None:
        nonlocal order
        steps.append(
            RoadmapStepDraft(
                order=order,
                **kwargs,  # type: ignore[arg-type]
            ),
        )
        order += 1

    project_name = context.project_title
    file_hint = _first_file_hint(context)

    add(
        step_key="project-overview",
        concept_title="Understand what this project does",
        simple_explanation=(
            f"Start by reading the big picture of '{project_name}'. "
            "Know the problem it solves, who uses it, and the main features."
        ),
        why_it_matters=(
            "Examiners and interviewers always ask 'What does your project do?' first. "
            "A clear answer builds confidence for every deeper question."
        ),
        project_usage=(
            f"Read the generated Overview section and scan {file_hint or 'the README or main entry file'}."
        ),
        difficulty="beginner",
        resource_url="https://developer.mozilla.org/en-US/docs/Learn/Common_questions/What_is_a_web_application",
        resource_label="What is a web application?",
    )

    add(
        step_key="project-structure",
        concept_title="Learn how the project is organized",
        simple_explanation=(
            "Projects split code into folders like frontend, backend, models, and config. "
            "Learn which folder holds UI, API, and database code."
        ),
        why_it_matters=(
            "You cannot explain or debug a project if you get lost in folders. "
            "Structure knowledge helps you navigate quickly during viva demos."
        ),
        project_usage=_truncate(context.structure_text or context.file_summary_text, 280),
        difficulty="beginner",
        resource_url="https://developer.mozilla.org/en-US/docs/Learn/Getting_started_with_the_web/Dealing_with_files",
        resource_label="Project folders basics",
    )

    frontend_fw = _normalize(context.tech_stack_summary.frontend.framework)
    frontend_lang = _normalize(context.tech_stack_summary.frontend.language)

    if context.has_frontend:
        if frontend_fw in {"react", "next.js", "nextjs"} or "javascript" in frontend_lang or "typescript" in frontend_lang:
            add(
                step_key="html-css-basics",
                concept_title="Learn HTML & CSS basics",
                simple_explanation=(
                    "HTML structures the page; CSS styles it. Even React apps render HTML elements under the hood."
                ),
                why_it_matters="Interviewers expect you to explain how UI is built from basic building blocks.",
                project_usage=_frontend_usage(context, "Look for `.tsx`, `.jsx`, or `.html` files that render UI."),
                difficulty="beginner",
                resource_url="https://developer.mozilla.org/en-US/docs/Learn/HTML",
                resource_label="MDN HTML guide",
            )
            add(
                step_key="frontend-components",
                concept_title=f"Learn {frontend_fw or 'frontend'} components",
                simple_explanation=(
                    "Components are reusable UI pieces. Props pass data in; state holds data that changes."
                ),
                why_it_matters=(
                    f"This project uses {frontend_fw or 'a frontend framework'}. "
                    "Most of your demo will walk through components and pages."
                ),
                project_usage=_frontend_usage(context, "Open the main App/page component and trace child components."),
                difficulty="intermediate",
                resource_url=_frontend_resource_url(frontend_fw),
                resource_label=f"{frontend_fw or 'Frontend'} docs",
            )
        else:
            add(
                step_key="frontend-basics",
                concept_title="Learn frontend basics",
                simple_explanation=(
                    "The frontend is what users see and click. Learn pages, forms, and how data is displayed."
                ),
                why_it_matters="You need to explain the user journey during project demonstration.",
                project_usage=_frontend_usage(context, "Find UI templates or views in the frontend folder."),
                difficulty="beginner",
                resource_url="https://developer.mozilla.org/en-US/docs/Learn/Front-end_web_developer",
                resource_label="Frontend learning path",
            )

    if context.has_frontend and context.has_backend:
        add(
            step_key="api-calls",
            concept_title="Learn API calls (fetch / axios)",
            simple_explanation=(
                "The frontend requests data from the backend using HTTP. "
                "Common tools are fetch() or axios.get/post."
            ),
            why_it_matters=(
                "Most full-stack projects connect UI to server through APIs. "
                "You must explain one real request flow end to end."
            ),
            project_usage=_api_usage(context),
            difficulty="intermediate",
            resource_url="https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch",
            resource_label="Using fetch",
        )

    if context.has_backend:
        backend_fw = _normalize(context.tech_stack_summary.backend.framework)
        add(
            step_key="backend-routes",
            concept_title="Learn backend routes & handlers",
            simple_explanation=(
                "Routes map URLs to functions. When the frontend calls /api/items, "
                "a handler function runs on the server."
            ),
            why_it_matters="Viva panels often ask you to explain one API endpoint and its code path.",
            project_usage=_truncate(context.api_endpoints_text, 280) or "Find route/controller files in the backend.",
            difficulty="intermediate",
            resource_url=_backend_resource_url(backend_fw),
            resource_label=f"{backend_fw or 'Backend'} routing guide",
        )

    if context.has_database:
        db_type = context.tech_stack_summary.database.type or "database"
        add(
            step_key="database-crud",
            concept_title="Learn database CRUD operations",
            simple_explanation=(
                "CRUD means Create, Read, Update, Delete. Models or schemas define tables; "
                "queries read and write rows."
            ),
            why_it_matters="You should explain how data is stored and retrieved in your project.",
            project_usage=_truncate(context.db_entities_text, 280) or "Locate model/entity files and migrations.",
            difficulty="intermediate",
            resource_url=_database_resource_url(db_type),
            resource_label=f"{db_type} basics",
        )

    if context.has_auth or context.tech_stack_summary.auth.detected:
        auth_type = context.tech_stack_summary.auth.type or "authentication"
        add(
            step_key="authentication",
            concept_title="Learn authentication basics",
            simple_explanation=(
                "Authentication verifies who the user is (login). Authorization decides what they can access."
            ),
            why_it_matters="Security questions are common in viva — know how login works in your app.",
            project_usage="Search for login, JWT, session, or auth middleware files in this project.",
            difficulty="advanced",
            resource_url="https://developer.mozilla.org/en-US/docs/Web/Security/Authentication",
            resource_label="Web authentication overview",
        )

    if context.has_ai:
        add(
            step_key="ai-ml-concepts",
            concept_title="Learn AI/ML concepts used here",
            simple_explanation=(
                "Understand which library is used (e.g. scikit-learn, TensorFlow) and what the model predicts or generates."
            ),
            why_it_matters="You must explain training data, model input/output, and where inference runs.",
            project_usage="Find model training, inference, or prompt files referenced in the AI section.",
            difficulty="advanced",
            resource_url="https://developers.google.com/machine-learning/crash-course",
            resource_label="ML crash course",
        )

    add(
        step_key="debugging-testing",
        concept_title="Learn debugging & testing your project",
        simple_explanation=(
            "Run the project locally, reproduce one user flow, and use logs or breakpoints when something breaks."
        ),
        why_it_matters="Demonstrating that you tested the project shows it is your own work.",
        project_usage="Run the app locally and trace one feature from UI click to database save.",
        difficulty="intermediate",
        resource_url="https://developer.mozilla.org/en-US/docs/Learn/Common_questions/Tools_and_setup/What_are_browser_developer_tools",
        resource_label="Browser dev tools",
    )

    add(
        step_key="deployment",
        concept_title="Learn deployment basics",
        simple_explanation=(
            "Deployment puts your project on a server so others can use it. "
            "Common steps: build, configure env vars, run migrations, start the server."
        ),
        why_it_matters="Industry interviewers ask how you would ship and maintain the project.",
        project_usage=_deployment_usage(context),
        difficulty="advanced",
        resource_url="https://developer.mozilla.org/en-US/docs/Learn/Server-side/Express_Nodejs/deployment",
        resource_label="Deployment introduction",
    )

    return steps


def _normalize(value: str | None) -> str:
    return (value or "").strip().lower()


def _truncate(text: str, limit: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."


def _first_file_hint(context: ExplanationContext) -> str | None:
    for line in context.file_summary_text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            path = line[2:].split(" (role:", 1)[0].strip()
            if path:
                return path
    return None


def _frontend_usage(context: ExplanationContext, fallback: str) -> str:
    for line in context.file_summary_text.splitlines():
        lower = line.lower()
        if "frontend" in lower or ".tsx" in lower or ".jsx" in lower:
            return _truncate(line.strip().lstrip("- "), 280)
    return fallback


def _api_usage(context: ExplanationContext) -> str:
    if context.api_endpoints_text.strip():
        first = context.api_endpoints_text.strip().splitlines()[0].lstrip("- ")
        return f"Trace this endpoint in the codebase: {_truncate(first, 200)}"
    return "Find where the frontend calls the backend API and follow the response handling."


def _frontend_resource_url(framework: str) -> str:
    if "react" in framework or "next" in framework:
        return "https://react.dev/learn"
    if "vue" in framework:
        return "https://vuejs.org/guide/introduction.html"
    if "angular" in framework:
        return "https://angular.dev/tutorials/learn-angular"
    return "https://developer.mozilla.org/en-US/docs/Learn/Front-end_web_developer"


def _backend_resource_url(framework: str) -> str:
    if "fastapi" in framework:
        return "https://fastapi.tiangolo.com/tutorial/first-steps/"
    if "django" in framework:
        return "https://docs.djangoproject.com/en/stable/intro/tutorial01/"
    if "flask" in framework:
        return "https://flask.palletsprojects.com/en/latest/quickstart/"
    if "express" in framework or "node" in framework:
        return "https://expressjs.com/en/starter/routing.html"
    if "spring" in framework:
        return "https://spring.io/guides/gs/rest-service/"
    return "https://developer.mozilla.org/en-US/docs/Learn/Server-side/First_steps"


def _database_resource_url(db_type: str) -> str:
    lower = db_type.lower()
    if "postgres" in lower:
        return "https://www.postgresql.org/docs/current/tutorial.html"
    if "mysql" in lower:
        return "https://dev.mysql.com/doc/refman/en/database-use.html"
    if "mongo" in lower:
        return "https://www.mongodb.com/docs/manual/tutorial/getting-started/"
    if "sqlite" in lower:
        return "https://www.sqlite.org/quickstart.html"
    return "https://www.w3schools.com/sql/sql_intro.asp"


def _deployment_usage(context: ExplanationContext) -> str:
    if context.has_devops or context.tech_stack_summary.devops.docker:
        return "Check Dockerfile, docker-compose, or CI config in this repository."
    return "Review README deployment notes or environment configuration files."
