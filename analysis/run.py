"""Load the CSVs into SQLite, check they reconcile, run sql/analysis.sql, write outputs and charts.
Usage: python analysis/run.py   (needs pandas and matplotlib)"""
import re, sqlite3
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parents[1]
con = sqlite3.connect(":memory:")
for t in ("financials", "segments", "stores", "one_offs", "sources"):
    pd.read_csv(R / f"data/{t}.csv").to_sql(t, con, index=False)

blocks = re.split(r"^-- name: (\w+)\n", (R / "sql/analysis.sql").read_text(), flags=re.M)[1:]
Q = dict(zip(blocks[::2], blocks[1::2]))
con.executescript(Q.pop("annual_base"))

# --- reconciliation: stop if the inputs do not tie out (1 crore tolerance for rounding) ---
b = pd.read_sql("SELECT * FROM annual_base WHERE sales IS NOT NULL", con, index_col="fiscal_year")
f = pd.read_csv(R / "data/financials.csv").pivot(index="metric", columns="fiscal_year", values="value_crore")
s = pd.read_csv(R / "data/segments.csv").groupby("fiscal_year")[["income_incl_bullion_crore", "ebit_crore"]].sum()
costs = b[["cogs", "employee", "depreciation", "advertising", "other_exp", "finance"]].sum(axis=1)
checks = {
    "income - costs - exceptional = PBT": b.total_income - costs + f.loc["share_of_associate", b.index] - b.exceptional - b.pbt,
    "PBT - tax = PAT": b.pbt - f.loc["tax", b.index] - b.pat,
    "segment income = total income": s.income_incl_bullion_crore - b.total_income,
    "segment EBIT = EBIT after exceptional": s.ebit_crore - (b.ebit - b.exceptional),
}
for name, diff in checks.items():
    assert (diff.abs() <= 1).all(), f"{name} fails: {diff.to_dict()}"
    print("ok  ", name)

(R / "outputs").mkdir(exist_ok=True); (R / "charts").mkdir(exist_ok=True)
D = {}
for name, sql in Q.items():
    D[name] = pd.read_sql(sql, con)
    D[name].to_csv(R / f"outputs/{name}.csv", index=False)
    print(f"\n{name}\n{D[name].to_string(index=False)}")

# --- charts ---
BLUE, RED, INK, MUTE, GRID = "#257de0", "#ec4647", "#191919", "#666666", "#e5e5e5"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
    "xtick.color": MUTE, "ytick.color": MUTE, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})
def clean(ax): ax.tick_params(length=0); ax.set_yticks([])

m = D["margins"]
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
ax[0].bar(m.fiscal_year, m.income_ex_bullion, width=.45, color=BLUE)
for i, v in enumerate(m.income_ex_bullion): ax[0].text(i, v + 900, f"{v:,.0f}", ha="center")
ax[0].set_title("Income, ₹ crore, excluding bullion", loc="left", fontsize=11)
ax[1].plot(m.fiscal_year, m.ebit_margin_pct, color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=2)
for i, v in enumerate(m.ebit_margin_pct): ax[1].text(i, v + .45, f"{v:.1f}%", ha="center")
ax[1].set_ylim(0, 15); ax[1].set_xlim(-.4, 3.4); ax[1].set_title("EBIT margin, before exceptional items", loc="left", fontsize=11)
for a in ax: clean(a)
fig.suptitle("Titan's income doubled in three years. Its margin peaked in FY23.", x=.02, ha="left", fontsize=14, weight="bold")
fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(R / "charts/growth_vs_margin.png", dpi=160); plt.close(fig)

br = D["margin_bridge"]; mm = m.set_index("fiscal_year").ebit_margin_pct
fig, ax = plt.subplots(figsize=(10, 4.4)); run = mm["FY23"]
ax.bar(0, run, width=.5, color="#8a8a8a"); ax.text(0, run + .2, f"{run:.1f}%", ha="center")
for i, r in enumerate(br.itertuples(), 1):
    ax.bar(i, abs(r.effect_pp), bottom=min(run, run + r.effect_pp), width=.5, color=BLUE if r.effect_pp > 0 else RED)
    ax.text(i, max(run, run + r.effect_pp) + .2, f"{r.effect_pp:+.1f}".replace("-", "−"), ha="center"); run += r.effect_pp
ax.bar(6, mm["FY25"], width=.5, color="#8a8a8a"); ax.text(6, mm["FY25"] + .2, f"{mm['FY25']:.1f}%", ha="center")
ax.set_xticks(range(7), ["FY23\nmargin", *[d.replace(" ", "\n") for d in br.driver], "FY25\nmargin"]); clean(ax)
ax.set_title("Cost of goods took the margin down. Overheads gave a little back.", loc="left", fontsize=14, weight="bold", pad=24)
ax.text(0, 1.03, "EBIT margin bridge, percentage points of income excluding bullion", transform=ax.transAxes, color=MUTE)
fig.tight_layout(); fig.savefig(R / "charts/margin_bridge.png", dpi=160); plt.close(fig)

inv = D["inventory"]
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
ax[0].bar(inv.fiscal_year, inv.closing_inventory, width=.45, color=BLUE)
for i, v in enumerate(inv.closing_inventory): ax[0].text(i, v + 450, f"{v:,.0f}", ha="center")
ax[0].set_title("Closing inventory, ₹ crore", loc="left", fontsize=11)
ax[1].plot(inv.fiscal_year, inv.inventory_turnover, color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=2)
for i, v in enumerate(inv.inventory_turnover): ax[1].text(i, v + .1, f"{v:.2f}x", ha="center")
ax[1].set_ylim(0, 3); ax[1].set_xlim(-.4, 3.4); ax[1].set_title("Inventory turnover, on average inventory", loc="left", fontsize=11)
for a in ax: clean(a)
fig.suptitle("Stock doubled too, so turnover ended roughly where it started.", x=.02, ha="left", fontsize=14, weight="bold")
fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(R / "charts/inventory.png", dpi=160); plt.close(fig)
