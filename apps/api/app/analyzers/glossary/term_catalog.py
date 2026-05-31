"""Canonical glossary term definitions."""

from __future__ import annotations

from dataclasses import dataclass

from app.models.enums import DifficultyLevel


@dataclass(frozen=True)
class TermDefinition:
    term: str
    simple_meaning: str
    technical_meaning: str
    example: str
    difficulty_level: DifficultyLevel
    category: str


CANONICAL_TERMS: dict[str, TermDefinition] = {
    "Frontend": TermDefinition(
        term="Frontend",
        simple_meaning="The part of the app the user sees and clicks in a browser or app.",
        technical_meaning=(
            "Client-side presentation layer responsible for UI rendering, user input, "
            "and calling backend APIs."
        ),
        example="A React page that shows a product list.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="frontend",
    ),
    "Backend": TermDefinition(
        term="Backend",
        simple_meaning="The server-side part that handles business logic and data.",
        technical_meaning=(
            "Server application layer that exposes APIs, enforces rules, and talks to "
            "databases or external services."
        ),
        example="A FastAPI app with route handlers and services.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="backend",
    ),
    "API": TermDefinition(
        term="API",
        simple_meaning="A way for one part of software to ask another part for data or actions.",
        technical_meaning=(
            "Application Programming Interface — a defined contract of endpoints and messages "
            "between components."
        ),
        example="The frontend calls GET /api/items to fetch products.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="api",
    ),
    "REST API": TermDefinition(
        term="REST API",
        simple_meaning="A common web API style that uses URLs and HTTP methods like GET and POST.",
        technical_meaning=(
            "Representational State Transfer API using resource-oriented URLs, HTTP verbs, "
            "and stateless requests."
        ),
        example="POST /api/users creates a new user record.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="api",
    ),
    "Database": TermDefinition(
        term="Database",
        simple_meaning="Organized storage where the app keeps data long-term.",
        technical_meaning=(
            "Persistent data store (relational, document, or other) accessed through queries "
            "or an ORM."
        ),
        example="PostgreSQL storing users and orders tables.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="database",
    ),
    "Table": TermDefinition(
        term="Table",
        simple_meaning="A spreadsheet-like structure in a relational database.",
        technical_meaning="A relational database relation with rows and typed columns.",
        example="A users table with id, email, and created_at columns.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="database",
    ),
    "Model": TermDefinition(
        term="Model",
        simple_meaning="A code representation of data the app works with.",
        technical_meaning=(
            "A class or schema mapping application objects to database records or API payloads."
        ),
        example="A User model mapped to the users table.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="database",
    ),
    "Controller": TermDefinition(
        term="Controller",
        simple_meaning="Code that receives requests and decides what should happen next.",
        technical_meaning=(
            "Request handler layer that routes HTTP input to services and returns responses."
        ),
        example="ItemsController handling GET /api/items.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="backend",
    ),
    "Service": TermDefinition(
        term="Service",
        simple_meaning="Code that contains the main business rules of the app.",
        technical_meaning=(
            "Application service layer encapsulating domain logic separate from transport "
            "and persistence."
        ),
        example="OrderService calculating totals and validating stock.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="backend",
    ),
    "Repository": TermDefinition(
        term="Repository",
        simple_meaning="Code that reads and writes data from the database.",
        technical_meaning=(
            "Persistence abstraction that isolates data access queries from business logic."
        ),
        example="UserRepository.find_by_email(...).",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="backend",
    ),
    "Component": TermDefinition(
        term="Component",
        simple_meaning="A reusable UI building block in frontend frameworks.",
        technical_meaning=(
            "Encapsulated UI unit with its own markup, behavior, and optional state."
        ),
        example="A ProductCard component showing title and price.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="frontend",
    ),
    "Hook": TermDefinition(
        term="Hook",
        simple_meaning="A React feature that lets function components use state and effects.",
        technical_meaning=(
            "React function such as useState or useEffect that connects components to React "
            "features."
        ),
        example="useState to store form input in a login page.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="frontend",
    ),
    "State": TermDefinition(
        term="State",
        simple_meaning="Data that can change while the user uses the app.",
        technical_meaning=(
            "Mutable application data managed by a component, store, or backend session."
        ),
        example="Cart item count updating after add-to-cart.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="frontend",
    ),
    "Props": TermDefinition(
        term="Props",
        simple_meaning="Inputs passed from a parent component to a child component.",
        technical_meaning="Read-only properties passed into React components.",
        example="Passing userName to a WelcomeBanner component.",
        difficulty_level=DifficultyLevel.BEGINNER,
        category="frontend",
    ),
    "Authentication": TermDefinition(
        term="Authentication",
        simple_meaning="Checking who a user is before allowing access.",
        technical_meaning=(
            "Identity verification process, often via credentials, tokens, or OAuth flows."
        ),
        example="Login form verifying email and password.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="security",
    ),
    "JWT": TermDefinition(
        term="JWT",
        simple_meaning="A compact signed token used to prove a user is logged in.",
        technical_meaning=(
            "JSON Web Token — signed claim set used for stateless authentication between "
            "client and server."
        ),
        example="Authorization: Bearer eyJhbGciOi...",
        difficulty_level=DifficultyLevel.ADVANCED,
        category="security",
    ),
    "Middleware": TermDefinition(
        term="Middleware",
        simple_meaning="Code that runs before or after a request reaches the main handler.",
        technical_meaning=(
            "Intercepting layer in the request pipeline for auth, logging, CORS, or validation."
        ),
        example="Auth middleware rejecting requests without a valid token.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="backend",
    ),
    "ORM": TermDefinition(
        term="ORM",
        simple_meaning="A tool that lets code work with database rows as objects.",
        technical_meaning=(
            "Object-Relational Mapper translating between classes and SQL tables."
        ),
        example="SQLAlchemy mapping a User class to the users table.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="database",
    ),
    "Migration": TermDefinition(
        term="Migration",
        simple_meaning="A versioned change to database structure over time.",
        technical_meaning=(
            "Schema evolution script applied in order to create or alter tables safely."
        ),
        example="Alembic migration adding an orders table.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="database",
    ),
    "Docker": TermDefinition(
        term="Docker",
        simple_meaning="A tool that packages apps so they run the same way on any machine.",
        technical_meaning=(
            "Container platform bundling app code, runtime, and dependencies into images."
        ),
        example="Dockerfile building an API container image.",
        difficulty_level=DifficultyLevel.INTERMEDIATE,
        category="devops",
    ),
    "AI Model": TermDefinition(
        term="AI Model",
        simple_meaning="Software trained to make predictions or generate outputs from input.",
        technical_meaning=(
            "Machine learning or LLM model used for inference, classification, or generation."
        ),
        example="A model predicting sentiment from review text.",
        difficulty_level=DifficultyLevel.ADVANCED,
        category="ai",
    ),
    "Embedding": TermDefinition(
        term="Embedding",
        simple_meaning="A numeric representation of text or data used for similarity search.",
        technical_meaning=(
            "Dense vector encoding capturing semantic meaning for retrieval or clustering."
        ),
        example="Converting code chunks into vectors for Q&A search.",
        difficulty_level=DifficultyLevel.ADVANCED,
        category="ai",
    ),
    "Vector DB": TermDefinition(
        term="Vector DB",
        simple_meaning="A database optimized for searching similar vectors.",
        technical_meaning=(
            "Vector database supporting approximate nearest neighbor search over embeddings."
        ),
        example="pgvector storing code chunk embeddings for RAG.",
        difficulty_level=DifficultyLevel.ADVANCED,
        category="ai",
    ),
}
