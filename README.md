# 🍽️ Where Should a New Cloud Kitchen Open in Bangalore?
### A Zomato market analysis: SQL · Python · data visualisation · business recommendations

> **The question:** A funded food startup wants to launch a **delivery-first cloud kitchen** in Bangalore
> (online orders only, ₹800 or less for two). **Which area should it open in, what should it sell, and at what price?**
>
> **The answer:** Open in the **Marathahalli–Brookefield corridor**, sell **Pan-Asian and American comfort food**
> (with a salad/bowl line) at **₹400–600 for two**, and compete on **quality**, because only **16%** of local
> rivals are rated 4.0+.

![Opportunity score](charts/06_area_opportunity_score.png)

---

## 📌 Project at a glance

| | |
|---|---|
| **Data** | [Zomato Bangalore Restaurants (Kaggle)](https://www.kaggle.com/datasets/himanshupoddar/zomato-bangalore-restaurants): 51,717 listings, 574 MB, scraped March 2019 |
| **After cleaning** | **12,440 unique restaurants** in 93 neighbourhoods, 106 cuisines, 2.29M customer votes |
| **Tools** | Python (pandas, matplotlib), **MySQL 8.0**, Jupyter, Power BI (guide) |
| **Techniques** | Data cleaning & de-duplication · KPI design · controlled comparisons · percentile-rank scoring model · sensitivity analysis · location quotient |
| **Deliverables** | Cleaned dataset · MySQL database (schema + loader + 10 queries) · analysis notebook · 7 charts · recommendations |

## 🧹 1. Data cleaning: the biggest finding came first

The raw file has 51,717 rows, but **76% of them are duplicates**. Each restaurant appears once for
every Zomato tab it is listed under (Delivery, Dine-out, Cafés…). Analysing the raw file directly would count
every restaurant about **4 times**.

| Problem | Fix |
|---|---|
| Same outlet repeated across listing tabs | De-duplicated on `name + address` → **12,464 outlets** (24 more dropped for missing area/cuisine → 12,440) |
| Ratings stored as text (`'4.1/5'`, `'3.9 /5'`, `'NEW'`, `'-'`) | Parsed to a number, with an `is_new` flag |
| Cost stored as text (`'1,200'`) | Converted to a number |
| Garbled names (`CafÃÂÃÂ©` → `Café`), 269 rows | Repaired with `ftfy` **before** de-duplication |
| Two huge free-text columns (reviews, menus) | Dropped: not needed |

Derived fields: `price_band`, `is_chain` (brand has 3+ outlets), `primary_cuisine`, `is_delivery_first`, and a
cuisine bridge table (one row per outlet × cuisine) for the cuisine analysis.

## 🔍 2. Key findings

**Demand proxy:** Zomato `votes` (the number of ratings a restaurant has received) stands in for customer
volume, because order data is not public.

### Finding 1: Bangalore is a cheap, quick-bites market where quality is scarce
Median cost for two is **₹400**, and 41% of restaurants are "Quick Bites". Only **23%** of rated restaurants
reach 4.0+, and in the client's ₹800-and-under delivery segment the figure is just **20%**.

### Finding 2: Price buys rating, but not in the delivery range
![Price vs rating](charts/03_price_vs_rating.png)
Above ₹1,000 for two, 71–78% of restaurants rate 4.0+. **At ₹300–600, only 12–17% do.** A cloud kitchen that
holds 4.0+ at ₹500 would stand in the top ~1 in 6 of its price band.

### Finding 3: Online ordering goes with 2–3× more customer engagement, in every price band
![Online ordering](charts/04_online_ordering_effect.png)
Restaurants with online ordering get **2.2–3.1× the median votes** and are rated **+0.11 to +0.13** higher.
The comparison is made *within* each price band, so it is not a price effect.

> ⚠️ **Avoiding a common trap:** table booking *looks* like it adds +0.54 to ratings, but that is mostly because
> table-booking restaurants are expensive. Within the same price band the gap shrinks to **+0.34**.

### Finding 4: Chains don't rate better, they're just more visible
Chains (3+ outlets) average **3.63** against **3.62** for independents: the same. But chains get **65% more votes**,
and 72% of them offer delivery against 55% of independents. **Their edge is reach, not quality.**

### Finding 5: The popular cuisines are saturated, and the gaps are elsewhere
![Cuisine demand vs supply](charts/05_cuisine_demand_vs_supply.png)

| Cuisine (delivery, ≤₹800) | Outlets | Median votes | Note |
|---|---|---|---|
| North Indian | 2,455 | 57 | Saturated |
| Chinese | 1,808 | 67 | Saturated |
| Biryani | 979 | 71 | Saturated, but **38% of outlets rated below 3.5** |
| **Mughlai** | 235 | **155** | Opportunity |
| **American** | 98 | **141** | Opportunity |
| **Seafood** | 232 | **137** | Opportunity |
| **Asian / Thai** | 57 / 84 | **112 / 119** | Opportunity, few chains (33–39%) |
| Pizza | 280 | 160 | High demand, but **64% chain-owned** (Domino's, Pizza Hut) |

## 📍 3. Location: opportunity score

For each of the 37 areas with 40+ delivery restaurants, the score combines three components, each converted
to a percentile rank:

| Component | Metric | Weight |
|---|---|---|
| Demand per competitor | Median votes per delivery outlet | 40% |
| Market size | Total segment votes | 30% |
| Weak competition | % of rivals rated below 3.5 | 30% |

**Sensitivity check:** the score was re-run under 3 other weightings (demand-heavy, size-heavy and
competition-heavy). **Only Marathahalli and Brookefield stay in the top 10 under all four.** They are
next to each other, so **a single kitchen can serve both**.

| Area | Delivery rivals | Total votes | Median votes | Rivals rated <3.5 | Score |
|---|---|---|---|---|---|
| **Brookefield** | 97 | 21,588 | 86 | 31% | 73 |
| **Marathahalli** | 333 | 52,361 | 46 | 39% | 70 |
| *Indiranagar (phase 2)* | 231 | 74,844 | 77 | 24% | 70 |
| *Jeevan Bhima Nagar (phase 2)* | 56 | 11,514 | 158 | 32% | 69 |

## 🍜 4. Menu: location quotient

**Location quotient (LQ)** = a cuisine's share of restaurants in the area ÷ its share citywide. **LQ < 1 means the
area is under-supplied.**

![Cuisine gaps](charts/07_cuisine_gap_by_area.png)

In the Marathahalli–Brookefield corridor, **Asian (LQ 0.24), American (0.28) and Salad (0.47)** are badly
under-supplied: only 1, 2 and 3 delivery outlets respectively across both areas. Yet these cuisines draw
112–141 median votes citywide. Meanwhile **North Indian, Chinese and Biryani are over-supplied** there
(LQ ~1.25), with 224 North Indian rivals alone.

## ✅ 5. Recommendations

1. **Where: launch in the Marathahalli–Brookefield corridor.** It is the only location that stays in the top 10
   however the score is weighted. It has 430 delivery rivals and ~74k customer votes, but **37% of rivals are rated
   below 3.5 and only 16% reach 4.0+**. This is a large, active market with beatable competition. The area is
   also an IT corridor (ITPL, Outer Ring Road) with steady weekday lunch and dinner demand.
2. **What: lead with Pan-Asian bowls and American comfort food, plus a salad/bowl line.** These cuisines draw
   about 2× the demand of North Indian or Chinese citywide and are nearly absent from the corridor. Avoid
   North Indian, Chinese and Biryani: there are hundreds of rivals there already.
3. **Price: ₹400–600 for two.** This is the heart of the segment (corridor median ₹400, upper quartile ₹540).
   Going above ₹800 moves the kitchen into a dine-in-led market.
4. **Win on quality: target a 4.0+ rating from month one.** Under ₹600, only 12–17% of restaurants reach it.
   Track rating weekly as the north-star KPI.
5. **Match chains on visibility, not on scale.** Chains win on reach, not rating. Be on every delivery platform,
   spend on in-app promotion at launch, and push early reviews.
6. **Phase 2: Indiranagar + Jeevan Bhima Nagar** (also next to each other, next-best average rank). Jeevan Bhima
   Nagar has no Asian delivery outlets (LQ 0.0). Indiranagar is already well-served in Asian/American, so compete
   there on quality.

## ⚠️ 6. Limitations
- **Votes ≠ orders.** Votes are a proxy for demand, not revenue.
- **2019 snapshot,** before COVID-19 and the boom in cloud kitchens and quick commerce. The **method** is reusable; refresh the data before investing.
- **Zomato only,** not Swiggy.
- **All findings are correlations,** not causal effects.
- **The opportunity-score weights are judgement calls,** which is why a sensitivity check is included.
- **Corridor cuisine counts are small** (1–3 outlets for Asian/American/Salad). That is the point (they are gaps), but local demand for them is inferred from citywide data. Validate with a 4–6 week menu test on a delivery platform before committing.

## 🗂️ Repository structure
```
zomato-bangalore-analysis/
├── data/
│   ├── raw/                     ← put zomato.csv here (not in repo: 574 MB)
│   ├── zomato_clean.csv         ← 12,440 outlets x 26 columns
│   ├── zomato_cuisines.csv      ← 28,709 outlet-cuisine rows
│   └── cleaning_log.txt
├── scripts/
│   ├── 01_clean.py              ← raw → clean
│   └── build_notebook.py        ← generates the notebook
├── sql/
│   ├── 01_schema.sql            ← MySQL database, tables, indexes, views
│   ├── 02_load_data.sql         ← LOAD DATA from the cleaned CSVs
│   ├── 03_analysis.sql          ← 10 business queries (CTEs, window functions, medians)
│   ├── run_sql.py               ← runs all three files from Python (PyMySQL)
│   └── query_results.txt        ← output of every query
├── notebooks/
│   ├── zomato_analysis.ipynb    ← full analysis with outputs
│   └── zomato_analysis.html     ← same, viewable in any browser
├── charts/                      ← 7 PNG charts
├── docs/
│   └── powerbi_guide.md         ← build the same dashboard in Power BI
├── requirements.txt
└── README.md
```

## ▶️ How to reproduce
```bash
pip install -r requirements.txt

# 1. Clean the data (download zomato.csv from Kaggle into data/raw/ first)
python scripts/01_clean.py        # the cleaned CSVs are already in data/, so this step is optional

# 2. MySQL 8.0, run from the project root
mysql -u root -p -e "SET GLOBAL local_infile = 1;"
mysql -u root -p < sql/01_schema.sql
mysql --local-infile=1 -u root -p zomato < sql/02_load_data.sql
mysql -u root -p zomato < sql/03_analysis.sql
#    ...or do all three from Python:
MYSQL_USER=root MYSQL_PASSWORD=yourpassword python sql/run_sql.py

# 3. Notebook
jupyter notebook notebooks/zomato_analysis.ipynb
```

**MySQL Workbench:** open each `.sql` file and run it in order (⚡). For the load step, enable
`OPT_LOCAL_INFILE=1` (Edit Connection → Advanced → Others) and change the two file paths in
`02_load_data.sql` to full paths, e.g. `C:/Users/you/Zomato-Analysis/data/zomato_clean.csv`.

### SQL design notes
- **Schema:** `restaurants` (1 row per outlet, primary key `outlet_id`) and `cuisines` (1 row per outlet × cuisine, foreign key to `restaurants`), with indexes on area, cuisine and the delivery-segment filter.
- **Views:** `delivery_segment` and `delivery_cuisines` hold the client's segment (online ordering, ₹800 or less) so every query uses the same definition.
- **Medians without `MEDIAN()`:** MySQL has no median function, so the queries number rows with `ROW_NUMBER() OVER (PARTITION BY …)` and average the middle one or two.
- **Data-quality catch:** the `cuisines` primary key rejected 2 rows where the source lists a cuisine twice (`"Ice Cream, Ice Cream"`). The cleaning script now removes them.
- **Precision:** MySQL keeps 4 decimals per division, so the location quotient is written as a single division to match the Python results exactly.

## 💡 Skills demonstrated
`Data cleaning` `De-duplication` `MySQL: schema design, LOAD DATA, views, CTEs, window functions, PERCENT_RANK, conditional aggregation` `pandas`
`Confounder control` `Scoring model design` `Sensitivity analysis` `Location quotient` `Data storytelling` `Business recommendations`
