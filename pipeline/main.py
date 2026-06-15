"""Pipeline entrypoint: orchestrate extract -> raw -> transform -> staging -> marts.

Run with ``python -m pipeline.main`` (or ``make run``). Requires the database
schemas + dimensions to exist first (``make up`` runs migrations and seeds).
"""

from __future__ import annotations

from pipeline.extract.coingecko import CoinGeckoExtractor
from pipeline.extract.frankfurter import FrankfurterExtractor
from pipeline.load.marts import build_marts
from pipeline.load.raw import load_crypto_raw, load_fx_raw
from pipeline.load.staging import upsert_crypto_staging, upsert_fx_staging
from pipeline.transform.crypto import transform_crypto
from pipeline.transform.fx import transform_fx
from pipeline.utils.logging import get_logger

log = get_logger(__name__)


def run() -> None:
    """Execute the full ETL flow once. Idempotent across runs."""
    log.info("pipeline.start")

    # --- Extract ---
    fx_payload = FrankfurterExtractor().extract()
    crypto_payload = CoinGeckoExtractor().extract()
    log.info(
        "pipeline.extracted",
        fx_rates=len(fx_payload.get("rates", {})),
        crypto_count=len(crypto_payload),
    )

    # --- Load raw (append-only JSONB history) ---
    load_fx_raw(fx_payload)
    load_crypto_raw(crypto_payload)
    log.info("pipeline.raw_loaded")

    # --- Transform + load staging (idempotent UPSERT by natural key) ---
    fx_df = transform_fx(fx_payload)
    crypto_df = transform_crypto(crypto_payload)
    fx_rows = upsert_fx_staging(fx_df)
    crypto_rows = upsert_crypto_staging(crypto_df)
    log.info("pipeline.staging_loaded", fx_rows=fx_rows, crypto_rows=crypto_rows)

    # --- Build dimensional marts (star schema) ---
    counts = build_marts()
    log.info("pipeline.marts_built", **counts)

    log.info("pipeline.complete")


if __name__ == "__main__":
    run()
