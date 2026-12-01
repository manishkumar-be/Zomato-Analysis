-- =====================================================================
-- Zomato Bangalore analysis: MySQL 8.0 schema
-- Run first:  mysql -u root -p < sql/01_schema.sql
-- =====================================================================

DROP DATABASE IF EXISTS zomato;
CREATE DATABASE zomato CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_cs;  -- case- and accent-sensitive, so "Cafe" and "Café" stay distinct (matches the Python analysis)
USE zomato;

-- One row per unique restaurant outlet (from data/zomato_clean.csv)
CREATE TABLE restaurants (
    outlet_id          INT            NOT NULL PRIMARY KEY,
    name               VARCHAR(100)   NOT NULL,
    area               VARCHAR(50)    NOT NULL,     -- neighbourhood (93 values)
    zone               VARCHAR(50),                 -- Zomato listing zone (30 values)
    address            VARCHAR(300),
    rest_type          VARCHAR(60),
    primary_rest_type  VARCHAR(30),
    cuisines           VARCHAR(150),
    primary_cuisine    VARCHAR(30),
    n_cuisines         TINYINT,
    cost_for_two       DECIMAL(7,1),                -- INR, NULL if unknown
    price_band         VARCHAR(25),
    rating             DECIMAL(2,1),                -- 1.0-5.0, NULL if not yet rated
    rating_band        VARCHAR(10),
    is_rated           TINYINT(1)     NOT NULL,     -- 1 = has a numeric rating
    is_new             TINYINT(1)     NOT NULL,
    votes              INT            NOT NULL,     -- demand proxy
    online_order       TINYINT(1)     NOT NULL,
    book_table         TINYINT(1)     NOT NULL,
    is_chain           TINYINT(1)     NOT NULL,     -- brand has 3+ outlets
    brand_outlets      SMALLINT,
    is_delivery_first  TINYINT(1)     NOT NULL,
    listing_types      VARCHAR(120),
    n_listings         TINYINT,
    dish_liked         VARCHAR(255),
    url                VARCHAR(600),
    INDEX idx_area (area),
    INDEX idx_segment (online_order, cost_for_two),
    INDEX idx_name (name)
);

-- One row per outlet x cuisine (from data/zomato_cuisines.csv)
CREATE TABLE cuisines (
    outlet_id     INT           NOT NULL,
    area          VARCHAR(50)   NOT NULL,
    cost_for_two  DECIMAL(7,1),
    rating        DECIMAL(2,1),
    votes         INT           NOT NULL,
    online_order  TINYINT(1)    NOT NULL,
    cuisine       VARCHAR(40)   NOT NULL,
    PRIMARY KEY (outlet_id, cuisine),
    INDEX idx_cuisine (cuisine),
    INDEX idx_area (area),
    CONSTRAINT fk_cuisine_outlet FOREIGN KEY (outlet_id) REFERENCES restaurants (outlet_id)
);

-- The client's segment: delivery restaurants, cost for two up to Rs 800
CREATE VIEW delivery_segment AS
SELECT * FROM restaurants
WHERE online_order = 1 AND cost_for_two <= 800;

CREATE VIEW delivery_cuisines AS
SELECT c.*, r.is_chain
FROM cuisines c
JOIN restaurants r ON r.outlet_id = c.outlet_id
WHERE c.online_order = 1 AND c.cost_for_two <= 800;
