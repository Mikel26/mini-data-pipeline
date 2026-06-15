"""Populate dim.dim_date over a configurable date range (idempotent)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

from sqlalchemy import text

from pipeline.config import get_settings
from pipeline.db.connection import get_connection
from pipeline.utils.logging import get_logger

log = get_logger(__name__)

_INSERT = text(
    """
    INSERT INTO dim.dim_date
        (date_key, full_date, year, quarter, month, day, day_of_week, is_weekend)
    VALUES
        (:date_key, :full_date, :year, :quarter, :month, :day, :day_of_week, :is_weekend)
    ON CONFLICT (date_key) DO NOTHING
    """
)


def _daterange(start: date, end: date) -> Iterator[date]:
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def build_rows(start: date, end: date) -> list[dict[str, Any]]:
    """Build one dim_date row per day in [start, end]."""
    rows: list[dict[str, Any]] = []
    for d in _daterange(start, end):
        rows.append(
            {
                "date_key": d.year * 10000 + d.month * 100 + d.day,
                "full_date": d,
                "year": d.year,
                "quarter": (d.month - 1) // 3 + 1,
                "month": d.month,
                "day": d.day,
                "day_of_week": d.weekday(),  # Monday=0 .. Sunday=6
                "is_weekend": d.weekday() >= 5,
            }
        )
    return rows


def seed_dim_date(start: str | None = None, end: str | None = None) -> int:
    """Seed dim.dim_date; returns the number of rows generated."""
    settings = get_settings()
    start_d = date.fromisoformat(start or settings.dim_date_start)
    end_d = date.fromisoformat(end or settings.dim_date_end)
    rows = build_rows(start_d, end_d)
    with get_connection() as conn:
        conn.execute(_INSERT, rows)
    log.info("seed.dim_date", rows=len(rows), start=str(start_d), end=str(end_d))
    return len(rows)


if __name__ == "__main__":
    seed_dim_date()
