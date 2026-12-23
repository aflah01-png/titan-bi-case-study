-- name: annual_base
-- One row per year. EBIT is before exceptional items and includes other income.
-- Income excludes bullion sales, the basis Titan uses for its own margins.
CREATE VIEW annual_base AS
WITH p AS (
  SELECT fiscal_year,
    SUM(CASE WHEN metric='sale_of_products' THEN value_crore END) AS sales,
    SUM(CASE WHEN metric='other_operating_revenue' THEN value_crore END) AS other_op,
    SUM(CASE WHEN metric='other_income' THEN value_crore END) AS other_inc,
    SUM(CASE WHEN metric='bullion_sales' THEN value_crore END) AS bullion,
    SUM(CASE WHEN metric IN ('cost_of_materials','purchase_of_stock_in_trade','change_in_inventories') THEN value_crore END) AS cogs,
    SUM(CASE WHEN metric='employee_benefits' THEN value_crore END) AS employee,
    SUM(CASE WHEN metric='depreciation' THEN value_crore END) AS depreciation,
    SUM(CASE WHEN metric='advertising' THEN value_crore END) AS advertising,
    SUM(CASE WHEN metric='other_expenses' THEN value_crore END) AS other_exp,
    SUM(CASE WHEN metric='finance_costs' THEN value_crore END) AS finance,
    SUM(CASE WHEN metric='exceptional_items' THEN value_crore END) AS exceptional,
    SUM(CASE WHEN metric='profit_before_tax' THEN value_crore END) AS pbt,
    SUM(CASE WHEN metric='profit_after_tax' THEN value_crore END) AS pat,
    SUM(CASE WHEN metric='closing_inventory' THEN value_crore END) AS inventory
  FROM financials GROUP BY fiscal_year)
SELECT *, sales+other_op AS revenue, sales+other_op+other_inc AS total_income,
  sales+other_op+other_inc-bullion AS income_ex_bullion,
  pbt+finance+exceptional AS ebit FROM p;

-- name: margins
SELECT fiscal_year, income_ex_bullion, ebit, pat,
  ROUND(100.0*income_ex_bullion/LAG(income_ex_bullion) OVER (ORDER BY fiscal_year)-100,1) AS income_growth_pct,
  ROUND(100.0*ebit/income_ex_bullion,2) AS ebit_margin_pct,
  ROUND(100.0*pat/income_ex_bullion,2) AS pat_margin_pct
FROM annual_base WHERE sales IS NOT NULL ORDER BY fiscal_year;

-- name: inventory
-- Cost of goods sold over average inventory, the definition in Titan's filings.
WITH x AS (SELECT fiscal_year, cogs, inventory, LAG(inventory) OVER (ORDER BY fiscal_year) AS opening FROM annual_base)
SELECT fiscal_year, inventory AS closing_inventory, ROUND(2.0*cogs/(inventory+opening),2) AS inventory_turnover,
  ROUND(100.0*inventory/opening-100,1) AS inventory_growth_pct
FROM x WHERE opening IS NOT NULL ORDER BY fiscal_year;

-- name: segments
SELECT s.fiscal_year, s.segment,
  s.income_incl_bullion_crore-CASE WHEN s.segment='Jewellery' THEN b.bullion ELSE 0 END AS income_ex_bullion,
  s.ebit_crore,
  ROUND(100.0*(s.income_incl_bullion_crore-CASE WHEN s.segment='Jewellery' THEN b.bullion ELSE 0 END)/b.income_ex_bullion,1) AS income_share_pct,
  CASE WHEN s.segment<>'Corporate' THEN ROUND(100.0*s.ebit_crore/(s.income_incl_bullion_crore-CASE WHEN s.segment='Jewellery' THEN b.bullion ELSE 0 END),1) END AS ebit_margin_pct
FROM segments s JOIN annual_base b USING(fiscal_year) ORDER BY s.segment, s.fiscal_year;

-- name: margin_bridge
-- FY23 to FY25, percentage points of income ex bullion.
-- Assumes bullion is sold at about cost, so bullion sales come off cost of goods too.
WITH a AS (SELECT * FROM annual_base WHERE fiscal_year='FY23'), z AS (SELECT * FROM annual_base WHERE fiscal_year='FY25')
SELECT 'Cost of goods' AS driver, ROUND(100.0*(a.cogs-a.bullion)/a.income_ex_bullion-100.0*(z.cogs-z.bullion)/z.income_ex_bullion,2) AS effect_pp FROM a,z
UNION ALL SELECT 'Employee costs', ROUND(100.0*a.employee/a.income_ex_bullion-100.0*z.employee/z.income_ex_bullion,2) FROM a,z
UNION ALL SELECT 'Other expenses', ROUND(100.0*a.other_exp/a.income_ex_bullion-100.0*z.other_exp/z.income_ex_bullion,2) FROM a,z
UNION ALL SELECT 'Advertising', ROUND(100.0*a.advertising/a.income_ex_bullion-100.0*z.advertising/z.income_ex_bullion,2) FROM a,z
UNION ALL SELECT 'Depreciation', ROUND(100.0*a.depreciation/a.income_ex_bullion-100.0*z.depreciation/z.income_ex_bullion,2) FROM a,z;

-- name: customs_duty
SELECT b.fiscal_year, b.ebit AS reported_ebit, -SUM(o.ebit_impact_crore) AS duty_loss,
  ROUND(100.0*b.ebit/b.income_ex_bullion,2) AS reported_margin_pct,
  ROUND(100.0*(b.ebit-SUM(o.ebit_impact_crore))/b.income_ex_bullion,2) AS margin_ex_duty_pct
FROM annual_base b JOIN one_offs o USING(fiscal_year) GROUP BY b.fiscal_year;

-- name: stores
SELECT s.fiscal_year, s.stores_at_year_end,
  ROUND(b.income_ex_bullion*2.0/(s.stores_at_year_end+LAG(s.stores_at_year_end) OVER (ORDER BY s.fiscal_year)),2) AS income_per_avg_store_crore
FROM stores s JOIN annual_base b USING(fiscal_year) ORDER BY s.fiscal_year;
