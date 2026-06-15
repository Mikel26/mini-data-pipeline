# Data dictionary

Source values used throughout: `source ∈ {'frankfurter', 'coingecko'}`.

## `raw` — landing layer (append-only)

### `raw.fx_rates_response`
| Column | Type | Notes |
|---|---|---|
| `id` | BIGSERIAL PK | Surrogate id |
| `source` | VARCHAR(20) | Default `'frankfurter'` |
| `payload` | JSONB | Full Frankfurter response |
| `ingested_at` | TIMESTAMPTZ | Load time (default `NOW()`) |

### `raw.crypto_prices_response`
| Column | Type | Notes |
|---|---|---|
| `id` | BIGSERIAL PK | Surrogate id |
| `source` | VARCHAR(20) | Default `'coingecko'` |
| `payload` | JSONB | Full CoinGecko markets array |
| `ingested_at` | TIMESTAMPTZ | Load time |

## `stg` — cleaned, typed, deduplicated

### `stg.fx_rates`  — PK `(rate_date, base_currency, quote_currency, source)`
| Column | Type | Notes |
|---|---|---|
| `rate_date` | DATE | Quote date from the API |
| `base_currency` | VARCHAR(10) | Always `USD` in this project |
| `quote_currency` | VARCHAR(10) | e.g. `EUR`, `JPY` |
| `rate` | NUMERIC(20,8) | Quote units per 1 base unit |
| `source` | VARCHAR(20) | `'frankfurter'` |
| `ingested_at` | TIMESTAMPTZ | Load time |

### `stg.crypto_prices`  — PK `(snapshot_date, coin_id, source)`
| Column | Type | Notes |
|---|---|---|
| `snapshot_date` | DATE | From `last_updated` |
| `coin_id` | VARCHAR(100) | CoinGecko id, e.g. `bitcoin` |
| `symbol` | VARCHAR(50) | Uppercased ticker, e.g. `BTC` |
| `name` | VARCHAR(200) | Display name |
| `price_usd` | NUMERIC(20,8) | Current price in USD |
| `market_cap_usd` | NUMERIC(20,2) | Nullable |
| `volume_24h_usd` | NUMERIC(20,2) | Nullable |
| `price_change_24h_pct` | NUMERIC(10,4) | Nullable |
| `source` | VARCHAR(20) | `'coingecko'` |
| `ingested_at` | TIMESTAMPTZ | Load time |

Rows with a `NULL` price are dropped during transform.

## `dim` — dimensions

### `dim.dim_date`  — PK `date_key`
| Column | Type | Notes |
|---|---|---|
| `date_key` | INTEGER PK | `YYYYMMDD`, e.g. `20260614` |
| `full_date` | DATE UNIQUE | Calendar date |
| `year` / `quarter` / `month` / `day` | INTEGER | Calendar parts |
| `day_of_week` | INTEGER | Monday=0 … Sunday=6 |
| `is_weekend` | BOOLEAN | `day_of_week >= 5` |

### `dim.dim_currency`  — PK `currency_key`
| Column | Type | Notes |
|---|---|---|
| `currency_key` | SERIAL PK | Surrogate id |
| `code` | VARCHAR(50) UNIQUE | `USD`, `EUR`, `BTC` … |
| `name` | VARCHAR(200) | Display name |
| `currency_type` | VARCHAR(10) | `'fiat'` or `'crypto'` (CHECK) |
| `symbol` | VARCHAR(10) | `$`, `€`, `₿` … (nullable) |

Currencies are pre-seeded; any code seen in staging but missing from the catalog
is auto-registered when marts are built.

## `fact` — facts

### `fact.fact_price`  — PK `(date_key, currency_key, source)`
| Column | Type | Notes |
|---|---|---|
| `date_key` | INTEGER FK → `dim_date` | |
| `currency_key` | INTEGER FK → `dim_currency` | |
| `source` | VARCHAR(20) | `'frankfurter'` or `'coingecko'` |
| `price_usd` | NUMERIC(20,8) | **USD value of one unit** (FX = `1/rate`; crypto = coin price) |
| `market_cap_usd` | NUMERIC(20,2) | Crypto only; `NULL` for FX |
| `volume_24h_usd` | NUMERIC(20,2) | Crypto only; `NULL` for FX |
| `price_change_24h_pct` | NUMERIC(10,4) | Crypto only; `NULL` for FX |
| `ingested_at` | TIMESTAMPTZ | Load time |

### `fact.mv_latest_prices` (materialized view)
Latest `price_usd` / `market_cap_usd` per `(currency, source)` via `DISTINCT ON`.
Refresh with `REFRESH MATERIALIZED VIEW fact.mv_latest_prices;`.

## Known limitations
- Different CoinGecko coins occasionally share a ticker. When mapping crypto to
  `dim_currency.code` (the uppercased symbol), the fact build keeps the row with
  the **largest market cap** per `(date, symbol, source)` via `DISTINCT ON`.
- Time-series analytics need multiple daily runs (or a backfill) to be meaningful.
