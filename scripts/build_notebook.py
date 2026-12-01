"""Builds notebooks/zomato_analysis.ipynb from the cells below (then run it with nbconvert --execute)."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Where should a new cloud kitchen open in Bangalore?
### A Zomato market analysis: 51,717 listings, 12,440 restaurants, 93 neighbourhoods

**Business scenario.** A funded food startup wants to launch a **delivery-first cloud kitchen** in Bangalore
(online ordering, cost for two of up to ₹800). The founders asked for answers to these questions:

1. **Market:** What does the Bangalore restaurant market look like?
2. **Price:** Does charging more buy a better rating?
3. **Online ordering & table booking:** Do they actually help, once price is accounted for?
4. **Chains vs independents:** Do chains perform better?
5. **Cuisine:** Which cuisines have strong demand but few good competitors?
6. **Location:** Which 3 areas should the kitchen open in?
7. **Menu:** What should it sell in those areas?

**Demand proxy.** Zomato `votes` (number of ratings a restaurant received) stands in for customer demand,
because order volumes are not public. A restaurant with 1,000 votes has served far more customers than one with 20.

**Data.** [Zomato Bangalore Restaurants, Kaggle](https://www.kaggle.com/datasets/himanshupoddar/zomato-bangalore-restaurants), scraped in March 2019.
Cleaning is done in `scripts/01_clean.py` (see section 1).
""")

code("""
import pandas as pd, numpy as np, matplotlib.pyplot as plt, matplotlib as mpl
from pathlib import Path
pd.set_option('display.float_format', '{:,.2f}'.format)
pd.set_option('display.width', 140)

DATA, CHARTS = Path('../data'), Path('../charts')
CHARTS.mkdir(exist_ok=True)

# Chart style: one accent colour, grey for context, thin marks, light grid
BLUE, ORANGE, AQUA, GREY, INK, INK2 = '#257de0', '#f47230', '#00b894', '#c4c4c4', '#191919', '#666666'
mpl.rcParams.update({
    'font.family': 'Inter', 'font.size': 10, 'axes.titlesize': 13, 'axes.titleweight': 'bold',
    'axes.titlelocation': 'left', 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.edgecolor': '#bdbdbd', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
    'axes.grid': True, 'grid.color': '#ececec', 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'figure.dpi': 110, 'savefig.dpi': 160, 'savefig.bbox': 'tight', 'legend.frameon': False,
})
def save(fig, name):
    fig.savefig(CHARTS / name, facecolor='white'); plt.show()

r  = pd.read_csv(DATA / 'zomato_clean.csv')
cz = pd.read_csv(DATA / 'zomato_cuisines.csv').merge(r[['outlet_id', 'is_chain']], on='outlet_id')
price_order = ['Budget (<=300)', 'Value (301-600)', 'Mid (601-1000)', 'Premium (1001-2000)', 'Luxury (2000+)']
r['price_band'] = pd.Categorical(r['price_band'], price_order, ordered=True)
print(f'{len(r):,} outlets | {len(cz):,} outlet-cuisine rows')
""")

md("""
## 1. Data cleaning: what was wrong with the raw file

| Issue in raw data | Fix |
|---|---|
| **51,717 rows but only ~12.4k restaurants.** Each outlet is repeated once for every listing tab it appears under (Delivery, Dine-out, Cafes…) | De-duplicated on `name + address`, kept the snapshot with the most votes, stored the tabs in `listing_types` |
| Ratings stored as text: `'4.1/5'`, `'3.9 /5'`, `'NEW'`, `'-'` | Parsed to a number; `NEW` / `-` became missing, with an `is_new` flag |
| Cost stored as text with commas: `'1,200'` | Converted to a number |
| Garbled names: `CafÃÂÃÂ©` instead of `Café` (scraper encoding bug) | Repaired with `ftfy` **before** de-duplication, otherwise one café counts as several |
| `reviews_list`, `menu_item`: huge free-text columns | Dropped (not needed for these questions) |

**Why this matters:** analysing the raw file directly would count each restaurant **~4×**, which inflates
every "number of restaurants" figure and gives extra weight to restaurants listed under many tabs.
""")

code("""
print(open(DATA / 'cleaning_log.txt').read())
fig, ax = plt.subplots(figsize=(7, 1.9))
ax.barh(['Unique restaurants', 'Raw rows'], [len(r), 51717], color=[BLUE, GREY], height=0.55)
for y, v in enumerate([len(r), 51717]): ax.text(v + 600, y, f'{v:,}', va='center', color=INK)
ax.set_xlim(0, 60000); ax.grid(axis='y', visible=False); ax.set_xticks([])
ax.set_title('76% of the raw rows are repeat listings of the same restaurant')
save(fig, '01_duplicates.png')
""")

md("## 2. Market overview")
code("""
rated = r[r['is_rated']]
kpi = pd.Series({
    'Restaurants (unique outlets)': f"{len(r):,}",
    'Neighbourhoods': r['area'].nunique(),
    'Brands': f"{r['name'].nunique():,}",
    'Avg rating (rated outlets)': round(rated['rating'].mean(), 2),
    'Median cost for two (₹)': int(r['cost_for_two'].median()),
    'Accept online orders': f"{r['online_order'].mean():.0%}",
    'Offer table booking': f"{r['book_table'].mean():.0%}",
    'Part of a chain (3+ outlets)': f"{r['is_chain'].mean():.0%}",
    'Rated 4.0+': f"{(rated['rating'] >= 4).mean():.0%}",
    'Total votes (demand proxy)': f"{r['votes'].sum():,}",
})
kpi.to_frame('value')
""")
code("""
r['primary_rest_type'].value_counts().head(8).to_frame('outlets').assign(share=lambda d: d.outlets / len(r))
""")
md("""
**Takeaway:** Bangalore is a **cheap, quick-bites market**: median cost for two is ₹400, and "Quick Bites" is
by far the most common format. Fewer than 1 in 4 rated restaurants reaches 4.0+, so **quality is scarce, not restaurants**.
""")

md("## 3. Where is demand concentrated?")
code("""
area = (r.groupby('area')
          .agg(outlets=('outlet_id', 'size'), total_votes=('votes', 'sum'), median_votes=('votes', 'median'),
               avg_rating=('rating', 'mean'), median_cost=('cost_for_two', 'median'))
          .query('outlets >= 50').sort_values('total_votes', ascending=False))
area['votes_per_outlet'] = area['total_votes'] / area['outlets']
area.head(12)
""")
code("""
fig, ax = plt.subplots(figsize=(9, 5.5))
ax.scatter(area['outlets'], area['votes_per_outlet'], s=area['total_votes'] / 900,
           color=BLUE, alpha=0.55, edgecolor='white', linewidth=1.5)
label = area.nlargest(8, 'votes_per_outlet').index.union(area.nlargest(6, 'outlets').index)
for a in label:
    ax.annotate(a, (area.loc[a, 'outlets'], area.loc[a, 'votes_per_outlet']), xytext=(6, 4),
                textcoords='offset points', fontsize=8.5, color=INK)
ax.set_xlabel('Number of restaurants (competition)'); ax.set_ylabel('Votes per restaurant (demand per competitor)')
ax.set_title('Central areas have the most demand per restaurant; suburbs are crowded', pad=22)
ax.text(0, 1.01, 'Bubble size = total votes in the area. Areas with 50+ restaurants.', transform=ax.transAxes, color=INK2, fontsize=9)
save(fig, '02_area_demand_vs_competition.png')
""")
md("""
**Takeaway:** **Koramangala 5th Block, Indiranagar, Church Street and Lavelle Road** get the most customer attention
per restaurant. Suburbs like **Whitefield, Marathahalli, BTM and HSR** have hundreds of restaurants each, but less
attention per restaurant. They are big markets, but crowded.
""")

md("## 4. Does price buy rating?")
code("""
price = (rated.groupby('price_band', observed=True)
              .agg(outlets=('outlet_id', 'size'), avg_rating=('rating', 'mean'),
                   share_4plus=('rating', lambda s: (s >= 4).mean()), median_votes=('votes', 'median')))
price
""")
code("""
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
lbl = [p.split(' (')[0] + '\\n(' + p.split(' (')[1] for p in price.index]
axes[0].bar(lbl, price['avg_rating'], color=BLUE, width=0.6)
axes[0].set_ylim(3, 4.3); axes[0].set_title('Average rating')
axes[1].bar(lbl, price['share_4plus'] * 100, color=BLUE, width=0.6)
axes[1].set_title('% of restaurants rated 4.0+')
for ax, col, fmt in [(axes[0], 'avg_rating', '{:.2f}'), (axes[1], 'share_4plus', '{:.0%}')]:
    for i, v in enumerate(price[col]):
        ax.text(i, (v if col == 'avg_rating' else v * 100), fmt.format(v), ha='center', va='bottom', fontsize=9, color=INK)
    ax.grid(axis='x', visible=False); ax.tick_params(axis='x', labelsize=8.5)
fig.suptitle('Ratings jump above ₹1,000 for two, but under ₹600 only 1 in 7 restaurants reaches 4.0+',
             x=0.01, ha='left', fontweight='bold', fontsize=13)
fig.tight_layout(); save(fig, '03_price_vs_rating.png')
""")
md("""
**Takeaway:** Expensive restaurants rate higher, partly because they are a different product (dine-in, bars,
service). The more useful finding for our client is that **in the ₹300–600 delivery range, very few restaurants
rate well** (12–17% reach 4.0+). A kitchen that holds a 4.0+ rating at that price is in the top ~1 in 6.
""")

md("""
## 5. Do online ordering and table booking help?
A naive comparison would mislead here, because table-booking restaurants are mostly expensive ones.
So we compare **within the same price band**.
""")
code("""
online = (rated.groupby(['price_band', 'online_order'], observed=True)
               .agg(outlets=('outlet_id', 'size'), avg_rating=('rating', 'mean'), median_votes=('votes', 'median'))
               .unstack('online_order'))
online
""")
code("""
naive = rated.groupby('book_table')['rating'].mean()
print(f"Naive gap, table booking vs not: {naive[True] - naive[False]:+.2f} rating points")
book = rated.groupby(['price_band', 'book_table'], observed=True)['rating'].mean().unstack()
book['gap'] = book[True] - book[False]
book
""")
code("""
bands = price_order[:4]   # Luxury has only 4 online outlets: too few to compare
sub = online.loc[bands]
x = np.arange(len(bands)); w = 0.36
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.bar(x - w/2 - 0.01, sub[('median_votes', False)], w, color=GREY, label='No online ordering')
ax.bar(x + w/2 + 0.01, sub[('median_votes', True)],  w, color=BLUE, label='Online ordering')
for i in range(len(bands)):
    ax.text(x[i] - w/2, sub[('median_votes', False)].iloc[i], f"{sub[('median_votes', False)].iloc[i]:.0f}", ha='center', va='bottom', fontsize=9)
    ax.text(x[i] + w/2, sub[('median_votes', True)].iloc[i],  f"{sub[('median_votes', True)].iloc[i]:.0f}", ha='center', va='bottom', fontsize=9)
ax.set_xticks(x, bands); ax.set_ylabel('Median votes per restaurant'); ax.grid(axis='x', visible=False)
ax.set_title('In every price band, online-ordering restaurants get 2–3× the votes'); ax.legend(loc='upper left')
save(fig, '04_online_ordering_effect.png')
""")
md("""
**Takeaway:**
* **Online ordering** goes with **2–3× more votes** and a **+0.1 higher rating** in every price band up to ₹2,000.
  For a cloud kitchen this is the whole business model, and the data supports it.
* **Table booking** looks like +0.5 rating overall, but most of that comes from price. Within a band the gap is
  smaller (+0.3 to +0.4). It is irrelevant for a cloud kitchen anyway.
* ⚠️ This is correlation, not causation: better-run restaurants may simply be more likely to sign up for delivery.
""")

md("## 6. Chains vs independents")
code("""
chain = rated.groupby('is_chain').agg(outlets=('outlet_id', 'size'), avg_rating=('rating', 'mean'),
                                     median_votes=('votes', 'median'), online_share=('online_order', 'mean'),
                                     median_cost=('cost_for_two', 'median'))
chain.index = chain.index.map({True: 'Chain (3+ outlets)', False: 'Independent'}); chain
""")
md("""
**Takeaway:** Chains are **not rated better** (3.63 vs 3.62), but they get **~65% more votes** and are much more
likely to offer delivery. Their advantage is **reach and visibility, not quality**. An independent brand can compete
on rating, but it needs to match chains on delivery presence.
""")

md("""
## 7. Which cuisines are under-supplied in the delivery segment?
From here on, the analysis covers only the client's segment: **online ordering = Yes, cost for two ≤ ₹800**.
""")
code("""
seg = r[r['online_order'] & (r['cost_for_two'] <= 800)].copy()
segc = cz[cz['online_order'] & (cz['cost_for_two'] <= 800)]
print(f'Delivery segment: {len(seg):,} outlets ({len(seg)/len(r):.0%} of market), {seg.votes.sum():,} votes')

cuis = (segc.groupby('cuisine')
            .agg(outlets=('outlet_id', 'size'), median_votes=('votes', 'median'), total_votes=('votes', 'sum'),
                 avg_rating=('rating', 'mean'), weak_share=('rating', lambda s: (s.dropna() < 3.5).mean()),
                 chain_share=('is_chain', 'mean'), median_cost=('cost_for_two', 'median'))
            .query('outlets >= 40').sort_values('median_votes', ascending=False))
cuis.head(20)
""")
code("""
fig, ax = plt.subplots(figsize=(10, 6))
picks = ['Mughlai', 'Seafood', 'American', 'Asian', 'Thai', 'Salad']
crowded = ['North Indian', 'Chinese', 'Biryani', 'Fast Food', 'South Indian']
ctx = cuis.drop(picks, errors='ignore')
ax.scatter(ctx['outlets'], ctx['median_votes'], s=60, color=GREY, edgecolor='white', linewidth=1.5, label='Other cuisines')
p = cuis.loc[[c for c in picks if c in cuis.index]]
ax.scatter(p['outlets'], p['median_votes'], s=90, color=ORANGE, edgecolor='white', linewidth=1.5, label='Opportunity: strong demand, few outlets')
offsets = {'Thai': (-8, 6, 'right'), 'Salad': (6, -11, 'left'), 'Pizza': (6, 2, 'left'), 'Mughlai': (6, -10, 'left')}
for c in list(p.index) + [c for c in crowded if c in cuis.index] + ['Pizza', 'Burger', 'Italian', 'Cafe']:
    if c in cuis.index:
        dx, dy, ha = offsets.get(c, (6, 3, 'left'))
        ax.annotate(c, (cuis.loc[c, 'outlets'], cuis.loc[c, 'median_votes']), xytext=(dx, dy), textcoords='offset points',
                    fontsize=8.5, color=INK, ha=ha)
ax.set_xscale('log'); ax.set_xlabel('Delivery restaurants serving the cuisine (log scale)')
ax.set_xticks([50, 100, 200, 500, 1000, 2000], ['50', '100', '200', '500', '1,000', '2,000']); ax.minorticks_off()
ax.set_ylabel('Median votes per restaurant'); ax.legend(loc='upper right')
ax.set_title('Mughlai, Seafood, American and Asian draw 2× the demand of North Indian/Chinese, with far fewer rivals')
save(fig, '05_cuisine_demand_vs_supply.png')
""")
code("""
cuis.loc[['Pizza', 'Burger', 'Mughlai', 'Seafood', 'American', 'Biryani', 'North Indian', 'Chinese'],
         ['outlets', 'median_votes', 'avg_rating', 'weak_share', 'chain_share']]
""")
md("""
**Takeaway:**
* **North Indian, Chinese, Biryani and Fast Food** are where most kitchens go (thousands of outlets), and they get
  only ~55–70 median votes each. That market is **saturated**.
* **Mughlai, Seafood, American, Asian/Thai and Salad** get **~110–155 median votes** with only 60–250 competitors.
* **Pizza and Burger** also show high demand, but **chains like Domino's and Pizza Hut dominate them**
  (see `chain_share`), so they are hard for a new brand to break into.
* **Biryani is a special case:** huge total demand, but **38% of biryani places rate below 3.5**. A
  high-quality biryani line could win on quality alone.
""")

md("""
## 8. Which areas should the kitchen open in? (Opportunity score)
For each area with 40+ delivery restaurants, the score combines three things:

| Component | Metric | Weight | Why |
|---|---|---|---|
| Demand per competitor | Median votes per delivery outlet | 40% | Customers are active and not spread thin |
| Market size | Total votes in the segment | 30% | Enough customers to scale |
| Weak competition | % of rated outlets below 3.5 | 30% | Incumbents are beatable on quality |

Each metric is converted to a **percentile rank (0–1)** so they are comparable, then weighted.
Because weights are a judgement call, the ranking is re-run under **3 other weightings** (sensitivity check).
""")
code("""
A = (seg.groupby('area')
        .agg(outlets=('outlet_id', 'size'), total_votes=('votes', 'sum'), median_votes=('votes', 'median'),
             avg_rating=('rating', 'mean'), weak_share=('rating', lambda s: (s.dropna() < 3.5).mean()),
             median_cost=('cost_for_two', 'median'))
        .query('outlets >= 40'))
pr = A[['median_votes', 'total_votes', 'weak_share']].rank(pct=True)

weights = {'Base (40/30/30)': (.4, .3, .3), 'Demand-heavy (60/20/20)': (.6, .2, .2),
           'Size-heavy (20/60/20)': (.2, .6, .2), 'Competition-heavy (20/20/60)': (.2, .2, .6)}
for name, (wd, ws, wc) in weights.items():
    A[name] = (100 * (wd * pr['median_votes'] + ws * pr['total_votes'] + wc * pr['weak_share'])).round(1)
ranks = A[list(weights)].rank(ascending=False).astype(int)
A['score'] = A['Base (40/30/30)']
A['top10_in_all_4'] = (ranks <= 10).all(axis=1)
A['avg_rank'] = ranks.mean(axis=1)
A = A.sort_values('score', ascending=False)
print(f'{len(A)} areas scored')
A[['outlets', 'total_votes', 'median_votes', 'avg_rating', 'weak_share', 'score', 'avg_rank', 'top10_in_all_4']].head(12)
""")
code("""
ranks.loc[A.index[:12]]
""")
code("""
top = A.head(15).iloc[::-1]
robust = A[A['top10_in_all_4']].sort_values('avg_rank').index            # Phase 1: top 10 under every weighting
phase2 = A[~A['top10_in_all_4']].sort_values('avg_rank').head(2).index     # Phase 2: next-best average rank
colour = lambda a: ORANGE if a in robust else (BLUE if a in phase2 else GREY)
fig, ax = plt.subplots(figsize=(9, 6))
ax.barh(top.index, top['score'], color=[colour(a) for a in top.index], height=0.65)
for i, (a, v) in enumerate(top['score'].items()):
    ax.text(v + 0.8, i, f'{v:.0f}', va='center', fontsize=9, color=INK)
ax.set_xlim(0, 100); ax.grid(axis='y', visible=False); ax.set_xlabel('Opportunity score (0–100)')
ax.set_title('Cloud-kitchen opportunity score: top 15 areas', pad=22)
ax.text(0, 1.01, 'Orange = Phase 1 (top 10 under all 4 weightings). Blue = Phase 2 (next-best average rank).',
        transform=ax.transAxes, color=INK2, fontsize=9)
save(fig, '06_area_opportunity_score.png')
print('Phase 1:', list(robust), '| Phase 2:', list(phase2))
""")

md("""
## 9. What should it sell in those areas?
**Location quotient (LQ)** = a cuisine's share of delivery restaurants in the area ÷ its share citywide.
LQ < 1 means the area has **fewer** restaurants of that cuisine than the city average: an under-supplied gap.
""")
code("""
cands = ['Mughlai', 'Seafood', 'American', 'Asian', 'Thai', 'Salad', 'Healthy Food', 'Kerala', 'Biryani', 'North Indian', 'Chinese']
city_share = segc['cuisine'].value_counts() / seg['outlet_id'].nunique()
focus = list(robust) + list(phase2)
rows = {}
for a in focus:
    sub = segc[segc['area'] == a]
    rows[a] = (sub['cuisine'].value_counts() / sub['outlet_id'].nunique()).reindex(cands).fillna(0) / city_share[cands]
LQ = pd.DataFrame(rows).T.round(2)
LQ
""")
code("""
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
cmap = LinearSegmentedColormap.from_list('div', ['#1b64be', '#9dc8f7', '#efefef', '#f7c5c5', '#ec4647'])
# blue = under-supplied (gap = opportunity), grey = city average, red = crowded
fig, ax = plt.subplots(figsize=(11, 4.2))
im = ax.imshow(LQ.values, cmap=cmap, norm=TwoSlopeNorm(vmin=0, vcenter=1, vmax=2.5), aspect='auto')
ax.set_xticks(range(len(cands)), cands, rotation=30, ha='right'); ax.set_yticks(range(len(LQ)), LQ.index)
for i in range(LQ.shape[0]):
    for j in range(LQ.shape[1]):
        v = LQ.values[i, j]; ax.text(j, i, f'{v:.1f}', ha='center', va='center', fontsize=8.5,
                                     color='white' if (v < 0.35 or v > 2.1) else INK)
ax.grid(False); ax.spines[:].set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=0.8); cb.set_label('Location quotient (1 = city average)')
ax.set_title('Cuisine supply vs city average: blue = under-supplied (opportunity), red = crowded')
save(fig, '07_cuisine_gap_by_area.png')
""")

code("""
# Zoom in on the Phase-1 corridor: how do candidate cuisines perform there?
corr = segc[segc['area'].isin(robust)]
corr_c = (corr.groupby('cuisine').agg(outlets=('outlet_id', 'size'), median_votes=('votes', 'median'),
                                      avg_rating=('rating', 'mean'), chain_share=('is_chain', 'mean'))
              .reindex(cands))
corr_c['citywide_median_votes'] = cuis['median_votes'].reindex(cands)
corr_c['LQ_corridor'] = ((corr['cuisine'].value_counts() / corr['outlet_id'].nunique()).reindex(cands).fillna(0)
                         / city_share[cands]).round(2)
corr_c.sort_values('LQ_corridor')
""")

md("""
**Takeaway (menu):** In the Marathahalli–Brookefield corridor, **Asian, American and Salad** are almost absent
(1, 2 and 3 delivery outlets; LQ 0.24–0.47), even though they draw 112–141 median votes citywide.
**North Indian, Chinese and Biryani** are over-supplied (LQ ~1.25). Kerala and Seafood show strong *local* demand
(median votes ~2× citywide), but the samples are small. Treat them as a test line, not the core menu.

## 10. Recommendations
1. **Where:** the **Marathahalli–Brookefield corridor**, the only areas in the top 10 under all four weightings. They are adjacent, so one kitchen covers both.
2. **What:** Pan-Asian bowls + American comfort food, with a salad/bowl line. Avoid North Indian, Chinese and Biryani.
3. **Price:** ₹400–600 for two.
4. **Quality:** target 4.0+ (only 16% of corridor rivals reach it, and 37% are below 3.5).
5. **Visibility:** be on every platform. Chains win on reach, not rating.
6. **Phase 2:** Indiranagar + Jeevan Bhima Nagar.
""")
code("""
for label, areas in [('PHASE 1', robust), ('PHASE 2', phase2)]:
  print(label)
  for a, row in A.loc[areas].iterrows():
    gaps = LQ.loc[a, ['Mughlai', 'Seafood', 'American', 'Asian', 'Thai', 'Salad']].sort_values().head(3)
    print(f"  {a:22s} score {row.score:.0f} | {row.outlets} delivery rivals | median votes {row.median_votes:.0f} | "
          f"{row.weak_share:.0%} rivals rated <3.5 | under-supplied: {', '.join(f'{c} ({v:.1f})' for c, v in gaps.items())}")
print()
print('PRICE: ₹400–600 for two (segment median is ₹' + f"{seg.cost_for_two.median():.0f}" + ')')
print(f"QUALITY BAR: only {(seg.rating.dropna() >= 4).mean():.0%} of delivery outlets ≤₹800 are rated 4.0+")
""")

md("""
## 11. Limitations
* **Votes are a proxy for demand,** not orders or revenue. Expensive dine-in places collect votes differently from delivery kitchens.
* **The data is a 2019 snapshot,** before COVID-19 and the boom in cloud kitchens and quick commerce. Treat the method as reusable, and refresh the data before investing.
* **Only Zomato is covered,** not Swiggy. Restaurants that are not listed are invisible here.
* **All results are correlations.** For example, online ordering going with more votes does not prove it causes them.
* **The opportunity-score weights are a judgement call,** which is why the sensitivity check is included.
""")

nb = nbf.v4.new_notebook(); nb['cells'] = cells
nb['metadata']['kernelspec'] = {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}
nbf.write(nb, ROOT / 'notebooks' / 'zomato_analysis.ipynb')
print('notebook written')
