"""UPSERT clean DataFrames into the staging layer (idempotent by natural key)."""

from __future__ import annotations

import math
from typing import Any, cast

import pandas as pd
from sqlalchemy import text

from pipeline.db.connection import get_connection
from pipeline.utils.logging import get_logger

log = get_logger(__name__)

_UPSERT_FX = text(
    """
    INSERT INTO stg.fx_rates (rate_date, base_currency, quote_currency, rate, source)
    VALUES (:rate_date, :base_currency, :quote_currency, :rate, :source)
    ON CONFLICT (rate_date, base_currency, quote_currency, source)
    DO UPDATE SET rate = EXCLUDED.rate, ingested_at = NOW()
    """
)

_UPSERT_CRYPTO = text(
    """
    INSERT INTO stg.crypto_prices (
        snapshot_date, coin_id, symbol, name,
        price_usd, market_cap_usd, volume_24h_usd, price_change_24h_pct, source
    )
    VALUES (
        :snapshot_date, :coin_id, :symbol, :name,
        :price_usd, :market_cap_usd, :volume_24h_usd, :price_change_24h_pct, :source
    )
    ON CONFLICT (snapshot_date, coin_id, source)
    DO UPDATE SET
        symbol = EXCLUDED.symbol,
        name = EXCLUDED.name,
        price_usd = EXCLUDED.price_usd,
        market_cap_usd = EXCLUDED.market_cap_usd,
        volume_24h_usd = EXCLUDED.volume_24h_usd,
        price_change_24h_pct = EXCLUDED.price_change_24h_pct,
        ingested_at = NOW()
    """
)


def _records(df: pd.DataFrame, source: str) -> list[dict[str, Any]]:
    """Convert a DataFrame into executemany param dicts, mapping NaN -> None."""
    raw = cast(list[dict[str, Any]], df.assign(source=source).to_dict(orient="records"))
    return [
        {k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in row.items()}
        for row in raw
    ]


def upsert_fx_staging(df: pd.DataFrame, source: str = "frankfurter") -> int:
    """UPSERT FX rates into stg.fx_rates. Returns number of rows processed."""
    if df.empty:
        log.info("staging.fx_skip", reason="empty dataframe")
        return 0
    records = _records(df, source)
    with get_connection() as conn:
        conn.execute(_UPSERT_FX, records)
    log.info("staging.fx_upserted", rows=len(records))
    return len(records)


def upsert_crypto_staging(df: pd.DataFrame, source: str = "coingecko") -> int:
    """UPSERT crypto prices into stg.crypto_prices. Returns number of rows processed."""
    if df.empty:
        log.info("staging.crypto_skip", reason="empty dataframe")
        return 0
    records = _records(df, source)
    with get_connection() as conn:
        conn.execute(_UPSERT_CRYPTO, records)
    log.info("staging.crypto_upserted", rows=len(records))
    return len(records)
