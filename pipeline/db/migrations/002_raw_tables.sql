CREATE TABLE IF NOT EXISTS raw.fx_rates_response (
    id BIGSERIAL PRIMARY KEY,
    source VARCHAR(20) NOT NULL DEFAULT 'frankfurter',
    payload JSONB NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_raw_fx_ingested_at ON raw.fx_rates_response(ingested_at);

CREATE TABLE IF NOT EXISTS raw.crypto_prices_response (
    id BIGSERIAL PRIMARY KEY,
    source VARCHAR(20) NOT NULL DEFAULT 'coingecko',
    payload JSONB NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_raw_crypto_ingested_at ON raw.crypto_prices_response(ingested_at);
