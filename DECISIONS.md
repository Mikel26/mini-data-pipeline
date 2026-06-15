# Architecture Decision Records

Each ADR follows: **Context → Decision → Consequences**.

## ADR-001 — Three-layer warehouse (raw / staging / marts)

**Context.** We could load API data straight into analytics tables.
**Decision.** Keep three layers: `raw` (JSONB), `stg` (typed), `dim`/`fact` (marts).
**Consequences.** Costs extra storage, but gives a replayable audit trail and a
clean separation between ingestion and modeling. Transforms can be fixed and
re-run from `raw` without re-calling the APIs.

## ADR-002 — SQLAlchemy Core over the ORM

**Context.** SQLAlchemy offers both an ORM and a Core/expression layer.
**Decision.** Use **Core** with explicit SQL (`text()` / `exec_driver_sql`).
**Consequences.** Closer to the SQL a data engineer actually writes, no mapping
boilerplate, and full control over UPSERTs and window queries. An ORM would help
if this grew into a transactional app with rich object graphs — it doesn't here.

## ADR-003 — JSONB raw layer

**Context.** APIs change shape; we want to never lose the original response.
**Decision.** Store the complete payload as `JSONB` with an ingest timestamp.
**Consequences.** Cheap insurance and auditability for a small storage cost.
We can reprocess history or debug a bad transform from the exact bytes received.

## ADR-004 — Star schema over snowflake

**Context.** Dimensions could be normalized further (e.g., currency → country).
**Decision.** Use a simple **star schema** (two dims, one fact).
**Consequences.** Fewer joins, easier-to-read analytics queries, ideal for this
data volume. Snowflaking would add normalization we don't need at portfolio scale.

## ADR-005 — pandas for transformation

**Context.** Options included pandas, Polars, or PySpark.
**Decision.** Use **pandas** for the transform layer.
**Consequences.** Perfect for small/medium batch volumes and instantly familiar
to reviewers. If snapshots grew to tens of millions of rows we'd move to Polars
(single node) or Spark (distributed) — documented as a future step.

## ADR-006 — Frankfurter + CoinGecko as sources

**Context.** We need real, interesting data without API-key friction.
**Decision.** Use the free, keyless Frankfurter (FX) and CoinGecko (crypto) APIs.
**Consequences.** Anyone can clone and run the project with zero secrets. The
trade-off is public rate limits, mitigated by exponential-backoff retries
(tenacity) and a once-daily ingestion cadence.

## ADR-007 — `price_usd` normalised to USD-per-unit

**Context.** FX and crypto prices live in one fact table but have different native
conventions (Frankfurter gives *quote units per 1 USD*; CoinGecko gives *USD per coin*).
**Decision.** Store a single, consistent metric: the **USD value of one unit** of
the currency — crypto uses the coin price directly, FX uses `1 / rate`.
**Consequences.** One comparable measure across all currencies, so cross-asset
queries are trivial. The original FX rate is always recoverable as `1 / price_usd`,
and the exact source payload remains in `raw`.
