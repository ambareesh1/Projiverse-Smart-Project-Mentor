"""Sample manifest fixtures for tech stack tests."""

SAMPLE_REACT_FASTAPI_PACKAGE_JSON = """{
  "name": "student-project",
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "typescript": "^5.3.0"
  }
}"""

SAMPLE_FASTAPI_REQUIREMENTS = """
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
psycopg[binary]>=3.2.0
opencv-python>=4.8.0
python-jose[cryptography]>=3.3.0
"""

SAMPLE_ENV_EXAMPLE = """
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/app
JWT_SECRET=change-me
"""

SAMPLE_DOCKER_COMPOSE = """
services:
  db:
    image: postgres:16
  api:
    build: .
"""

SAMPLE_DOCKERFILE = "FROM python:3.11-slim\nWORKDIR /app\n"

SAMPLE_README = "# Student Project\nReact frontend with FastAPI backend.\n"
