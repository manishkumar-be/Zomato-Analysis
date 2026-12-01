-- =====================================================================
-- Load the cleaned CSVs into MySQL
-- Run from the PROJECT ROOT (paths are relative to where you start mysql):
--   mysql --local-infile=1 -u root -p zomato < sql/02_load_data.sql
-- The server must allow it once:  SET GLOBAL local_infile = 1;
-- MySQL Workbench: Edit connection > Advanced > Others: OPT_LOCAL_INFILE=1,
--   and replace the relative paths below with absolute ones.
-- =====================================================================

USE zomato;

-- Booleans arrive as 'True'/'False', missing numbers as empty strings:
-- read into @variables and convert.
LOAD DATA LOCAL INFILE 'data/zomato_clean.csv'
INTO TABLE restaurants
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(outlet_id, name, area, @zone, @address, rest_type, primary_rest_type, cuisines, primary_cuisine,
 n_cuisines, @cost, @price_band, @rating, @rating_band, @is_rated, @is_new, votes, @online,
 @book, @chain, brand_outlets, @delivery_first, listing_types, n_listings, @dish, url)
SET zone              = NULLIF(@zone, ''),
    address           = NULLIF(@address, ''),
    cost_for_two      = NULLIF(@cost, ''),
    price_band        = NULLIF(@price_band, ''),
    rating            = NULLIF(@rating, ''),
    rating_band       = NULLIF(@rating_band, ''),
    is_rated          = (@is_rated = 'True'),
    is_new            = (@is_new = 'True'),
    online_order      = (@online = 'True'),
    book_table        = (@book = 'True'),
    is_chain          = (@chain = 'True'),
    is_delivery_first = (@delivery_first = 'True'),
    dish_liked        = NULLIF(@dish, '');

LOAD DATA LOCAL INFILE 'data/zomato_cuisines.csv'
INTO TABLE cuisines
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY ''
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(outlet_id, area, @cost, @rating, votes, @online, cuisine)
SET cost_for_two = NULLIF(@cost, ''),
    rating       = NULLIF(@rating, ''),
    online_order = (@online = 'True');

-- Sanity check: expect 12440 and 28709
SELECT (SELECT COUNT(*) FROM restaurants) AS restaurants_loaded,
       (SELECT COUNT(*) FROM cuisines)    AS cuisine_rows_loaded;
