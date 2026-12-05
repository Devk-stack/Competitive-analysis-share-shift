# Who is taking Northwind's share? A competitive analysis of 1.3 million simulated deals

> **Simulated data:** all figures in this project are generated for demonstration and clearly do not describe a real organization.

## The answer
**Voltaic, a low-price entrant, took 67% of all share gained in two years, and Northwind funded most of it: -2.9 points of share.** The loss is concentrated in 4 region-segment cells (West Commercial, South Central Commercial, Mountain Commercial, Southeast Commercial); a targeted, non-price defence there beats any price cut.

## What we found
1. **Voltaic reached 3.1% share within two years of entry.** It prices 12% below Northwind on a product-mix-adjusted basis.
2. **Northwind lost 2.9 points; no other incumbent moved more than 0.9.** The loss is a Northwind-specific problem, not a market-wide one.
3. **54% of the loss sits in 4 of 18 region-segment cells.** Average share loss there is 8.6 points; elsewhere it is small.
4. **Buyers switch on price.** Pre-entry data gives a share elasticity to relative price of about 2.9; market prices fall about 4.5% a year.
5. **Cutting price does not pay at a 30% gross margin.** A 4% cut in the exposed cells lowers gross profit by about $9M a year with half the volume response, and still loses even if the full response is realised (elasticity 2.9). The lost volume is worth about $284M of revenue a year, so defend with bundles, financing and service.

## What we recommend
- Pilot a non-price offer (bundle, financing, service terms) in West Commercial and measure win rates for a quarter.
- Hold list price: at a 30% gross margin a price cut lowers profit even with high elasticity.
- Run the pipeline monthly; trigger a review if any entrant passes 3% share in a region-segment.
- Add cost data to test whether a price cut is still margin-positive.

> **Data note:** All data are simulated and vendor names are fictional. The findings show the method, not any real market.

## How we got there
1. Simulate 1.3M deals (vendor, region, segment, product, MWh, price); clean and 

> **[Open the live dashboard](https://devk-stack.github.io/Competitive-analysis-share-shift/dashboard.html)** · [Excel models](excel/) · [Tableau-ready extracts](tableau/) · [Charts](charts/)

![Key chart](charts/01_share_trend.png)dedupe in DuckDB SQL (`queries.sql`).
2. Compute share, product-mix-adjusted price index and HHI by month; compare 2023-24 with the last 12 months.
3. Estimate share elasticity to relative price with vendor fixed effects on pre-entry data.
4. Size a price-response scenario in the exposed cells (half of the volume response assumed to be realised).
5. Porter-style scorecard for forces the data can measure; supplier power and substitutes are marked not measurable.

**Limits:** simulated data; elasticity is estimated on the simulator's own logic; no cost or margin data, so the scenario is revenue-only.

**Tableau:** `tableau/` holds extracts and `TABLEAU_BUILD_SPEC.md`; the workbook is not included.

**Data:** Simulated deal data (generate_data.py, seed 13): 1.3M deals, 10 fictional vendors, Jan 2023 to Nov 2026

## What is in this folder
| File | Purpose |
|---|---|
| `generate_data.py` | Builds 1.3M simulated deals (seeded) |
| `queries.sql` | DuckDB SQL: clean, share, price index, HHI, elasticity cells |
| `analysis.py` | Pipeline: SQL -> share shift -> exposure -> elasticity -> scenario -> outputs |
| `dashboard.html` | Interactive dashboard |
| `charts/` | Five consulting-style charts |
| `excel/` | Share model with live formulas, price-response calculator, native PivotTables |
| `tableau/` | Tableau-ready extracts + build spec |
| `data/` | Share, exposure, scenario, scorecard tables |

## Reproduce
```bash
pip install pandas numpy duckdb matplotlib plotly xlsxwriter
python generate_data.py
python analysis.py
```
