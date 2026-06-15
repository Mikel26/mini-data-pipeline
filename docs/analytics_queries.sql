-- =====================================================================
-- mini-data-pipeline :: analytics showcase
-- Run with:  make analytics   (psql -f docs/analytics_queries.sql)
-- Reminder: price_usd = USD value of ONE unit of the currency.
--           For FX that is 1/rate; for crypto it is the coin price.
-- Time-series queries (4,5,6,7,9) get richer as you accumulate daily runs.
-- =====================================================================

\echo '== Q1. Top 10 cryptos by 24h change (latest snapshot) =='
SELECT c.code, c.name,
       ROUND(f.price_usd, 2)            AS price_usd,
       ROUND(f.price_change_24h_pct, 2) AS change_24h_pct
FROM fact.fact_price f
JOIN dim.dim_currency c ON c.currency_key = f.currency_key
WHERE f.source = 'coingecko'
  AND f.price_change_24h_pct IS NOT NULL
  AND f.date_key = (SELECT MAX(date_key) FROM fact.fact_price WHERE source = 'coingecko')
ORDER BY f.price_change_24h_pct DESC
LIMIT 10;

\echo '== Q2. USD strength index (equal-weighted basket, indexed to 100 at base date) =='
WITH rates AS (
    SELECT d.full_date, c.code, (1.0 / f.price_usd) AS rate
    FROM fact.fact_price f
    JOIN dim.dim_currency c ON c.currency_key = f.currency_key
    JOIN dim.dim_date d ON d.date_key = f.date_key
    WHERE f.source = 'frankfurter'
      AND c.code IN ('EUR', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD')
),
indexed AS (
    SELECT full_date, code,
           rate / FIRST_VALUE(rate) OVER (PARTITION BY code ORDER BY full_date) AS norm
    FROM rates
)
SELECT full_date,
       ROUND(100.0 * AVG(norm), 2) AS usd_strength_index
FROM indexed
GROUP BY full_date
ORDER BY full_date;

\echo '== Q3. Crypto market-cap concentration (top 10 share of total) =='
WITH mc AS (
    SELECT f.market_cap_usd,
           ROW_NUMBER() OVER (ORDER BY f.market_cap_usd DESC NULLS LAST) AS rn,
           SUM(f.market_cap_usd) OVER () AS total_mc
    FROM fact.fact_price f
    WHERE f.source = 'coingecko'
      AND f.market_cap_usd IS NOT NULL
      AND f.date_key = (SELECT MAX(date_key) FROM fact.fact_price WHERE source = 'coingecko')
)
SELECT ROUND(100.0 * SUM(market_cap_usd) FILTER (WHERE rn <= 10) / MAX(total_mc), 2)
           AS top10_concentration_pct,
       ROUND(MAX(total_mc) / 1e9, 2) AS total_market_cap_busd
FROM mc;

\echo '== Q4. FX volatility ranking (stddev of rate, last 7 days, window aggregate) =='
SELECT DISTINCT c.code, c.name,
       COUNT(*)        OVER (PARTITION BY c.currency_key) AS n_days,
       ROUND(STDDEV_SAMP(1.0 / f.price_usd)
             OVER (PARTITION BY c.currency_key), 6)       AS rate_stddev_7d
FROM fact.fact_price f
JOIN dim.dim_currency c ON c.currency_key = f.currency_key
JOIN dim.dim_date d ON d.date_key = f.date_key
WHERE f.source = 'frankfurter'
  AND d.full_date >= CURRENT_DATE - 7
ORDER BY rate_stddev_7d DESC NULLS LAST
LIMIT 15;

\echo '== Q5. Bitcoin rolling 7-day average price (window frame) =='
SELECT d.full_date,
       ROUND(f.price_usd, 2) AS btc_price_usd,
       ROUND(AVG(f.price_usd) OVER (
             ORDER BY d.full_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2)
           AS rolling_7d_avg
FROM fact.fact_price f
JOIN dim.dim_currency c ON c.currency_key = f.currency_key
JOIN dim.dim_date d ON d.date_key = f.date_key
WHERE c.code = 'BTC' AND f.source = 'coingecko'
ORDER BY d.full_date;

\echo '== Q6. BTC vs ETH price correlation (CORR aggregate over paired series) =='
WITH paired AS (
    SELECT d.full_date,
           MAX(f.price_usd) FILTER (WHERE c.code = 'BTC') AS btc,
           MAX(f.price_usd) FILTER (WHERE c.code = 'ETH') AS eth
    FROM fact.fact_price f
    JOIN dim.dim_currency c ON c.currency_key = f.currency_key
    JOIN dim.dim_date d ON d.date_key = f.date_key
    WHERE f.source = 'coingecko' AND c.code IN ('BTC', 'ETH')
    GROUP BY d.full_date
)
SELECT COUNT(*) FILTER (WHERE btc IS NOT NULL AND eth IS NOT NULL) AS n_days,
       ROUND(CORR(btc, eth)::numeric, 4)                          AS btc_eth_correlation
FROM paired;

\echo '== Q7. Most stable currencies (lowest coefficient of variation) =='
SELECT c.code, c.name, c.currency_type,
       COUNT(*) AS n_days,
       ROUND((STDDEV_SAMP(f.price_usd) / NULLIF(AVG(f.price_usd), 0))::numeric, 6)
           AS coeff_variation
FROM fact.fact_price f
JOIN dim.dim_currency c ON c.currency_key = f.currency_key
GROUP BY c.code, c.name, c.currency_type
HAVING COUNT(*) > 1
ORDER BY coeff_variation ASC NULLS LAST
LIMIT 15;

\echo '== Q8. Materialized view: latest price per currency/source =='
DROP MATERIALIZED VIEW IF EXISTS fact.mv_latest_prices;
CREATE MATERIALIZED VIEW fact.mv_latest_prices AS
SELECT DISTINCT ON (f.currency_key, f.source)
       c.code, c.name, c.currency_type, f.source,
       d.full_date AS price_date,
       f.price_usd, f.market_cap_usd
FROM fact.fact_price f
JOIN dim.dim_currency c ON c.currency_key = f.currency_key
JOIN dim.dim_date d ON d.date_key = f.date_key
ORDER BY f.currency_key, f.source, d.full_date DESC;

SELECT code, name, source, price_date, ROUND(price_usd, 2) AS price_usd
FROM fact.mv_latest_prices
ORDER BY market_cap_usd DESC NULLS LAST
LIMIT 20;

\echo '== Q9. Time-series gap detection (LAG window) =='
WITH series AS (
    SELECT c.code, d.full_date,
           d.full_date - LAG(d.full_date)
               OVER (PARTITION BY f.currency_key ORDER BY d.full_date) AS gap_days
    FROM fact.fact_price f
    JOIN dim.dim_currency c ON c.currency_key = f.currency_key
    JOIN dim.dim_date d ON d.date_key = f.date_key
    WHERE f.source = 'coingecko'
)
SELECT code, full_date AS gap_end, gap_days
FROM series
WHERE gap_days > 1
ORDER BY gap_days DESC, code
LIMIT 50;

\echo '== Q10. Pivot: price matrix by currency x date (conditional aggregation) =='
SELECT d.full_date,
       ROUND(MAX(f.price_usd) FILTER (WHERE c.code = 'BTC'), 2) AS btc,
       ROUND(MAX(f.price_usd) FILTER (WHERE c.code = 'ETH'), 2) AS eth,
       ROUND(MAX(f.price_usd) FILTER (WHERE c.code = 'SOL'), 2) AS sol,
       ROUND(MAX(f.price_usd) FILTER (WHERE c.code = 'EUR'), 6) AS eur,
       ROUND(MAX(f.price_usd) FILTER (WHERE c.code = 'GBP'), 6) AS gbp
FROM fact.fact_price f
JOIN dim.dim_currency c ON c.currency_key = f.currency_key
JOIN dim.dim_date d ON d.date_key = f.date_key
WHERE c.code IN ('BTC', 'ETH', 'SOL', 'EUR', 'GBP')
GROUP BY d.full_date
ORDER BY d.full_date DESC
LIMIT 30;
