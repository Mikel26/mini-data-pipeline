"""Persist full API responses to the raw layer as JSONB (append-only history)."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import text

from pipeline.db.connection import get_connection
from pipeline.utils.logging import get_logger

log = get_logger(__name__)

_INSERT_FX = text(
    "INSERT INTO raw.fx_rates_response (source, payload) "
    "VALUES (:source, CAST(:payload AS JSONB)) RETURNING id"
)
_INSERT_CRYPTO = text(
    "INSERT INTO raw.crypto_prices_response (source, payload) "
    "VALUES (:source, CAST(:payload AS JSONB)) RETURNING id"
)


def load_fx_raw(payload: dict[str, Any], source: str = "frankfurter") -> int:
    """Append a Frankfurter response to raw.fx_rates_response. Returns the new id."""
    with get_connection() as conn:
        new_id = conn.execute(
            _INSERT_FX, {"source": source, "payload": json.dumps(payload)}
        ).scalar_one()
    log.info("raw.fx_loaded", raw_id=new_id)
    return int(new_id)


def load_crypto_raw(payload: list[dict[str, Any]], source: str = "coingecko") -> int:
    """Append a CoinGecko response to raw.crypto_prices_response. Returns the new id."""
    with get_connection() as conn:
        new_id = conn.execute(
            _INSERT_CRYPTO, {"source": source, "payload": json.dumps(payload)}
        ).scalar_one()
    log.info("raw.crypto_loaded", raw_id=new_id, n_items=len(payload))
    return int(new_id)
