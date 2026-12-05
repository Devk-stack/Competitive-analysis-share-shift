# Tableau build spec (Competitive analysis)

The extracts here are tidy CSVs ready for Tableau. **A finished workbook (.twbx) is not included**: build it in Tableau Desktop or Tableau Public from this spec. All data is simulated; vendor names are fictional.

## Data sources (Connect > Text file)
| File | Grain | Use |
|---|---|---|
| `share_month.csv` | month x vendor | share trend |
| `share_by_vendor.csv` | vendor | before / last-12-month share and change |
| `price_index.csv` | month x vendor | price position vs market |
| `cell_exposure.csv` | region x segment | Northwind and Voltaic share change |
| `hhi.csv` | month | concentration |
| `porter_scorecard.csv` | force | scorecard table |

## Calculated fields
- `Month (date)`: `DATE(DATEPARSE("yyyy-MM",[month]))`
- `Focus vendor`: `IF [vendor]="Northwind" THEN "Northwind" ELSEIF [vendor]="Voltaic" THEN "Voltaic" ELSE "Other" END`
- `Price gap %`: `([price_index]-1)`

## Worksheets
1. **Share trend**: Month on Columns, `AVG(share)` on Rows, line per vendor; colour by `Focus vendor` (blue, red, grey).
2. **Share shift**: vendor on Rows, `chg` bars (share_by_vendor), sorted.
3. **Exposure heat map**: segment on Columns, region on Rows, colour = `northwind_pts` diverging (cell_exposure), labels on.
4. **Price position**: vendor on Rows, `Price gap %` of the last 12 months (price_index, filter month >= 2025-12).
5. **Concentration**: Month on Columns, `hhi` line (hhi).

## Dashboard (1200 x 800)
Answer sentence from the README as title; KPI tiles (Northwind share change, Voltaic share, price gap); sheets 1 and 3 on top, 2 and 4 below, 5 and the scorecard on the right.

Style: navy `#051C2C`, blue `#1F40E6`, red `#D1342F` for the entrant, grey for others; action titles on every sheet.
