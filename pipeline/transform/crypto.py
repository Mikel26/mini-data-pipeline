"""Transform CoinGecko market payloads into staging-shaped DataFrames."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

import pandas as pd

from pipeline.utils.logging import get_logger

log = get_logger(__name__)

CRYPTO_COLUMNS = [
    "snapshot_date",
    "coin_id",
    "symbol",
    "name",
    "price_usd",
    "market_cap_usd",
    "volume_24h_usd",
    "price_change_24h_pct",
]


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _snapshot_date(item: dict[str, Any]) -> date:
    ts = item.get("last_updated")
    if isinstance(ts, str) and ts:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).date()
    return datetime.now(timezone.utc).date()


def transform_crypto(raw_payload: list[dict[str, Any]]) -> pd.DataFrame:
    """Flatten a CoinGecko markets response into one row per coin."""
    records: list[dict[str, Any]] = []
    for item in raw_payload:
        coin_id = item.get("id")
        if not coin_id or item.get("current_price") is None:
            log.warning("transform.crypto.skip", coin_id=coin_id, reason="missing id/price")
            continue
        records.append(
            {
                "snapshot_date": _snapshot_date(item),
                "coin_id": coin_id,
                "symbol": str(item.get("symbol", "")).upper(),
                "name": item.get("name") or coin_id,
                "price_usd": _to_float(item.get("current_price")),
                "market_cap_usd": _to_float(item.get("market_cap")),
                "volume_24h_usd": _to_float(item.get("total_volume")),
                "price_change_24h_pct": _to_float(item.get("price_change_percentage_24h")),
            }
        )

    df = pd.DataFrame.from_records(records, columns=CRYPTO_COLUMNS)
    df = df.drop_duplicates(subset=["snapshot_date", "coin_id"], keep="last")
    return df.reset_index(drop=True)
