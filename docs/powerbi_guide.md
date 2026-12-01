# Build the dashboard in Power BI (≈1–2 hours)

Recruiters in India often ask for Power BI. This guide rebuilds the analysis as a 3-page report from the
cleaned files. Take screenshots of the finished report for your GitHub README and LinkedIn.

## 1. Load the data
1. **Option A, from MySQL (recommended, since it shows a database skill):** **Get Data → MySQL database**, server `localhost`, database `zomato`, and select the `restaurants` and `cuisines` tables (plus the `delivery_segment` view if you like). You may need to install the MySQL Connector/NET once. In MySQL the yes/no columns are stored as `0`/`1`, so in the DAX below write `= 1` instead of `= TRUE ()`.
   **Option B, from the CSVs:** **Get Data → Text/CSV**, then load `data/zomato_clean.csv` (table name `Restaurants`) and `data/zomato_cuisines.csv` (`Cuisines`).
2. In Power Query, check the types: `rating`, `cost_for_two` and `votes` = Decimal/Whole number; `online_order`, `book_table`, `is_chain` and `is_rated` = True/False.
3. **Model view:** relate `Restaurants[outlet_id]` 1 → * `Cuisines[outlet_id]` (single direction).
4. Sort `price_band` by `cost_for_two`: add a column `Price Order = SWITCH([price_band], "Budget (<=300)",1, "Value (301-600)",2, "Mid (601-1000)",3, "Premium (1001-2000)",4, "Luxury (2000+)",5)` and use **Sort by column**.

## 2. DAX measures
```DAX
Outlets        = COUNTROWS ( Restaurants )
Avg Rating     = AVERAGE ( Restaurants[rating] )
Total Votes    = SUM ( Restaurants[votes] )
Median Votes   = MEDIAN ( Restaurants[votes] )
Median Cost    = MEDIAN ( Restaurants[cost_for_two] )
% Online       = DIVIDE ( CALCULATE ( [Outlets], Restaurants[online_order] = TRUE () ), [Outlets] )
% Rated 4+     = DIVIDE ( CALCULATE ( [Outlets], Restaurants[rating] >= 4 ),
                          CALCULATE ( [Outlets], NOT ISBLANK ( Restaurants[rating] ) ) )
% Weak Rivals  = DIVIDE ( CALCULATE ( [Outlets], Restaurants[rating] < 3.5 ),
                          CALCULATE ( [Outlets], NOT ISBLANK ( Restaurants[rating] ) ) )
Votes per Outlet = DIVIDE ( [Total Votes], [Outlets] )

-- Delivery segment (client's segment)
Seg Outlets = CALCULATE ( [Outlets], Restaurants[online_order] = TRUE (), Restaurants[cost_for_two] <= 800 )
Seg Median Votes = CALCULATE ( [Median Votes], Restaurants[online_order] = TRUE (), Restaurants[cost_for_two] <= 800 )

-- Location quotient for a cuisine in the selected area (use with Cuisines[cuisine] on rows, area slicer)
LQ =
VAR AreaShare = DIVIDE ( COUNTROWS ( Cuisines ), DISTINCTCOUNT ( Cuisines[outlet_id] ) )
VAR CityShare = CALCULATE ( DIVIDE ( COUNTROWS ( Cuisines ),
                    CALCULATE ( DISTINCTCOUNT ( Cuisines[outlet_id] ), ALL ( Cuisines[cuisine] ) ) ),
                    ALL ( Cuisines[area] ) )
RETURN DIVIDE ( AreaShare, CityShare )
```

## 3. Report pages

**Page 1: Market overview**
- KPI cards: Outlets, Avg Rating, Median Cost, % Online, % Rated 4+
- Bar chart: Outlets by `primary_rest_type` (top 8)
- Column chart: Avg Rating and % Rated 4+ by `price_band` (two separate visuals, never a dual axis)
- Slicers (top row): `zone`, `price_band`, `online_order`

**Page 2: Where is demand?**
- Scatter: X = Outlets, Y = Votes per Outlet, Size = Total Votes, Details = `area` (filter: Outlets ≥ 50)
- Table: area, Outlets, Total Votes, Median Votes, Avg Rating, % Weak Rivals (conditional formatting on Median Votes)

**Page 3: Cloud kitchen opportunity**
- Page filter: `online_order` = True, `cost_for_two` ≤ 800
- Scatter: cuisines, X = Outlets (log scale), Y = Median Votes
- Matrix: rows = `area` (Marathahalli, Brookefield, Indiranagar, Jeevan Bhima Nagar), columns = cuisine, values = `LQ`, background colour scale (blue < 1 < red)
- Text box with the 5 recommendations from the README

## 4. Design tips
- Use one accent colour (blue) and grey for context. Highlight only the recommendation in orange.
- Make every chart title a finding, e.g. *"Online ordering restaurants get 2–3× the votes"*, not just "Votes by online order".
- Keep slicers in one row at the top of every page.
