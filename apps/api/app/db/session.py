"""SQLAlchemy session factory — used by FastAPI deps and workers."""

from app.db.base import SessionLocal

__all__ = ["SessionLocal"]
