-- name: clean
SELECT deal_id,month,region,segment,product,vendor,price_per_kwh,mwh,mwh*1000*price_per_kwh AS revenue
FROM read_csv_auto('{raw}') WHERE vendor IS NOT NULL AND price_per_kwh>0
QUALIFY row_number() OVER (PARTITION BY deal_id)=1;
-- name: dq
SELECT (SELECT count(*) FROM read_csv_auto('{raw}')) AS raw_rows,(SELECT count(*) FROM clean) AS clean_rows,
 (SELECT count(*) FROM read_csv_auto('{raw}') WHERE price_per_kwh<=0) AS bad_price,(SELECT count(*) FROM read_csv_auto('{raw}') WHERE vendor IS NULL) AS null_vendor;
-- name: share_month
SELECT month,vendor,sum(mwh) AS mwh,sum(revenue) AS revenue,count(*) AS deals,sum(mwh)/sum(sum(mwh)) OVER (PARTITION BY month) AS share FROM clean GROUP BY 1,2 ORDER BY 1,2;
-- name: share_period
SELECT region,segment,vendor,CASE WHEN month<='2024-12' THEN 'before' WHEN month>='2025-12' THEN 'ltm' ELSE 'mid' END AS period,sum(mwh) AS mwh,sum(revenue) AS revenue
FROM clean GROUP BY ALL;
-- name: price_index
WITH ref AS (SELECT month,product,sum(revenue)/sum(mwh*1000) AS mkt_price FROM clean GROUP BY 1,2)
SELECT c.month,c.vendor,sum(c.revenue)/sum(c.mwh*1000*r.mkt_price) AS price_index FROM clean c JOIN ref r USING(month,product) GROUP BY 1,2 ORDER BY 1,2;
-- name: elasticity_cells
WITH ref AS (SELECT month,product,sum(revenue)/sum(mwh*1000) AS mkt_price FROM clean GROUP BY 1,2),
v AS (SELECT c.month,c.region,c.segment,c.vendor,sum(c.mwh) AS mwh,sum(c.revenue)/sum(c.mwh*1000*r.mkt_price) AS pidx FROM clean c JOIN ref r USING(month,product) GROUP BY ALL)
SELECT *,mwh/sum(mwh) OVER (PARTITION BY month,region,segment) AS share FROM v WHERE month BETWEEN '2023-01' AND '2024-12';
-- name: hhi
SELECT month,sum(power(share*100,2)) AS hhi,sum(CASE WHEN share>0.05 THEN 1 ELSE 0 END) AS vendors_over_5pct
FROM (SELECT month,vendor,sum(mwh)/sum(sum(mwh)) OVER (PARTITION BY month) AS share FROM clean GROUP BY 1,2) GROUP BY 1 ORDER BY 1;
