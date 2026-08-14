"""Shared SQLAlchemy declarative base.

Every module's `infrastructure/models.py` must map its tables against this single Base so
all tables share one MetaData registry — required for cross-module ForeignKey references
(e.g., `organizations.created_by -> users.id`) to resolve, and for Alembic's
`target_metadata` to see every table across the whole application.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
