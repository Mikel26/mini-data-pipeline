# Architecture

## Data flow

```mermaid
flowchart TD
    F["Frankfurter API<br/>(FX rates)"] -->|extract| RAW
    C["CoinGecko API<br/>(crypto markets)"] -->|extract| RAW
    RAW["raw.*<br/>JSONB, append-only"] -->|pandas transform| STG
    STG["stg.*<br/>typed, deduped, UPSERT"] -->|build marts| MARTS
    MARTS["dim.* + fact.*<br/>star schema"] --> Q["Analytics queries"]
```

## Three-layer warehouse

| Layer | Schema | Purpose | Idempotency strategy |
|---|---|---|---|
| Raw | `raw` | Exact API payload as JSONB + ingest timestamp | Append-only (full history) |
| Staging | `stg` | Parsed, typed, deduplicated | `UPSERT` on natural key |
| Marts | `dim` + `fact` | Dimensional model for analytics | `UPSERT` on the fact grain |

Separating raw from cleaned data preserves an audit trail: if a transform is
ever wrong, the raw JSONB can be re-processed without re-hitting the APIs.

## Star schema

```mermaid
erDiagram
    dim_date    ||--o{ fact_price : "date_key"
    dim_currency||--o{ fact_price : "currency_key"

    dim_date {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        int day
        int day_of_week
        bool is_weekend
    }
    dim_currency {
        serial currency_key PK
        varchar code UK
        varchar name
        varchar currency_type
        varchar symbol
    }
    fact_price {
        int date_key FK
        int currency_key FK
        varchar source
        numeric price_usd
        numeric market_cap_usd
        numeric volume_24h_usd
        numeric price_change_24h_pct
        timestamptz ingested_at
    }
```

The fact grain is **(date_key, currency_key, source)**. FX and crypto prices
share one fact table; FX-only columns (`market_cap_usd`, etc.) are `NULL` for
fiat rows. `price_usd` is normalised to the **USD value of one unit** of the
currency (crypto = coin price; FX = `1 / rate`).

## Idempotency

- **raw** is append-only — every run keeps a new JSONB snapshot for history.
- **staging** uses `INSERT … ON CONFLICT (natural key) DO UPDATE`.
- **marts** uses `INSERT … ON CONFLICT (date_key, currency_key, source) DO UPDATE`,
  and registers any unseen currency before loading facts.

Running the pipeline twice for the same day updates rows in place instead of
duplicating them — verified by the integration test.

## Pipeline orchestration

`pipeline/main.py` runs the flow end to end:

```
extract → load raw → transform → load staging → build marts
```

Each step emits structured logs (structlog), so a run is fully traceable.
```
