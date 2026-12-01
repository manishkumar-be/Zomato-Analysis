-- =====================================================================
-- Zomato Bangalore: cloud-kitchen market analysis (SQL)
-- Dialect: DuckDB (also runs on PostgreSQL with minor changes, see notes)
-- Tables:   restaurants  -> data/zomato_clean.csv     (1 row per outlet)
--           cuisines     -> data/zomato_cuisines.csv  (1 row per outlet x cuisine)
-- Run:      python sql/run_sql.py        (prints every query result)
-- =====================================================================

-- ---------------------------------------------------------------------
-- Q0. Setup (DuckDB). In PostgreSQL use CREATE TABLE + \copy instead.
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE restaurants AS
SELECT * FROM read_csv('data/zomato_clean.csv', header = true, sample_size = -1);

CREATE OR REPLACE TABLE cuisines AS
SELECT c.*, r.is_chain
FROM read_csv('data/zomato_cuisines.csv', header = true, sample_size = -1) c
JOIN restaurants r USING (outlet_id);

-- ---------------------------------------------------------------------
-- Q1. Market KPIs
-- ---------------------------------------------------------------------
SELECT
    COUNT(*)                                                    AS outlets,
    COUNT(DISTINCT area)                                        AS neighbourhoods,
    COUNT(DISTINCT name)                                        AS brands,
    ROUND(AVG(rating), 2)                                       AS avg_rating,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY cost_for_two)   AS median_cost_for_two,
    ROUND(100.0 * AVG(CASE WHEN online_order THEN 1 ELSE 0 END), 1) AS pct_online_order,
    ROUND(100.0 * AVG(CASE WHEN book_table   THEN 1 ELSE 0 END), 1) AS pct_table_booking,
    ROUND(100.0 * AVG(CASE WHEN rating >= 4 THEN 1 ELSE 0 END)
          FILTER (WHERE rating IS NOT NULL), 1)                 AS pct_rated_4_plus,
    SUM(votes)                                                  AS total_votes
FROM restaurants;

-- ---------------------------------------------------------------------
-- Q2. Top 10 areas by total demand, with demand per competitor
-- ---------------------------------------------------------------------
SELECT
    area,
    COUNT(*)                                   AS outlets,
    SUM(votes)                                 AS total_votes,
    ROUND(SUM(votes) * 1.0 / COUNT(*))         AS votes_per_outlet,
    ROUND(AVG(rating), 2)                      AS avg_rating,
    RANK() OVER (ORDER BY SUM(votes) DESC)     AS demand_rank
FROM restaurants
GROUP BY area
HAVING COUNT(*) >= 50
ORDER BY total_votes DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- Q3. Price band vs rating
-- ---------------------------------------------------------------------
SELECT
    price_band,
    COUNT(*)                                                         AS outlets,
    ROUND(AVG(rating), 2)                                            AS avg_rating,
    ROUND(100.0 * AVG(CASE WHEN rating >= 4 THEN 1 ELSE 0 END), 1)   AS pct_4_plus,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY votes)               AS median_votes
FROM restaurants
WHERE rating IS NOT NULL AND price_band IS NOT NULL
GROUP BY price_band
ORDER BY MIN(cost_for_two);

-- ---------------------------------------------------------------------
-- Q4. Online ordering effect, controlled for price band
--     (conditional aggregation = pivot without PIVOT syntax)
-- ---------------------------------------------------------------------
SELECT
    price_band,
    ROUND(AVG(CASE WHEN online_order     THEN rating END), 2)  AS rating_online,
    ROUND(AVG(CASE WHEN NOT online_order THEN rating END), 2)  AS rating_offline,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY votes) FILTER (WHERE online_order)     AS med_votes_online,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY votes) FILTER (WHERE NOT online_order) AS med_votes_offline
FROM restaurants
WHERE rating IS NOT NULL AND price_band IS NOT NULL AND cost_for_two <= 2000
GROUP BY price_band
ORDER BY MIN(cost_for_two);

-- ---------------------------------------------------------------------
-- Q5. Table booking: naive gap vs within-price-band gap
-- ---------------------------------------------------------------------
WITH by_band AS (
    SELECT price_band,
           AVG(CASE WHEN book_table     THEN rating END)
         - AVG(CASE WHEN NOT book_table THEN rating END) AS gap
    FROM restaurants
    WHERE rating IS NOT NULL AND price_band IS NOT NULL
    GROUP BY price_band
)
SELECT
    ROUND((SELECT AVG(CASE WHEN book_table THEN rating END) - AVG(CASE WHEN NOT book_table THEN rating END)
           FROM restaurants WHERE rating IS NOT NULL), 2)   AS naive_gap,
    ROUND(AVG(gap), 2)                                      AS avg_within_band_gap
FROM by_band;

-- ---------------------------------------------------------------------
-- Q6. Chains vs independents
-- ---------------------------------------------------------------------
SELECT
    CASE WHEN is_chain THEN 'Chain (3+ outlets)' ELSE 'Independent' END AS segment,
    COUNT(*)                                             AS outlets,
    ROUND(AVG(rating), 2)                                AS avg_rating,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY votes)   AS median_votes,
    ROUND(100.0 * AVG(CASE WHEN online_order THEN 1 ELSE 0 END), 1) AS pct_online
FROM restaurants
WHERE rating IS NOT NULL
GROUP BY 1;

-- ---------------------------------------------------------------------
-- Q7. Top 10 biggest chains in Bangalore
-- ---------------------------------------------------------------------
SELECT name, COUNT(*) AS outlets, ROUND(AVG(rating), 2) AS avg_rating, SUM(votes) AS total_votes
FROM restaurants
GROUP BY name
ORDER BY outlets DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- Q8. Cuisine demand vs supply in the delivery segment
--     (online ordering, cost for two <= 800)
-- ---------------------------------------------------------------------
SELECT
    cuisine,
    COUNT(*)                                                          AS outlets,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY votes)                AS median_votes,
    ROUND(AVG(rating), 2)                                             AS avg_rating,
    ROUND(100.0 * AVG(CASE WHEN rating < 3.5 THEN 1 ELSE 0 END)
          FILTER (WHERE rating IS NOT NULL), 1)                       AS pct_weak_rivals,
    ROUND(100.0 * AVG(CASE WHEN is_chain THEN 1 ELSE 0 END), 1)       AS pct_chain
FROM cuisines
WHERE online_order AND cost_for_two <= 800
GROUP BY cuisine
HAVING COUNT(*) >= 40
ORDER BY median_votes DESC
LIMIT 15;

-- ---------------------------------------------------------------------
-- Q9. Area opportunity score (delivery segment)
--     40% demand per competitor + 30% market size + 30% weak competition,
--     each converted to a 0-1 percentile rank.
-- ---------------------------------------------------------------------
WITH seg AS (
    SELECT * FROM restaurants WHERE online_order AND cost_for_two <= 800
),
area_stats AS (
    SELECT
        area,
        COUNT(*)                                             AS outlets,
        SUM(votes)                                           AS total_votes,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY votes)   AS median_votes,
        AVG(CASE WHEN rating < 3.5 THEN 1.0 ELSE 0 END)
            FILTER (WHERE rating IS NOT NULL)                AS weak_share
    FROM seg
    GROUP BY area
    HAVING COUNT(*) >= 40
),
ranked AS (
    SELECT *,
        PERCENT_RANK() OVER (ORDER BY median_votes) AS pr_demand,
        PERCENT_RANK() OVER (ORDER BY total_votes)  AS pr_size,
        PERCENT_RANK() OVER (ORDER BY weak_share)   AS pr_weak
    FROM area_stats
)
SELECT
    area, outlets, total_votes, median_votes,
    ROUND(100 * weak_share, 1)                                       AS pct_weak_rivals,
    ROUND(100 * (0.4 * pr_demand + 0.3 * pr_size + 0.3 * pr_weak), 1) AS opportunity_score
FROM ranked
ORDER BY opportunity_score DESC
LIMIT 10;
-- Note: PERCENT_RANK (SQL) and pandas rank(pct=True) scale slightly differently,
-- so scores differ by a few points from the notebook; the top areas are the same.

-- ---------------------------------------------------------------------
-- Q10. Location quotient: cuisine share in an area vs city share
--      (LQ < 1 = under-supplied in that area)
-- ---------------------------------------------------------------------
WITH seg AS (
    SELECT * FROM cuisines WHERE online_order AND cost_for_two <= 800
),
city AS (
    SELECT cuisine,
           COUNT(*) * 1.0 / (SELECT COUNT(DISTINCT outlet_id) FROM seg) AS city_share
    FROM seg GROUP BY cuisine
),
local_ AS (
    SELECT area, cuisine,
           COUNT(*) * 1.0 / MAX(area_outlets) AS area_share
    FROM (SELECT *, COUNT(DISTINCT outlet_id) OVER (PARTITION BY area) AS area_outlets FROM seg) t
    GROUP BY area, cuisine
)
SELECT a.area, c.cuisine,
       ROUND(COALESCE(l.area_share, 0) / c.city_share, 2) AS location_quotient
FROM (SELECT DISTINCT area FROM seg
      WHERE area IN ('Marathahalli', 'Brookefield', 'Indiranagar', 'Jeevan Bhima Nagar')) a
CROSS JOIN city c
LEFT JOIN local_ l ON l.area = a.area AND l.cuisine = c.cuisine
WHERE c.cuisine IN ('Asian', 'American', 'Salad', 'Mughlai', 'Seafood', 'North Indian', 'Chinese')
ORDER BY a.area, location_quotient;
