"""Unit tests for the FX transformer."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from pipeline.transform.fx import FX_COLUMNS, transform_fx


def test_transform_fx_shape(frankfurter_sample: dict[str, Any]) -> None:
    df = transform_fx(frankfurter_sample)
    assert list(df.columns) == FX_COLUMNS
    assert len(df) == 5
    assert (df["base_currency"] == "USD").all()
    assert df["rate_date"].iloc[0] == date(2026, 6, 14)
    assert df["rate"].dtype.kind == "f"


def test_transform_fx_values(frankfurter_sample: dict[str, Any]) -> None:
    df = transform_fx(frankfurter_sample)
    eur = df.loc[df["quote_currency"] == "EUR", "rate"].iloc[0]
    assert eur == pytest.approx(0.9234)


def test_transform_fx_empty() -> None:
    df = transform_fx({"base": "USD", "date": "2026-06-14", "rates": {}})
    assert df.empty
    assert list(df.columns) == FX_COLUMNS


def test_transform_fx_dedup() -> None:
    payload = {"base": "USD", "date": "2026-06-14", "rates": {"EUR": 0.9}}
    df = transform_fx(payload)
    assert len(df) == 1
