# Titan BI case study: growth vs margin, FY22 to FY25

Titan's income doubled in three years. Its margin peaked in FY23 and then fell. This project works out where the margin went, using Titan's published accounts.

![Income and EBIT margin](charts/growth_vs_margin.png)

## What this is

A rebuild of my MBA project on BI and decision-making at Titan. The original used simulated survey responses and some simulated company metrics. I left those out. Everything here comes from published figures.

## What I found

| | FY22 | FY23 | FY24 | FY25 |
|---|---|---|---|---|
| Income, ₹ crore | 27,988 | 38,675 | 47,501 | 57,818 |
| EBIT margin | 11.3% | 12.3% | 11.0% | 9.5% |
| Inventory turnover | 1.97x | 2.01x | 2.21x | 2.01x |
| Stores | 2,178 | 2,710 | 3,035 | 3,312 |

1. **Cost of goods took the margin down.** From FY23 to FY25 it cost 3.9 points of margin. Employee, advertising and other costs grew slower than income and gave back 1.2. Depreciation took 0.1, so the net was 1.1.
2. **A one-off explains part of it.** India cut customs duty on gold in July 2024. Titan put the hit at ₹290 crore in Q2 and ₹253 crore in Q3. Without it, FY25 margin is about 10.4%. That's still below FY23.
3. **It's a jewellery story.** Jewellery is about 88% of income. Its margin went from 13.0% to 9.6%. Watches barely moved, 12.3% to 11.9%.
4. **Stock doubled along with sales.** Most of the jump came in FY25, when inventory rose 48% against 22% income growth. Part of that will be the gold price, and these figures can't split price from volume.

![Margin bridge](charts/margin_bridge.png)

![Inventory](charts/inventory.png)

## The dashboard

Power BI, three pages. The third page lists every number and its source.

![Growth vs margin page](charts/dashboard_growth.jpg)

![Where it moved page](charts/dashboard_drivers.jpg)

## Why it matters for BI

A dashboard showing income and store count would have looked great every year. Put margin and inventory next to them and it's a different conversation. That's my take from the exercise. It doesn't prove anything about how Titan runs its own reporting.

## How it's built

- `data/` CSVs taken from the filings, each row with a source ID
- `sql/analysis.sql` all the calculations
- `analysis/run.py` loads the CSVs into SQLite, checks they tie out, runs the SQL, draws the charts
- `excel/` the same analysis with live formulas
- `powerbi/` the dashboard. Open `Titan.pbix`. `Titan.pbip` is the same report as text files, so changes show up in Git

```
pip install -r requirements.txt
python analysis/run.py
```

The script stops if costs don't reconcile to profit or segments don't add up to the total.

## Definitions and limits

- **Income** is total income less bullion sales, the basis Titan reports margins on.
- **EBIT** is profit before tax plus finance costs, before exceptional items. It includes other income.
- **FY22 segment EBIT** is after a ₹54 crore exceptional item, so FY22 segment margins read slightly low.
- **Cost of goods in the bridge** assumes bullion is sold at about cost.
- **Customs duty:** the Q3 figure is for the standalone jewellery business. I've applied it to the consolidated number.
- Four years of annual data shows what happened. It doesn't prove why.

I'm not affiliated with Titan. This isn't investment advice.
