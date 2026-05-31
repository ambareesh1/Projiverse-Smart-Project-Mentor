"""Rule-based folder and file explanations for structure analysis."""

from __future__ import annotations

FOLDER_EXPLANATIONS: dict[str, dict[str, str]] = {
    "src": {
        "role": "frontend",
        "explanation": "The src folder usually holds the main source code for the application.",
    },
    "pages": {
        "role": "frontend",
        "explanation": (
            "The pages folder contains screen-level UI pages that users navigate between."
        ),
    },
    "components": {
        "role": "frontend",
        "explanation": (
            "The components folder contains reusable UI pieces like buttons, cards, and forms."
        ),
    },
    "hooks": {
        "role": "frontend",
        "explanation": (
            "The hooks folder contains reusable React logic that components can share."
        ),
    },
    "controllers": {
        "role": "backend",
        "explanation": (
            "Controllers receive requests from the frontend and send responses back."
        ),
    },
    "routes": {
        "role": "backend",
        "explanation": (
            "The routes folder defines API URLs and connects them to handler functions."
        ),
    },
    "services": {
        "role": "backend",
        "explanation": "The services folder usually contains business logic and API calling code.",
    },
    "repositories": {
        "role": "backend",
        "explanation": (
            "Repositories handle database read/write operations so other layers stay clean."
        ),
    },
    "models": {
        "role": "backend",
        "explanation": (
            "Models describe data shapes used by the backend, often matching database tables."
        ),
    },
    "schemas": {
        "role": "backend",
        "explanation": (
            "Schemas validate incoming and outgoing data so requests stay safe and predictable."
        ),
    },
    "middleware": {
        "role": "backend",
        "explanation": (
            "Middleware runs before or after requests for tasks like logging, auth, or CORS."
        ),
    },
    "migrations": {
        "role": "database",
        "explanation": (
            "Migrations track database changes over time so tables can evolve safely."
        ),
    },
    "schema": {
        "role": "database",
        "explanation": (
            "The schema folder defines how database tables and relationships are structured."
        ),
    },
    "seeds": {
        "role": "database",
        "explanation": "Seed files insert starter data into the database for testing or demos.",
    },
    "notebooks": {
        "role": "ai",
        "explanation": (
            "Notebooks are often used to experiment with AI models and data step by step."
        ),
    },
    "training": {
        "role": "ai",
        "explanation": "The training folder contains scripts or assets used to train AI models.",
    },
    "inference": {
        "role": "ai",
        "explanation": "Inference code runs a trained model to produce predictions on new data.",
    },
    "config": {
        "role": "config",
        "explanation": "The config folder stores settings that control how the app behaves.",
    },
    "tests": {
        "role": "tests",
        "explanation": "The tests folder contains automated checks that verify the project works.",
    },
    "test": {
        "role": "tests",
        "explanation": "The test folder contains automated checks that verify the project works.",
    },
    "__tests__": {
        "role": "tests",
        "explanation": "This folder contains frontend or backend automated tests.",
    },
    "deployment": {
        "role": "deployment",
        "explanation": "Deployment files describe how the project is packaged and released.",
    },
    "deploy": {
        "role": "deployment",
        "explanation": "Deploy scripts and configs help publish the project to a server or cloud.",
    },
    "infra": {
        "role": "deployment",
        "explanation": "Infrastructure files define servers, containers, and cloud resources.",
    },
    "app": {
        "role": "backend",
        "explanation": "The app folder often contains the main backend application code.",
    },
    "api": {
        "role": "backend",
        "explanation": "The api folder defines backend endpoints that the frontend can call.",
    },
    "frontend": {
        "role": "frontend",
        "explanation": (
            "The frontend folder contains user-facing code such as pages and components."
        ),
    },
    "backend": {
        "role": "backend",
        "explanation": "The backend folder contains server-side logic, routes, and data handling.",
    },
    "public": {
        "role": "frontend",
        "explanation": "The public folder stores static assets like images and icons for the UI.",
    },
}

ROOT_IMPORTANT_FILES: dict[str, dict[str, str]] = {
    "readme.md": {
        "role": "docs",
        "explanation": "README explains what the project does and how to run it.",
    },
    "package.json": {
        "role": "config",
        "explanation": "package.json lists JavaScript dependencies and project scripts.",
    },
    "requirements.txt": {
        "role": "config",
        "explanation": "requirements.txt lists Python packages needed by the backend.",
    },
    "dockerfile": {
        "role": "deployment",
        "explanation": "Dockerfile describes how to build a container image for the project.",
    },
    "docker-compose.yml": {
        "role": "deployment",
        "explanation": "docker-compose.yml runs multiple services like app and database together.",
    },
    "docker-compose.yaml": {
        "role": "deployment",
        "explanation": "docker-compose.yaml runs multiple services like app and database together.",
    },
    ".env.example": {
        "role": "config",
        "explanation": ".env.example shows environment variables without exposing secrets.",
    },
    "main.py": {
        "role": "backend",
        "explanation": "main.py is often the entry point that starts the backend server.",
    },
    "program.cs": {
        "role": "backend",
        "explanation": "Program.cs is usually the entry point for a .NET backend application.",
    },
    "appsettings.json": {
        "role": "config",
        "explanation": "appsettings.json stores configuration values for a .NET application.",
    },
    "pyproject.toml": {
        "role": "config",
        "explanation": "pyproject.toml defines Python project metadata and dependencies.",
    },
}

MODULE_DEFINITIONS: list[dict[str, str]] = [
    {
        "name": "Frontend Module",
        "module_type": "frontend",
        "description": "User interface code such as pages, components, hooks, and client services.",
        "roles": "frontend",
    },
    {
        "name": "Backend Module",
        "module_type": "backend",
        "description": "Server-side logic including routes, controllers, services, and models.",
        "roles": "backend",
    },
    {
        "name": "Database Module",
        "module_type": "database",
        "description": "Database schema, migrations, seeds, and data access related files.",
        "roles": "database",
    },
    {
        "name": "AI/ML Module",
        "module_type": "ai",
        "description": "Machine learning notebooks, models, training, and inference code.",
        "roles": "ai",
    },
    {
        "name": "DevOps Module",
        "module_type": "devops",
        "description": "Deployment, Docker, CI/CD, and infrastructure configuration.",
        "roles": "deployment,config",
    },
    {
        "name": "Shared Utilities Module",
        "module_type": "shared",
        "description": "Shared helpers, utilities, and cross-cutting code used by multiple areas.",
        "roles": "shared,tests,config",
    },
]
