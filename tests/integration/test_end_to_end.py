"""End-to-end integration test against an ephemeral PostgreSQL (Docker required).

Skipped automatically when `testcontainers` (and Docker) are unavailable.
Run explicitly with: `pytest -m integration`.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

import pytest
from sqlalchemy import Engine, text

pytestmark = pytest.mark.integration
PostgresContainer = pytest.importorskip("testcontainers.postgres").PostgresContainer


@pytest.fixture(scope="module")
def pg_engine() -> Iterator[Engine]:
    from pipeline import config
    from pipeline.db import connection, migrate

    with PostgresContainer("postgres:16") as pg:
        url = pg.get_connection_url().replace("psycopg2", "psycopg")
        os.environ["DATABASE_URL"] = url
        config.get_settings.cache_clear()
        connection.get_engine.cache_clear()
        migrate.run_migrations()
        yield connection.get_engine()


def test_end_to_end_is_idempotent(
    pg_engine: Engine,
    frankfurter_sample: dict[str, Any],
    coingecko_sample: list[dict[str, Any]],
) -> None:
    from pipeline.load.marts import build_marts
    from pipeline.load.raw import load_crypto_raw, load_fx_raw
    from pipeline.load.staging import upsert_crypto_staging, upsert_fx_staging
    from pipeline.transform.crypto import transform_crypto
    from pipeline.transform.fx import transform_fx
    from scripts.seed_dim_currency import seed_dim_currency
    from scripts.seed_dim_date import seed_dim_date

    seed_dim_date("2026-06-01", "2026-06-30")
    seed_dim_currency()

    def one_cycle() -> None:
        load_fx_raw(frankfurter_sample)
        load_crypto_raw(coingecko_sample)
        upsert_fx_staging(transform_fx(frankfurter_sample))
        upsert_crypto_staging(transform_crypto(coingecko_sample))
        build_marts()

    one_cycle()
    with pg_engine.connect() as conn:
        first = conn.execute(text("SELECT COUNT(*) FROM fact.fact_price")).scalar_one()

    one_cycle()  # second run must not duplicate facts (idempotency)
    with pg_engine.connect() as conn:
        second = conn.execute(text("SELECT COUNT(*) FROM fact.fact_price")).scalar_one()

    assert first > 0
    assert first == second
