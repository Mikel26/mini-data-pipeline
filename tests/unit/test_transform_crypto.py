"""Unit tests for the crypto transformer."""

from __future__ import annotations

from datetime import date
from typing import Any

from pipeline.transform.crypto import CRYPTO_COLUMNS, transform_crypto


def test_transform_crypto_shape(coingecko_sample: list[dict[str, Any]]) -> None:
    df = transform_crypto(coingecko_sample)
    assert list(df.columns) == CRYPTO_COLUMNS
    # The null-price "ghostcoin" row is skipped.
    assert len(df) == 4


def test_transform_crypto_values(coingecko_sample: list[dict[str, Any]]) -> None:
    df = transform_crypto(coingecko_sample)
    btc = df.loc[df["coin_id"] == "bitcoin"].iloc[0]
    assert btc["symbol"] == "BTC"
    assert btc["price_usd"] == 67234.21
    assert btc["snapshot_date"] == date(2026, 6, 14)


def test_transform_crypto_symbols_uppercased(coingecko_sample: list[dict[str, Any]]) -> None:
    df = transform_crypto(coingecko_sample)
    assert (df["symbol"] == df["symbol"].str.upper()).all()


def test_transform_crypto_skips_null_price(coingecko_sample: list[dict[str, Any]]) -> None:
    df = transform_crypto(coingecko_sample)
    assert "ghostcoin" not in set(df["coin_id"])


def test_transform_crypto_empty() -> None:
    df = transform_crypto([])
    assert df.empty
    assert list(df.columns) == CRYPTO_COLUMNS
