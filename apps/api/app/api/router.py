"""Aggregate API v1 routers."""

from fastapi import APIRouter

from app.api.routes import (
    admin,
    chunks,
    code_intelligence,
    diagrams,
    explanations,
    glossary,
    health,
    industry_upgrade,
    learning_roadmap,
    pipeline,
    projects,
    qa,
    structure,
    tech_stack,
    uploads,
    viva,
    voice,
)

api_router = APIRouter()
api_router.include_router(admin.router)
api_router.include_router(health.router)
api_router.include_router(projects.router)
api_router.include_router(uploads.router)
api_router.include_router(tech_stack.router)
api_router.include_router(structure.router)
api_router.include_router(code_intelligence.router)
api_router.include_router(chunks.router)
api_router.include_router(explanations.router)
api_router.include_router(learning_roadmap.router)
api_router.include_router(viva.router)
api_router.include_router(industry_upgrade.router)
api_router.include_router(diagrams.router)
api_router.include_router(glossary.router)
api_router.include_router(pipeline.router)
api_router.include_router(qa.router)
api_router.include_router(voice.router)
