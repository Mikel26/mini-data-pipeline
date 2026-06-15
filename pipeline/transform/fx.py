"""Transform Frankfurter FX payloads into staging-shaped DataFrames."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd

FX_COLUMNS = ["rate_date", "base_currency", "quote_currency", "rate"]


def transform_fx(raw_payload: dict[str, Any]) -> pd.DataFrame:
    """Flatten a Frankfurter response into one row per quote currency.

    Input shape::

        {"base": "USD", "date": "2026-06-14", "rates": {"EUR": 0.92, ...}}
    """
    rate_date = date.fromisoformat(raw_payload["date"])
    base = raw_payload["base"]
    rates = raw_payload.get("rates", {})

    records = [
        {
            "rate_date": rate_date,
            "base_currency": base,
            "quote_currency": quote,
            "rate": float(rate),
        }
        for quote, rate in rates.items()
    ]
    df = pd.DataFrame.from_records(records, columns=FX_COLUMNS)
    df = df.drop_duplicates(subset=["rate_date", "base_currency", "quote_currency"], keep="last")
    return df.reset_index(drop=True)
