"""Apply SQL migrations in alphabetical order (idempotent via IF NOT EXISTS)."""

from __future__ import annotations

from pathlib import Path

from pipeline.db.connection import get_engine
from pipeline.utils.logging import get_logger

log = get_logger(__name__)

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _split_statements(script: str) -> list[str]:
    """Split a SQL script into individual statements (DDL files have no embedded ';')."""
    return [stmt.strip() for stmt in script.split(";") if stmt.strip()]


def run_migrations() -> None:
    """Run every ``*.sql`` file under migrations/ in sorted order, transactionally."""
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not files:
        log.warning("migrate.no_files", directory=str(MIGRATIONS_DIR))
        return

    engine = get_engine()
    with engine.begin() as conn:
        for path in files:
            statements = _split_statements(path.read_text(encoding="utf-8"))
            for stmt in statements:
                conn.exec_driver_sql(stmt)
            log.info("migrate.applied", file=path.name, statements=len(statements))

    log.info("migrate.done", files=len(files))


if __name__ == "__main__":
    run_migrations()
