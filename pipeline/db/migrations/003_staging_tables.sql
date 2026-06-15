CREATE TABLE IF NOT EXISTS stg.fx_rates (
    rate_date DATE NOT NULL,
    base_currency VARCHAR(10) NOT NULL,
    quote_currency VARCHAR(10) NOT NULL,
    rate NUMERIC(20, 8) NOT NULL,
    source VARCHAR(20) NOT NULL DEFAULT 'frankfurter',
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (rate_date, base_currency, quote_currency, source)
);

CREATE TABLE IF NOT EXISTS stg.crypto_prices (
    snapshot_date DATE NOT NULL,
    coin_id VARCHAR(100) NOT NULL,
    symbol VARCHAR(50) NOT NULL,
    name VARCHAR(200) NOT NULL,
    price_usd NUMERIC(20, 8) NOT NULL,
    market_cap_usd NUMERIC(20, 2),
    volume_24h_usd NUMERIC(20, 2),
    price_change_24h_pct NUMERIC(10, 4),
    source VARCHAR(20) NOT NULL DEFAULT 'coingecko',
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (snapshot_date, coin_id, source)
);
