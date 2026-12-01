-- =====================================================================
-- Zomato Bangalore: cloud-kitchen market analysis (MySQL 8.0)
-- Prerequisite: run 01_schema.sql and 02_load_data.sql first.
-- Run all:  mysql -u root -p zomato < sql/03_analysis.sql
--      or:  python sql/run_sql.py
--
-- MySQL has no MEDIAN() / PERCENTILE_CONT(), so medians are computed with
-- window functions: number the rows inside each group, then average the
-- middle one (odd count) or middle two (even count).
-- =====================================================================

USE zomato;

-- ---------------------------------------------------------------------
-- Q1. Market KPIs
-- ---------------------------------------------------------------------
WITH ordered AS (
    SELECT cost_for_two,
           ROW_NUMBER() OVER (ORDER BY cost_for_two) AS rn,
           COUNT(*)     OVER ()                      AS cnt
    FROM restaurants
    WHERE cost_for_two IS NOT NULL
),
median_cost AS (
    SELECT AVG(cost_for_two) AS value
    FROM ordered
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
)
SELECT
    COUNT(*)                                                       AS outlets,
    COUNT(DISTINCT area)                                           AS neighbourhoods,
    COUNT(DISTINCT name)                                           AS brands,
    ROUND(AVG(rating), 2)                                          AS avg_rating,
    (SELECT value FROM median_cost)                                AS median_cost_for_two,
    ROUND(100 * AVG(online_order), 1)                              AS pct_online_order,
    ROUND(100 * AVG(book_table), 1)                                AS pct_table_booking,
    ROUND(100 * AVG(CASE WHEN rating IS NOT NULL THEN rating >= 4 END), 1) AS pct_rated_4_plus,
    SUM(votes)                                                     AS total_votes
FROM restaurants;

-- ---------------------------------------------------------------------
-- Q2. Top 10 areas by total demand, with demand per competitor
-- ---------------------------------------------------------------------
SELECT
    area,
    COUNT(*)                                 AS outlets,
    SUM(votes)                               AS total_votes,
    ROUND(SUM(votes) / COUNT(*))             AS votes_per_outlet,
    ROUND(AVG(rating), 2)                    AS avg_rating,
    RANK() OVER (ORDER BY SUM(votes) DESC)   AS demand_rank
FROM restaurants
GROUP BY area
HAVING COUNT(*) >= 50
ORDER BY total_votes DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- Q3. Price band vs rating
-- ---------------------------------------------------------------------
WITH rated AS (
    SELECT * FROM restaurants
    WHERE rating IS NOT NULL AND price_band IS NOT NULL
),
median_votes AS (
    SELECT price_band, AVG(votes) AS median_votes
    FROM (SELECT price_band, votes,
                 ROW_NUMBER() OVER (PARTITION BY price_band ORDER BY votes) AS rn,
                 COUNT(*)     OVER (PARTITION BY price_band)                AS cnt
          FROM rated) t
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY price_band
)
SELECT
    r.price_band,
    COUNT(*)                              AS outlets,
    ROUND(AVG(r.rating), 2)               AS avg_rating,
    ROUND(100 * AVG(r.rating >= 4), 1)    AS pct_4_plus,
    MAX(m.median_votes)                   AS median_votes
FROM rated r
JOIN median_votes m ON m.price_band = r.price_band
GROUP BY r.price_band
ORDER BY MIN(r.cost_for_two);

-- ---------------------------------------------------------------------
-- Q4. Online ordering effect, controlled for price band
--     (conditional aggregation = a pivot without PIVOT syntax)
-- ---------------------------------------------------------------------
WITH rated AS (
    SELECT * FROM restaurants
    WHERE rating IS NOT NULL AND price_band IS NOT NULL AND cost_for_two <= 2000
),
medians AS (
    SELECT price_band, online_order, AVG(votes) AS median_votes
    FROM (SELECT price_band, online_order, votes,
                 ROW_NUMBER() OVER (PARTITION BY price_band, online_order ORDER BY votes) AS rn,
                 COUNT(*)     OVER (PARTITION BY price_band, online_order)                AS cnt
          FROM rated) t
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY price_band, online_order
)
SELECT
    r.price_band,
    ROUND(AVG(CASE WHEN r.online_order = 1 THEN r.rating END), 2)  AS rating_online,
    ROUND(AVG(CASE WHEN r.online_order = 0 THEN r.rating END), 2)  AS rating_offline,
    (SELECT median_votes FROM medians m WHERE m.price_band = r.price_band AND m.online_order = 1) AS med_votes_online,
    (SELECT median_votes FROM medians m WHERE m.price_band = r.price_band AND m.online_order = 0) AS med_votes_offline
FROM rated r
GROUP BY r.price_band
ORDER BY MIN(r.cost_for_two);

-- ---------------------------------------------------------------------
-- Q5. Table booking: naive gap vs within-price-band gap
--     (shows why you must control for price before claiming an effect)
-- ---------------------------------------------------------------------
WITH by_band AS (
    SELECT price_band,
           AVG(CASE WHEN book_table = 1 THEN rating END)
         - AVG(CASE WHEN book_table = 0 THEN rating END) AS gap
    FROM restaurants
    WHERE rating IS NOT NULL AND price_band IS NOT NULL
    GROUP BY price_band
)
SELECT
    ROUND((SELECT AVG(CASE WHEN book_table = 1 THEN rating END)
                - AVG(CASE WHEN book_table = 0 THEN rating END)
           FROM restaurants WHERE rating IS NOT NULL), 2)  AS naive_gap,
    ROUND(AVG(gap), 2)                                     AS avg_within_band_gap
FROM by_band;

-- ---------------------------------------------------------------------
-- Q6. Chains vs independents
-- ---------------------------------------------------------------------
WITH rated AS (
    SELECT * FROM restaurants WHERE rating IS NOT NULL
),
medians AS (
    SELECT is_chain, AVG(votes) AS median_votes
    FROM (SELECT is_chain, votes,
                 ROW_NUMBER() OVER (PARTITION BY is_chain ORDER BY votes) AS rn,
                 COUNT(*)     OVER (PARTITION BY is_chain)                AS cnt
          FROM rated) t
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY is_chain
)
SELECT
    CASE WHEN r.is_chain = 1 THEN 'Chain (3+ outlets)' ELSE 'Independent' END AS segment,
    COUNT(*)                            AS outlets,
    ROUND(AVG(r.rating), 2)             AS avg_rating,
    MAX(m.median_votes)                 AS median_votes,
    ROUND(100 * AVG(r.online_order), 1) AS pct_online
FROM rated r
JOIN medians m ON m.is_chain = r.is_chain
GROUP BY r.is_chain;

-- ---------------------------------------------------------------------
-- Q7. Top 10 biggest chains in Bangalore
-- ---------------------------------------------------------------------
SELECT name, COUNT(*) AS outlets, ROUND(AVG(rating), 2) AS avg_rating, SUM(votes) AS total_votes
FROM restaurants
GROUP BY name
ORDER BY outlets DESC, total_votes DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- Q8. Cuisine demand vs supply in the delivery segment
--     (online ordering, cost for two <= 800)
-- ---------------------------------------------------------------------
WITH medians AS (
    SELECT cuisine, AVG(votes) AS median_votes
    FROM (SELECT cuisine, votes,
                 ROW_NUMBER() OVER (PARTITION BY cuisine ORDER BY votes) AS rn,
                 COUNT(*)     OVER (PARTITION BY cuisine)                AS cnt
          FROM delivery_cuisines) t
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY cuisine
)
SELECT
    d.cuisine,
    COUNT(*)                                                          AS outlets,
    MAX(m.median_votes)                                               AS median_votes,
    ROUND(AVG(d.rating), 2)                                           AS avg_rating,
    ROUND(100 * AVG(CASE WHEN d.rating IS NOT NULL THEN d.rating < 3.5 END), 1) AS pct_weak_rivals,
    ROUND(100 * AVG(d.is_chain), 1)                                   AS pct_chain
FROM delivery_cuisines d
JOIN medians m ON m.cuisine = d.cuisine
GROUP BY d.cuisine
HAVING COUNT(*) >= 40
ORDER BY median_votes DESC
LIMIT 15;

-- ---------------------------------------------------------------------
-- Q9. Area opportunity score (delivery segment)
--     40% demand per competitor + 30% market size + 30% weak competition,
--     each converted to a 0-1 percentile rank with PERCENT_RANK().
-- ---------------------------------------------------------------------
WITH medians AS (
    SELECT area, AVG(votes) AS median_votes
    FROM (SELECT area, votes,
                 ROW_NUMBER() OVER (PARTITION BY area ORDER BY votes) AS rn,
                 COUNT(*)     OVER (PARTITION BY area)                AS cnt
          FROM delivery_segment) t
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY area
),
area_stats AS (
    SELECT
        d.area,
        COUNT(*)                                                     AS outlets,
        SUM(d.votes)                                                 AS total_votes,
        MAX(m.median_votes)                                          AS median_votes,
        AVG(CASE WHEN d.rating IS NOT NULL THEN (d.rating < 3.5) * 100 END) AS weak_pct
    FROM delivery_segment d
    JOIN medians m ON m.area = d.area
    GROUP BY d.area
    HAVING COUNT(*) >= 40
),
ranked AS (
    SELECT *,
        PERCENT_RANK() OVER (ORDER BY median_votes) AS pr_demand,
        PERCENT_RANK() OVER (ORDER BY total_votes)  AS pr_size,
        PERCENT_RANK() OVER (ORDER BY weak_pct)     AS pr_weak
    FROM area_stats
)
SELECT
    area, outlets, total_votes, median_votes,
    ROUND(weak_pct, 1)                                                AS pct_weak_rivals,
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
-- LQ = (n / area_outlets) / (city_n / city_outlets), written as ONE division
-- because MySQL keeps only 4 decimals per division (div_precision_increment).
WITH city AS (
    SELECT cuisine,
           COUNT(*)                                AS city_n,
           (SELECT COUNT(*) FROM delivery_segment) AS city_outlets
    FROM delivery_cuisines
    GROUP BY cuisine
),
area_size AS (
    SELECT area, COUNT(*) AS area_outlets
    FROM delivery_segment
    WHERE area IN ('Marathahalli', 'Brookefield', 'Indiranagar', 'Jeevan Bhima Nagar')
    GROUP BY area
),
area_cuisine AS (
    SELECT area, cuisine, COUNT(*) AS n
    FROM delivery_cuisines
    GROUP BY area, cuisine
)
SELECT
    a.area,
    c.cuisine,
    ROUND(COALESCE(ac.n, 0) * c.city_outlets / (a.area_outlets * c.city_n), 2) AS location_quotient
FROM area_size a
CROSS JOIN city c
LEFT JOIN area_cuisine ac ON ac.area = a.area AND ac.cuisine = c.cuisine
WHERE c.cuisine IN ('Asian', 'American', 'Salad', 'Mughlai', 'Seafood', 'North Indian', 'Chinese')
ORDER BY a.area, location_quotient;
