-- Real-world CoinGecko ids/symbols/names exceed the original sizes.
-- Widen in place so existing databases catch up (no-op on fresh installs).
ALTER TABLE stg.crypto_prices ALTER COLUMN coin_id TYPE VARCHAR(100);
ALTER TABLE stg.crypto_prices ALTER COLUMN symbol TYPE VARCHAR(50);
ALTER TABLE stg.crypto_prices ALTER COLUMN name TYPE VARCHAR(200);
ALTER TABLE dim.dim_currency ALTER COLUMN code TYPE VARCHAR(50);
ALTER TABLE dim.dim_currency ALTER COLUMN name TYPE VARCHAR(200);
