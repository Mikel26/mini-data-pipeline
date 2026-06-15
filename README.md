# 🐘 Mini Data Pipeline

> Production-style ETL pipeline ingesting financial data (FX + crypto) into
> PostgreSQL with dimensional modeling. Built with Python, pandas, SQLAlchemy
> Core, and Docker — designed to be cloned and run in two minutes.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-316192?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Ruff](https://img.shields.io/badge/lint-ruff-261230?logo=ruff&logoColor=white)
![mypy](https://img.shields.io/badge/types-mypy%20strict-2a6db2)
![License](https://img.shields.io/badge/license-MIT-green)

## ⚡ Quick start

```bash
git clone https://github.com/Mikel26/mini-data-pipeline.git
cd mini-data-pipeline
cp .env.example .env

make up         # start Postgres, run migrations, seed dimensions
make run        # extract → transform → load (one daily snapshot)
make analytics  # run the analytics showcase
```

Requirements: **Docker + Docker Compose**, [**uv**](https://docs.astral.sh/uv/),
and **make**. `uv` provisions Python 3.12 and all dependencies automatically.

> **Services & ports.** `make up` starts **PostgreSQL** only (`5432`). pgAdmin is
> optional — start it with `make pgadmin` (`5050`). If a port is busy, override
> `POSTGRES_PORT` / `PGADMIN_PORT` in `.env`.

## 📐 Architecture

```
Frankfurter API ─┐
                 ├─► EXTRACT ─► raw.*  (JSONB, append-only)
CoinGecko API  ──┘                │
                                  ▼  TRANSFORM (pandas)
                            stg.*  (typed, deduped, UPSERT)
                                  │
                                  ▼  BUILD MARTS
                       dim.* + fact.*  (star schema)
                                  │
                                  ▼
                           Analytics queries
```

A three-layer warehouse keeps the full audit trail in `raw`, clean typed data in
`stg`, and an analytics-ready star schema in `dim`/`fact`. Every layer is
**idempotent** — re-running the pipeline never duplicates rows. See
[ARCHITECTURE.md](ARCHITECTURE.md) for diagrams and [DECISIONS.md](DECISIONS.md)
for the design rationale (ADRs).

## 🧱 Tech stack

| Concern | Choice |
|---|---|
| Language | Python 3.12 (full type hints, `mypy --strict`) |
| Transform | pandas 2.x |
| Database access | SQLAlchemy 2.x **Core** (no ORM) + psycopg 3 |
| HTTP | httpx + tenacity (retry/backoff) |
| Database | PostgreSQL 16 (JSONB raw layer + star schema marts) |
| Config | pydantic-settings |
| Logging | structlog (structured logs) |
| Tooling | uv · ruff · mypy · pytest · pre-commit · Docker Compose |

## 🗂️ Data sources

| Source | Endpoint | Data | Auth |
|---|---|---|---|
| [Frankfurter](https://www.frankfurter.app/) | `api.frankfurter.app/latest` | FX rates, 30+ fiat currencies | none |
| [CoinGecko](https://www.coingecko.com/api) | `api.coingecko.com/api/v3/coins/markets` | Top 100 cryptos by market cap | none |

Both are free, keyless public APIs — no secrets required to run the demo.

## 📊 Sample analytics

Ten queries showcase window functions, statistical aggregates, a materialized
view, gap detection and a pivot — see
[docs/analytics_queries.md](docs/analytics_queries.md). A few highlights:

- Top movers (24h) and crypto **market-cap concentration**
- **USD strength index** (equal-weighted basket, `FIRST_VALUE` window)
- Bitcoin **rolling 7-day average** (windowed frame)
- **BTC↔ETH correlation** (`CORR`)
- **Materialized view** of latest prices (`DISTINCT ON`)

## 🏗️ Project structure

```
mini-data-pipeline/
├── pipeline/
│   ├── config.py            # pydantic-settings
│   ├── main.py              # orchestration entrypoint
│   ├── extract/             # Frankfurter + CoinGecko clients (httpx + retry)
│   ├── transform/           # raw → tidy pandas DataFrames
│   ├── load/                # raw (JSONB) · staging (UPSERT) · marts (star schema)
│   ├── db/                  # engine, migration runner, SQL migrations
│   └── utils/               # structured logging + retry decorator
├── scripts/                 # idempotent dim_date / dim_currency seeders
├── tests/                   # unit (mocked HTTP + fixtures) + integration (testcontainers)
├── docs/                    # analytics queries + data dictionary
├── docker-compose.yml       # Postgres 16 + pgAdmin
├── Dockerfile               # optional containerized pipeline run
├── Makefile                 # up / run / analytics / test / lint
└── pyproject.toml           # deps + ruff + mypy + pytest config
```

## 🧪 Quality

```bash
make lint   # ruff check + ruff format --check + mypy --strict
make test   # pytest (unit + integration)
```

- **Unit tests** mock the APIs (`pytest-httpx`) and run transforms against JSON
  fixtures — no network, no database.
- **Integration test** spins up an ephemeral PostgreSQL with `testcontainers`
  and asserts the full pipeline is **idempotent** (run twice, identical facts).
  Requires Docker; run it with `pytest -m integration`.

## 🛣️ Roadmap

- [ ] Prefect orchestration + daily schedule (Phase 9)
- [ ] Historical FX backfill (Frankfurter supports date ranges)
- [ ] dbt re-implementation of the staging→marts layer as a comparison
- [ ] Streamlit dashboard over `fact.fact_price`

## 📄 License

MIT — see [LICENSE](LICENSE).
