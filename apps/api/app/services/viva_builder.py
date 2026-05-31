"""Build viva Q&A from project analysis context."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.explanation_context import ExplanationContext


@dataclass(frozen=True)
class VivaQuestionDraft:
    question_key: str
    category: str
    order: int
    question: str
    suggested_answer: str
    common_mistakes: str
    confidence_tip: str
    difficulty: str
    follow_up_questions: tuple[str, ...] = ()


def build_viva_questions(context: ExplanationContext) -> list[VivaQuestionDraft]:
    """Return categorized viva questions tailored to the detected project stack."""
    questions: list[VivaQuestionDraft] = []
    project = context.project_title
    desc = context.project_description or "a practical software solution"
    stack = context.tech_stack_text.strip() or "standard web technologies"
    frontend_fw = _normalize(context.tech_stack_summary.frontend.framework) or "frontend framework"
    backend_fw = _normalize(context.tech_stack_summary.backend.framework) or "backend framework"
    db_type = context.tech_stack_summary.database.type or "database"
    file_hint = _first_file_hint(context) or "the main entry file"
    api_hint = _first_api_hint(context)
    db_hint = _first_db_hint(context)

    def add(category: str, **kwargs: object) -> None:
        order = sum(1 for q in questions if q.category == category) + 1
        follow_ups = kwargs.pop("follow_up_questions", ())
        questions.append(
            VivaQuestionDraft(
                category=category,
                order=order,
                follow_up_questions=follow_ups if isinstance(follow_ups, tuple) else tuple(follow_ups),  # type: ignore[arg-type]
                **kwargs,  # type: ignore[arg-type]
            ),
        )

    # --- Basic ---
    add(
        "basic",
        question_key="project-purpose",
        question=f"What is '{project}' about?",
        suggested_answer=(
            f"'{project}' is {desc}. "
            f"It uses {stack} to solve a real user problem. "
            "I built it to demonstrate end-to-end software development."
        ),
        common_mistakes="Reading a long essay instead of a 30-second summary.",
        confidence_tip="Start with one sentence on purpose, then one on tech stack.",
        difficulty="beginner",
        follow_up_questions=("Who is the target user?", "What is the main feature you demo first?"),
    )
    add(
        "basic",
        question_key="problem-statement",
        question="What problem does your project solve?",
        suggested_answer=(
            "Users needed a simpler way to complete the core task this app handles. "
            f"My project automates or streamlines that workflow using {stack}."
        ),
        common_mistakes="Describing features without stating the actual pain point.",
        confidence_tip="Use the pattern: problem → your solution → benefit.",
        difficulty="beginner",
    )
    add(
        "basic",
        question_key="tech-choice",
        question="Why did you choose this technology stack?",
        suggested_answer=(
            f"I chose {stack} because it fits the project requirements and is widely used in industry. "
            "It lets me build quickly while keeping the code maintainable."
        ),
        common_mistakes="Saying 'because it is popular' without linking to project needs.",
        confidence_tip="Mention one requirement (speed, UI, data) and match it to one tool.",
        difficulty="beginner",
    )
    add(
        "basic",
        question_key="your-contribution",
        question="What parts of the project did you implement yourself?",
        suggested_answer=(
            f"I implemented the core flow from UI to data layer, including {file_hint}. "
            "I can walk through the code and explain each layer in this repository."
        ),
        common_mistakes="Claiming everything without being able to open the files.",
        confidence_tip="Name one file you can open live and explain line by line.",
        difficulty="intermediate",
    )

    # --- Architecture ---
    add(
        "architecture",
        question_key="overall-architecture",
        question="Explain the overall architecture of your project.",
        suggested_answer=_truncate(
            f"'{project}' follows a layered design. "
            f"{context.modules_text.splitlines()[0].lstrip('- ') if context.modules_text.strip() else 'Modules are separated by responsibility.'} "
            "Data flows from the user interface through business logic to storage.",
            320,
        ),
        common_mistakes="Drawing boxes you cannot map to actual folders in the repo.",
        confidence_tip="Point to two folders on screen while you explain request flow.",
        difficulty="intermediate",
    )
    if context.has_frontend and context.has_backend:
        add(
            "architecture",
            question_key="frontend-backend-split",
            question="How do the frontend and backend work together?",
            suggested_answer=(
                f"The {frontend_fw} frontend handles the UI. "
                f"The {backend_fw} backend exposes HTTP APIs. "
                "The frontend sends requests; the backend processes them and returns JSON or HTML."
            ),
            common_mistakes="Not explaining a single request from click to response.",
            confidence_tip="Pick one button click and trace it through both layers.",
            difficulty="intermediate",
            follow_up_questions=("What happens if the API returns an error?",),
        )
    add(
        "architecture",
        question_key="project-structure",
        question="How is the project folder structure organized?",
        suggested_answer=_truncate(
            context.structure_text or f"Code is grouped by role — see {file_hint} and related modules.",
            300,
        ),
        common_mistakes="Memorizing folder names without knowing what each folder contains.",
        confidence_tip="Open the root directory and explain three folders in plain language.",
        difficulty="beginner",
    )

    # --- Code ---
    add(
        "code",
        question_key="key-file",
        question=f"Explain an important file in '{project}'.",
        suggested_answer=(
            f"A key file is {file_hint}. "
            "It contains the logic that drives a main feature. "
            "I can show how inputs are handled and what output or side effects it produces."
        ),
        common_mistakes="Choosing a config file instead of feature code.",
        confidence_tip="Practice opening the file and explaining the first function out loud.",
        difficulty="intermediate",
    )
    add(
        "code",
        question_key="data-flow",
        question="How does data flow through your application?",
        suggested_answer=_truncate(
            context.code_intelligence_text
            or context.relationships_text
            or "User input enters the frontend, is sent to the backend, processed, and stored or returned.",
            300,
        ),
        common_mistakes="Skipping the database or API step in a full-stack app.",
        confidence_tip="Use the chain: input → handler → storage → response.",
        difficulty="intermediate",
    )
    if context.has_frontend:
        add(
            "code",
            question_key="frontend-components",
            question="How is the user interface built?",
            suggested_answer=(
                f"The UI uses {frontend_fw} components/pages. "
                "Each screen renders data and captures user actions like forms or buttons."
            ),
            common_mistakes="Not knowing which component renders the home page.",
            confidence_tip="Name the main page component and one child component.",
            difficulty="beginner",
        )

    # --- Database ---
    if context.has_database:
        add(
            "database",
            question_key="db-schema",
            question="Explain your database design.",
            suggested_answer=_truncate(
                f"The project uses {db_type}. "
                f"{db_hint or 'Tables/models represent the main entities.'} "
                "Relationships link records so queries can fetch related data.",
                300,
            ),
            common_mistakes="Listing table names without explaining what each stores.",
            confidence_tip="Draw one entity with two fields and one relationship on paper.",
            difficulty="intermediate",
        )
        add(
            "database",
            question_key="crud-operations",
            question="Where are CRUD operations implemented?",
            suggested_answer=(
                "Create, Read, Update, and Delete happen in the backend data layer — "
                f"typically in model/repository files near {db_hint or 'database models'}. "
                "API routes call these functions when the frontend requests changes."
            ),
            common_mistakes="Confusing CRUD with only SELECT queries.",
            confidence_tip="Give one example each for Create and Read from your project.",
            difficulty="intermediate",
        )
        add(
            "database",
            question_key="db-choice",
            question=f"Why did you use {db_type}?",
            suggested_answer=(
                f"{db_type} fits the data shape and query patterns of '{project}'. "
                "It integrates well with the backend ORM or driver used in this codebase."
            ),
            common_mistakes="Cannot compare with one alternative database.",
            confidence_tip="Mention one strength: relations, speed, or simplicity.",
            difficulty="beginner",
        )

    # --- API ---
    if context.has_backend or context.api_endpoints_text.strip():
        add(
            "api",
            question_key="sample-endpoint",
            question="Explain one API endpoint in your project.",
            suggested_answer=_truncate(
                api_hint
                or "Pick a GET or POST route, state its URL, what it accepts, and what it returns.",
                300,
            ),
            common_mistakes="Quoting the URL without explaining the handler logic.",
            confidence_tip="Use: method + path + input + output + one file name.",
            difficulty="intermediate",
        )
        add(
            "api",
            question_key="http-methods",
            question="Which HTTP methods does your API use and why?",
            suggested_answer=(
                "GET reads data, POST creates, PUT/PATCH updates, DELETE removes. "
                f"In '{project}', these map to REST-style routes in the {backend_fw} backend."
            ),
            common_mistakes="Using POST for everything without justification.",
            confidence_tip="Name one real GET and one POST route from your project.",
            difficulty="beginner",
        )
        add(
            "api",
            question_key="api-errors",
            question="How does your API handle errors?",
            suggested_answer=(
                "Invalid input or server failures return proper HTTP status codes and error messages. "
                "The frontend should show a friendly message instead of crashing."
            ),
            common_mistakes="Saying 'try-catch' without naming status codes like 400 or 500.",
            confidence_tip="Describe one validation error and one server error scenario.",
            difficulty="intermediate",
        )

    # --- AI/ML ---
    if context.has_ai:
        ai_libs = context.tech_stack_summary.ai_ml.libraries
        ai_lib = ", ".join(ai_libs) if ai_libs else "AI libraries"
        add(
            "ai_ml",
            question_key="ai-feature",
            question="What AI or ML feature does your project include?",
            suggested_answer=(
                f"This project uses {ai_lib} for an AI-powered feature. "
                "It takes defined input, runs inference or a model call, and returns a result to the user."
            ),
            common_mistakes="Explaining AI in general without your project's input/output.",
            confidence_tip="State: input data → model/prompt → output — with one file reference.",
            difficulty="advanced",
        )
        add(
            "ai_ml",
            question_key="ai-integration",
            question="How is AI integrated into the rest of the application?",
            suggested_answer=(
                "The backend or a service module calls the AI component when needed. "
                "Results are stored or shown in the UI like any other API response."
            ),
            common_mistakes="Not knowing where inference runs — client vs server.",
            confidence_tip="Clarify whether the model runs in the browser, server, or external API.",
            difficulty="advanced",
        )

    # --- Deployment ---
    add(
        "deployment",
        question_key="local-run",
        question="How do you run this project locally?",
        suggested_answer=(
            "Install dependencies, set environment variables from the example env file, "
            "start the backend and frontend, then open the app in the browser."
        ),
        common_mistakes="Cannot run the demo live during viva.",
        confidence_tip="Practice the exact commands the night before.",
        difficulty="beginner",
    )
    add(
        "deployment",
        question_key="production-deploy",
        question="How would you deploy this project to production?",
        suggested_answer=_truncate(
            _deployment_answer(context),
            300,
        ),
        common_mistakes="Only saying 'host on cloud' without build or env steps.",
        confidence_tip="Mention: build → configure secrets → migrate DB → start service.",
        difficulty="advanced",
    )
    if context.has_devops or context.tech_stack_summary.devops.docker:
        add(
            "deployment",
            question_key="docker-ci",
            question="How do Docker or CI/CD fit into this project?",
            suggested_answer=(
                "Docker packages the app with its dependencies for consistent runs. "
                "CI/CD automates tests and deployment when code is pushed."
            ),
            common_mistakes="Not opening the Dockerfile or workflow file when asked.",
            confidence_tip="Open docker-compose or CI config and explain one service/stage.",
            difficulty="advanced",
        )

    # --- Tricky follow-ups ---
    add(
        "follow_up",
        question_key="scale-project",
        question="How would you scale this project for more users?",
        suggested_answer=(
            "I would add caching, optimize database queries, and run multiple backend instances "
            "behind a load balancer. Static assets can go on a CDN."
        ),
        common_mistakes="Jumping to microservices without fixing obvious bottlenecks first.",
        confidence_tip="Mention one concrete bottleneck in your current design.",
        difficulty="advanced",
    )
    add(
        "follow_up",
        question_key="improvements",
        question="What would you improve if you had more time?",
        suggested_answer=(
            "I would add automated tests, stronger input validation, and better logging. "
            "Documentation and monitoring would make it production-ready."
        ),
        common_mistakes="Listing features you never planned — keep it realistic.",
        confidence_tip="Pick two improvements you genuinely understand how to implement.",
        difficulty="intermediate",
    )
    if context.has_auth:
        auth_type = context.tech_stack_summary.auth.type or "authentication"
        add(
            "follow_up",
            question_key="auth-deep-dive",
            question="Explain how authentication works in YOUR project.",
            suggested_answer=(
                f"The project uses {auth_type}. "
                "On login, credentials are verified and a token or session is issued. "
                "Protected routes check that token before allowing access."
            ),
            common_mistakes="Confusing authentication (who you are) with authorization (what you can do).",
            confidence_tip="Walk through login → token/session → protected route in order.",
            difficulty="advanced",
        )
    add(
        "follow_up",
        question_key="hardest-challenge",
        question="What was the hardest challenge you faced?",
        suggested_answer=(
            "Integrating multiple layers — UI, API, and database — so data stayed consistent. "
            "I debugged with logs and tested one flow end to end until it worked."
        ),
        common_mistakes="Inventing a challenge you cannot describe technically.",
        confidence_tip="Use STAR: situation, task, action, result — in under 45 seconds.",
        difficulty="intermediate",
    )
    add(
        "follow_up",
        question_key="security",
        question="What security measures does your project have?",
        suggested_answer=(
            "Passwords and secrets are not stored in code. "
            "Inputs are validated, and authenticated routes protect sensitive operations."
        ),
        common_mistakes="Claiming 'fully secure' without naming one concrete measure.",
        confidence_tip="Mention validation, auth, and env-based secrets — whichever apply.",
        difficulty="advanced",
    )

    return questions


def viva_categories_from_questions(questions: list[VivaQuestionDraft]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in questions:
        if item.category not in seen:
            seen.add(item.category)
            ordered.append(item.category)
    return ordered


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


def _first_api_hint(context: ExplanationContext) -> str | None:
    if not context.api_endpoints_text.strip():
        return None
    first = context.api_endpoints_text.strip().splitlines()[0].lstrip("- ")
    return (
        f"Example: {first}. "
        "The handler validates input, calls business logic, and returns JSON to the client."
    )


def _first_db_hint(context: ExplanationContext) -> str | None:
    if not context.db_entities_text.strip():
        return None
    first = context.db_entities_text.strip().splitlines()[0].lstrip("- ")
    return f"Main entity: {first}"


def _deployment_answer(context: ExplanationContext) -> str:
    if context.has_devops or context.tech_stack_summary.devops.docker:
        return (
            "Build Docker images, push to a registry, and run containers with production env vars. "
            "Run database migrations before switching traffic to the new version."
        )
    return (
        "Build the frontend, deploy the backend to a cloud host, configure the database, "
        "and set environment variables for secrets and API URLs."
    )
