"""SQLAlchemy engine + connection helpers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Connection, Engine, create_engine

from pipeline.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Return a cached SQLAlchemy engine for the configured database."""
    return create_engine(get_settings().database_url, pool_pre_ping=True, future=True)


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Yield a connection inside a transaction (commit on success, rollback on error)."""
    with get_engine().begin() as conn:
        yield conn
