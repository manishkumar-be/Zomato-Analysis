"""
01_clean.py - Clean the raw Zomato Bangalore dataset.

Input : data/raw/zomato.csv  (Kaggle: himanshupoddar/zomato-bangalore-restaurants, 51,717 rows)
Output: data/zomato_clean.csv          one row per unique restaurant outlet
        data/zomato_cuisines.csv       one row per outlet x cuisine (for cuisine analysis)
        data/cleaning_log.txt          what was changed and why

Usage : python scripts/01_clean.py [path/to/zomato.csv]
"""
import sys
from pathlib import Path

import ftfy
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw" / "zomato.csv"
OUT = ROOT / "data"
log = []


def note(msg):
    print(msg)
    log.append(msg)


# ---------------------------------------------------------------- load
# reviews_list and menu_item are huge free-text columns we don't need
df = pd.read_csv(RAW, usecols=lambda c: c not in ("reviews_list", "menu_item"))
note(f"Raw rows: {len(df):,}  columns: {df.shape[1]}")

df = df.rename(columns={
    "approx_cost(for two people)": "cost_for_two",
    "listed_in(type)": "listing_type",
    "listed_in(city)": "zone",
    "location": "area",
})

# ---------------------------------------------------------------- text encoding
# Some names were double/triple-encoded by the scraper ('CafÃÂÃÂ©' instead of 'Café').
# Fix BEFORE de-duplication, otherwise one outlet shows up under several garbled names.
garbled = df["name"].str.contains("Ã|Â", regex=True)
note(f"Encoding: {garbled.sum():,} rows with garbled names repaired (e.g. 'CafÃÂ©' -> 'Café')")
for col in ["name", "address"]:
    df[col] = df[col].astype(str).map(ftfy.fix_text).str.strip()

# ---------------------------------------------------------------- rating
# Values look like '4.1/5', '3.9 /5', 'NEW', '-'
r = df["rate"].astype(str).str.replace(" ", "").str.strip()
df["is_new"] = r.eq("NEW")
df["rating"] = pd.to_numeric(r.str.replace("/5", "", regex=False), errors="coerce")
note(f"Rating: {df['is_new'].sum():,} rows marked NEW, "
     f"{df['rating'].isna().sum():,} rows without a numeric rating (NEW, '-' or blank)")

# ---------------------------------------------------------------- cost
df["cost_for_two"] = pd.to_numeric(df["cost_for_two"].astype(str).str.replace(",", ""), errors="coerce")
note(f"Cost: {df['cost_for_two'].isna().sum():,} rows missing cost_for_two")

# ---------------------------------------------------------------- flags
df["online_order"] = df["online_order"].eq("Yes")
df["book_table"] = df["book_table"].eq("Yes")

# ---------------------------------------------------------------- de-duplicate
# The same outlet appears once per (listing_type, zone) it is shown under,
# e.g. under both 'Delivery' and 'Dine-out'. Unique outlet = name + address.
# Rows were scraped at slightly different times, so ratings/votes can differ;
# we keep the snapshot with the most votes (the most recent one) and
# remember every listing type the outlet appeared under.
key = ["name", "address"]
listing_types = (df.groupby(key)["listing_type"]
                   .agg(lambda s: ", ".join(sorted(set(s)))).rename("listing_types"))
n_listings = df.groupby(key).size().rename("n_listings")

before = len(df)
df = (df.sort_values("votes", ascending=False)
        .drop_duplicates(key, keep="first")
        .drop(columns=["listing_type"])
        .merge(listing_types, on=key)
        .merge(n_listings, on=key))
note(f"De-duplication: {before:,} rows -> {len(df):,} unique outlets "
     f"({before - len(df):,} repeat listings removed, {1 - len(df)/before:.0%} of raw rows)")

# ---------------------------------------------------------------- drop unusable
miss = df["area"].isna() | df["cuisines"].isna()
note(f"Dropped {miss.sum()} outlets with no area or no cuisine")
df = df[~miss].copy()

# ---------------------------------------------------------------- derived fields
df["name"] = df["name"].str.strip()
df["rest_type"] = df["rest_type"].fillna("Unknown")
df["primary_rest_type"] = df["rest_type"].str.split(",").str[0].str.strip()
df["cuisines"] = df["cuisines"].str.strip()
df["n_cuisines"] = df["cuisines"].str.split(",").str.len()
df["primary_cuisine"] = df["cuisines"].str.split(",").str[0].str.strip()

# Chain = same brand name has 3+ outlets in Bangalore
outlets_per_brand = df.groupby("name")["name"].transform("size")
df["brand_outlets"] = outlets_per_brand
df["is_chain"] = outlets_per_brand >= 3

df["price_band"] = pd.cut(
    df["cost_for_two"],
    bins=[0, 300, 600, 1000, 2000, np.inf],
    labels=["Budget (<=300)", "Value (301-600)", "Mid (601-1000)",
            "Premium (1001-2000)", "Luxury (2000+)"],
)
df["rating_band"] = pd.cut(
    df["rating"], bins=[0, 3.0, 3.5, 4.0, 4.5, 5.0],
    labels=["<=3.0", "3.1-3.5", "3.6-4.0", "4.1-4.5", "4.6-5.0"],
)
df["is_delivery_first"] = df["rest_type"].str.contains("Delivery|Takeaway|Quick Bites|Cloud", regex=True)

# Reviewed = has a numeric rating (Zomato shows a rating only after enough reviews)
df["is_rated"] = df["rating"].notna()

cols = ["name", "area", "zone", "address", "rest_type", "primary_rest_type", "cuisines",
        "primary_cuisine", "n_cuisines", "cost_for_two", "price_band", "rating", "rating_band",
        "is_rated", "is_new", "votes", "online_order", "book_table", "is_chain", "brand_outlets",
        "is_delivery_first", "listing_types", "n_listings", "dish_liked", "url"]
df = df[cols].sort_values(["area", "name"]).reset_index(drop=True)
df.insert(0, "outlet_id", range(1, len(df) + 1))
df.to_csv(OUT / "zomato_clean.csv", index=False)
note(f"Saved data/zomato_clean.csv  -> {len(df):,} outlets, {df.shape[1]} columns")

# ---------------------------------------------------------------- cuisine bridge table
cz = (df[["outlet_id", "area", "cost_for_two", "rating", "votes", "online_order", "cuisines"]]
        .assign(cuisine=lambda d: d["cuisines"].str.split(","))
        .explode("cuisine"))
cz["cuisine"] = cz["cuisine"].str.strip()
cz = cz.drop(columns="cuisines")
dup = cz.duplicated(["outlet_id", "cuisine"])
note(f"Cuisine table: removed {dup.sum()} duplicate outlet-cuisine pairs (e.g. 'Ice Cream, Ice Cream')")
cz = cz[~dup]
cz.to_csv(OUT / "zomato_cuisines.csv", index=False)
note(f"Saved data/zomato_cuisines.csv -> {len(cz):,} outlet-cuisine rows, {cz['cuisine'].nunique()} cuisines")

(OUT / "cleaning_log.txt").write_text("\n".join(log) + "\n")
