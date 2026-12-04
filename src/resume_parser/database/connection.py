"""SQLAlchemy connection and explicit schema initialization."""

import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Base class for the two resume database tables."""


def _database_url() -> str:
    """Read the PostgreSQL URL from the environment, with a local default."""
    return os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/resume_parser",
    )


engine = create_engine(_database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """Yield a session and always close it; suitable for scripts and jobs."""
    with SessionLocal() as session:
        yield session


def create_tables() -> None:
    """Create the mapped tables in the configured PostgreSQL database."""
    # Import registers the model metadata before create_all is called.
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
