"""Default and dynamic suggested questions for project Q&A."""

from __future__ import annotations

DEFAULT_SUGGESTED_QUESTIONS: tuple[str, ...] = (
    "What is this project about?",
    "Explain the architecture.",
    "How does frontend call backend?",
    "Where is database used?",
    "Explain login flow.",
    "How do I explain this project in viva?",
    "How can I make this project industry-ready?",
)

CONDITIONAL_QUESTIONS: tuple[tuple[str, str], ...] = (
    ("has_auth", "Explain the authentication and login flow."),
    ("has_ai", "How is AI or machine learning used in this project?"),
    ("has_frontend", "Which frontend files should I read first?"),
    ("has_backend", "Walk me through the main backend API routes."),
    ("has_database", "Explain the database models and tables."),
)
