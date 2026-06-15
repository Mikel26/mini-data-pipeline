"""Build the dimensional marts (star schema) from the staging layer.

Steps (all in one transaction):
1. Ensure every currency present in staging exists in dim.dim_currency
   (auto-registering cryptos / fiats not covered by the seed catalog).
2. UPSERT fact.fact_price from stg.fx_rates and stg.crypto_prices.

Semantics: ``fact_price.price_usd`` is the USD value of ONE unit of the
currency. For crypto that is the coin price directly; for FX it is ``1 / rate``
(Frankfurter quotes ``rate`` units of the quote currency per 1 USD).
"""

from __future__ import annotations

from pipeline.db.connection import get_engine
from pipeline.utils.logging import get_logger

log = get_logger(__name__)

# --- Step 1: register currencies seen in staging (idempotent) ---
_REGISTER_FX_CURRENCIES = """
INSERT INTO dim.dim_currency (code, name, currency_type, symbol)
SELECT code, code, 'fiat', NULL
FROM (
    SELECT DISTINCT quote_currency AS code FROM stg.fx_rates
    UNION
    SELECT DISTINCT base_currency FROM stg.fx_rates
) q
ON CONFLICT (code) DO NOTHING
"""

_REGISTER_CRYPTO_CURRENCIES = """
INSERT INTO dim.dim_currency (code, name, currency_type, symbol)
SELECT code, name, 'crypto', NULL
FROM (
    SELECT DISTINCT ON (UPPER(symbol)) UPPER(symbol) AS code, name
    FROM stg.crypto_prices
    ORDER BY UPPER(symbol), market_cap_usd DESC NULLS LAST
) c
ON CONFLICT (code) DO NOTHING
"""

# --- Step 2: build facts (idempotent UPSERT) ---
_BUILD_FX_FACTS = """
INSERT INTO fact.fact_price (date_key, currency_key, source, price_usd)
SELECT d.date_key, c.currency_key, s.source, (1.0 / s.rate)::numeric(20, 8)
FROM stg.fx_rates s
JOIN dim.dim_currency c ON c.code = s.quote_currency
JOIN dim.dim_date d ON d.full_date = s.rate_date
WHERE s.rate <> 0
ON CONFLICT (date_key, currency_key, source) DO UPDATE
    SET price_usd = EXCLUDED.price_usd,
        ingested_at = NOW()
"""

_BUILD_CRYPTO_FACTS = """
INSERT INTO fact.fact_price
    (date_key, currency_key, source, price_usd,
     market_cap_usd, volume_24h_usd, price_change_24h_pct)
SELECT d.date_key, c.currency_key, s.source, s.price_usd,
       s.market_cap_usd, s.volume_24h_usd, s.price_change_24h_pct
FROM (
    SELECT DISTINCT ON (snapshot_date, UPPER(symbol), source)
        snapshot_date,
        UPPER(symbol) AS code,
        source,
        price_usd,
        market_cap_usd,
        volume_24h_usd,
        price_change_24h_pct
    FROM stg.crypto_prices
    ORDER BY snapshot_date, UPPER(symbol), source, market_cap_usd DESC NULLS LAST
) s
JOIN dim.dim_currency c ON c.code = s.code
JOIN dim.dim_date d ON d.full_date = s.snapshot_date
ON CONFLICT (date_key, currency_key, source) DO UPDATE
    SET price_usd = EXCLUDED.price_usd,
        market_cap_usd = EXCLUDED.market_cap_usd,
        volume_24h_usd = EXCLUDED.volume_24h_usd,
        price_change_24h_pct = EXCLUDED.price_change_24h_pct,
        ingested_at = NOW()
"""


def build_marts() -> dict[str, int]:
    """Register currencies and UPSERT facts. Returns affected-row counts."""
    engine = get_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql(_REGISTER_FX_CURRENCIES)
        conn.exec_driver_sql(_REGISTER_CRYPTO_CURRENCIES)
        fx_facts = conn.exec_driver_sql(_BUILD_FX_FACTS).rowcount
        crypto_facts = conn.exec_driver_sql(_BUILD_CRYPTO_FACTS).rowcount

    result = {"fx_facts": fx_facts, "crypto_facts": crypto_facts}
    log.info("marts.built", **result)
    return result
