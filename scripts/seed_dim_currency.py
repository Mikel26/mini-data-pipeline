"""Seed dim.dim_currency with known fiats (ISO 4217) and major cryptos (idempotent)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text

from pipeline.db.connection import get_connection
from pipeline.utils.logging import get_logger

log = get_logger(__name__)

# (code, name, symbol) -- symbol may be None
FIATS: list[tuple[str, str, str | None]] = [
    ("USD", "US Dollar", "$"),
    ("EUR", "Euro", "€"),
    ("GBP", "British Pound", "£"),
    ("JPY", "Japanese Yen", "¥"),
    ("AUD", "Australian Dollar", "$"),
    ("CAD", "Canadian Dollar", "$"),
    ("CHF", "Swiss Franc", "Fr"),
    ("CNY", "Chinese Yuan", "¥"),
    ("HKD", "Hong Kong Dollar", "$"),
    ("NZD", "New Zealand Dollar", "$"),
    ("SEK", "Swedish Krona", "kr"),
    ("NOK", "Norwegian Krone", "kr"),
    ("DKK", "Danish Krone", "kr"),
    ("SGD", "Singapore Dollar", "$"),
    ("MXN", "Mexican Peso", "$"),
    ("BRL", "Brazilian Real", "R$"),
    ("ZAR", "South African Rand", "R"),
    ("INR", "Indian Rupee", "₹"),
    ("KRW", "South Korean Won", "₩"),
    ("TRY", "Turkish Lira", "₺"),
    ("PLN", "Polish Zloty", "zł"),
    ("CZK", "Czech Koruna", "Kč"),
    ("HUF", "Hungarian Forint", "Ft"),
    ("RON", "Romanian Leu", "lei"),
    ("BGN", "Bulgarian Lev", "лв"),
    ("ISK", "Icelandic Krona", "kr"),
    ("ILS", "Israeli New Shekel", "₪"),
    ("IDR", "Indonesian Rupiah", "Rp"),
    ("MYR", "Malaysian Ringgit", "RM"),
    ("PHP", "Philippine Peso", "₱"),
    ("THB", "Thai Baht", "฿"),
]

# (code, name, symbol)
CRYPTOS: list[tuple[str, str, str | None]] = [
    ("BTC", "Bitcoin", "₿"),
    ("ETH", "Ethereum", "Ξ"),
    ("USDT", "Tether", "₮"),
    ("BNB", "BNB", None),
    ("SOL", "Solana", None),
    ("XRP", "XRP", None),
    ("USDC", "USD Coin", None),
    ("ADA", "Cardano", None),
    ("DOGE", "Dogecoin", "Ð"),
    ("TRX", "TRON", None),
    ("TON", "Toncoin", None),
    ("DOT", "Polkadot", None),
    ("MATIC", "Polygon", None),
    ("LTC", "Litecoin", "Ł"),
    ("SHIB", "Shiba Inu", None),
]

_UPSERT = text(
    """
    INSERT INTO dim.dim_currency (code, name, currency_type, symbol)
    VALUES (:code, :name, :currency_type, :symbol)
    ON CONFLICT (code) DO UPDATE
        SET name = EXCLUDED.name,
            currency_type = EXCLUDED.currency_type,
            symbol = EXCLUDED.symbol
    """
)


def _records() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for code, name, symbol in FIATS:
        rows.append({"code": code, "name": name, "currency_type": "fiat", "symbol": symbol})
    for code, name, symbol in CRYPTOS:
        rows.append({"code": code, "name": name, "currency_type": "crypto", "symbol": symbol})
    return rows


def seed_dim_currency() -> int:
    """Seed dim.dim_currency; returns the number of catalog rows upserted."""
    rows = _records()
    with get_connection() as conn:
        conn.execute(_UPSERT, rows)
    log.info("seed.dim_currency", rows=len(rows), fiats=len(FIATS), cryptos=len(CRYPTOS))
    return len(rows)


if __name__ == "__main__":
    seed_dim_currency()
