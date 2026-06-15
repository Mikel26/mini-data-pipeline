CREATE TABLE IF NOT EXISTS dim.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dim.dim_currency (
    currency_key SERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    currency_type VARCHAR(10) NOT NULL CHECK (currency_type IN ('fiat', 'crypto')),
    symbol VARCHAR(10)
);

CREATE TABLE IF NOT EXISTS fact.fact_price (
    date_key INTEGER NOT NULL REFERENCES dim.dim_date(date_key),
    currency_key INTEGER NOT NULL REFERENCES dim.dim_currency(currency_key),
    source VARCHAR(20) NOT NULL,
    price_usd NUMERIC(20, 8) NOT NULL,
    market_cap_usd NUMERIC(20, 2),
    volume_24h_usd NUMERIC(20, 2),
    price_change_24h_pct NUMERIC(10, 4),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (date_key, currency_key, source)
);

CREATE INDEX IF NOT EXISTS idx_fact_price_date ON fact.fact_price(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_price_currency ON fact.fact_price(currency_key);
