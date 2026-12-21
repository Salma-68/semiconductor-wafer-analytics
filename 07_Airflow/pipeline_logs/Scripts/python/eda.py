"""Day 6: exploratory data analysis on the full 6-month dataset.

Reads  : the 9 CSV files in wafer_datasets (the clean star-schema data)
Writes : eda_charts/*.png and eda_summary.csv
Setup  : pip install pandas matplotlib numpy
Run    : python eda.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---- EDIT THIS ----
DATA_DIR = "C:/Users/salma/Downloads/SEMICONDUCTOR PROJECT/wafer_datasets_v2/wafer_datasets"
CHART_DIR = "eda_charts"
# -------------------
os.makedirs(CHART_DIR, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110})
BLUE, RED, GREY = "#2563EB", "#DC2626", "#9CA3AF"

fw = pd.read_csv(f"{DATA_DIR}/fact_wafer_production.csv", parse_dates=["release_timestamp", "completion_timestamp", "planned_completion_date"])
fd = pd.read_csv(f"{DATA_DIR}/fact_defect_inspection.csv"); fe = pd.read_csv(f"{DATA_DIR}/fact_equipment_event.csv", parse_dates=["event_start", "event_end"])
fs = pd.read_csv(f"{DATA_DIR}/fact_sensor_reading.csv", parse_dates=["timestamp"])
dd = pd.read_csv(f"{DATA_DIR}/dim_date.csv"); dp = pd.read_csv(f"{DATA_DIR}/dim_product.csv")
de = pd.read_csv(f"{DATA_DIR}/dim_equipment.csv"); df_ = pd.read_csv(f"{DATA_DIR}/dim_defect.csv")
S = []   # summary rows: (topic, item, value)
def add(topic, item, value): S.append((topic, item, value))

w = fw.merge(dp, on="product_key").merge(de, on="equipment_key").merge(dd[["date_key", "date", "shift"]], on="date_key")
def yld(g): return g.good_units.sum() / g.units_in.sum() * 100

# ---------- 1. overview ----------
final = yld(w); fpy = w.first_pass_good_units.sum() / w.units_in.sum() * 100
add("Overview", "Wafers", len(w)); add("Overview", "Lots", w.lot_id.nunique())
add("Overview", "Date range", f"{w.date.min()} to {w.date.max()}")
add("Overview", "Final yield %", round(final, 2)); add("Overview", "First pass yield %", round(fpy, 2))
add("Overview", "Scrap rate %", round(100 - final, 2)); add("Overview", "Average cycle time (min)", round(w.cycle_minutes.mean(), 1))

# ---------- 2. yield by product ----------
yp = w.groupby(["product", "technology_node"]).apply(yld, include_groups=False).sort_values().reset_index(name="yield_pct")
fig, ax = plt.subplots(figsize=(9, 5)); cols = [RED if i < 3 else BLUE for i in range(len(yp))]
ax.barh(yp["product"], yp.yield_pct, color=cols); ax.set_xlim(yp.yield_pct.min() - 3, 100); ax.set_xlabel("Final yield %"); ax.set_title("Final yield by product (3 lowest in red)")
for i, v in enumerate(yp.yield_pct): ax.text(v + .1, i, f"{v:.1f}", va="center", fontsize=8)
fig.tight_layout(); fig.savefig(f"{CHART_DIR}/01_yield_by_product.png"); plt.close(fig)
for r in yp.head(3).itertuples(): add("Yield by product (lowest 3)", r.product, round(r.yield_pct, 2))
add("Yield by product", "Highest", f"{yp.iloc[-1]['product']} ({yp.iloc[-1].yield_pct:.2f}%)")

# ---------- 3. yield by equipment ----------
ye = w.groupby(["equipment", "process_stage"]).apply(yld, include_groups=False).sort_values().reset_index(name="yield_pct")
fig, ax = plt.subplots(figsize=(10, 5)); cols = [RED if i < 5 else BLUE for i in range(len(ye))]
ax.bar(ye.equipment, ye.yield_pct, color=cols); ax.set_ylim(ye.yield_pct.min() - 3, 100); ax.set_ylabel("Final yield %")
ax.set_title("Final yield by tool (5 lowest in red)"); plt.setp(ax.get_xticklabels(), rotation=90, fontsize=8)
fig.tight_layout(); fig.savefig(f"{CHART_DIR}/02_yield_by_equipment.png"); plt.close(fig)
for r in ye.head(5).itertuples(): add("Yield by tool (lowest 5)", f"{r.equipment} ({r.process_stage})", round(r.yield_pct, 2))
add("Yield by tool", "Median tool yield %", round(ye.yield_pct.median(), 2))

# ---------- 4. product x process stage heat map ----------
hm = w.groupby(["product", "process_stage"]).apply(yld, include_groups=False).unstack()
fig, ax = plt.subplots(figsize=(9, 6)); im = ax.imshow(hm.values, cmap="RdYlGn", aspect="auto")
ax.set_xticks(range(len(hm.columns))); ax.set_xticklabels(hm.columns, rotation=30, ha="right"); ax.set_yticks(range(len(hm.index))); ax.set_yticklabels(hm.index)
for i in range(hm.shape[0]):
    for j in range(hm.shape[1]): ax.text(j, i, f"{hm.values[i, j]:.0f}", ha="center", va="center", fontsize=7)
fig.colorbar(im, label="Final yield %"); ax.set_title("Yield heat map: product x process stage"); fig.tight_layout(); fig.savefig(f"{CHART_DIR}/03_heatmap_product_stage.png"); plt.close(fig)
ys = w.groupby("process_stage").apply(yld, include_groups=False).sort_values()
add("Yield by process stage", "Lowest", f"{ys.index[0]} ({ys.iloc[0]:.2f}%)"); add("Yield by process stage", "Highest", f"{ys.index[-1]} ({ys.iloc[-1]:.2f}%)")

# ---------- 5. defect Pareto ----------
dfm = fd.merge(df_, on="defect_key", suffixes=("_insp", ""))
par = dfm.groupby("defect_type").defect_count.sum().sort_values(ascending=False); cum = par.cumsum() / par.sum() * 100
fig, ax = plt.subplots(figsize=(10, 5)); ax.bar(par.index, par.values, color=BLUE); ax.set_ylabel("Defect count"); plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
ax2 = ax.twinx(); ax2.plot(par.index, cum.values, color=RED, marker="o"); ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative %"); ax2.axhline(80, color=GREY, ls="--"); ax2.spines["right"].set_visible(True)
ax.set_title("Defect Pareto by defect type"); fig.tight_layout(); fig.savefig(f"{CHART_DIR}/04_defect_pareto.png"); plt.close(fig)
n80 = int((cum < 80).sum() + 1)
add("Defects", "Total defects", int(par.sum())); add("Defects", "Types that make up 80% of defects", n80)
for k, v in par.head(3).items(): add("Defects (top 3 types)", k, f"{int(v)} ({v / par.sum() * 100:.1f}%)")
sev = dfm.groupby("severity").defect_count.sum().reindex(["Critical", "High", "Medium", "Low"]); add("Defects", "Critical + High share %", round((sev["Critical"] + sev["High"]) / sev.sum() * 100, 1))
cat = dfm.groupby("category").defect_count.sum().sort_values(ascending=False); add("Defects", "Top category", f"{cat.index[0]} ({cat.iloc[0] / cat.sum() * 100:.1f}%)")

# ---------- 6. downtime, MTBF, MTTR ----------
unp = fe[fe.event_type == "Unplanned Failure"]
tool = unp.groupby("equipment_key").agg(failures=("event_id", "count"), downtime_min=("downtime_minutes", "sum")).reindex(de.equipment_key).fillna(0)
tool = tool.join(de.set_index("equipment_key")[["equipment", "process_stage"]])
hours = (w.completion_timestamp.max() - w.completion_timestamp.min()).total_seconds() / 3600
tool["mtbf_h"] = np.where(tool.failures > 0, (hours - tool.downtime_min / 60) / tool.failures, np.nan); tool["mttr_h"] = np.where(tool.failures > 0, tool.downtime_min / tool.failures / 60, np.nan)
top = tool.sort_values("downtime_min", ascending=False).head(10)
fig, ax = plt.subplots(figsize=(9, 5)); ax.barh(top.equipment[::-1], (top.downtime_min / 60)[::-1], color=[RED if i < 5 else BLUE for i in range(10)][::-1])
ax.set_xlabel("Unplanned downtime (hours)"); ax.set_title("Top 10 tools by unplanned downtime"); fig.tight_layout(); fig.savefig(f"{CHART_DIR}/05_downtime_by_tool.png"); plt.close(fig)
add("Equipment", "Unplanned failures", int(tool.failures.sum())); add("Equipment", "Unplanned downtime (hours)", round(tool.downtime_min.sum() / 60, 1))
add("Equipment", "Overall MTBF (hours)", round((hours * len(tool) - tool.downtime_min.sum() / 60) / tool.failures.sum(), 1)); add("Equipment", "Overall MTTR (hours)", round(tool.downtime_min.sum() / tool.failures.sum() / 60, 2))
for r in top.head(5).itertuples(): add("Downtime (top 5 tools)", f"{r.equipment} ({r.process_stage})", f"{r.failures} failures, {r.downtime_min / 60:.1f} h, MTBF {r.mtbf_h:.0f} h, MTTR {r.mttr_h:.1f} h")
bad_y = set(ye.head(5).equipment); bad_d = set(top.head(5).equipment); add("Equipment", "Tools in both lowest-yield 5 and highest-downtime 5", ", ".join(sorted(bad_y & bad_d)) or "none")
fc = unp.groupby("failure_code").downtime_minutes.agg(["count", "sum"]).sort_values("sum", ascending=False)
fig, ax = plt.subplots(figsize=(9, 5)); ax.bar(fc.index[:10], fc["sum"].head(10) / 60, color=BLUE); plt.setp(ax.get_xticklabels(), rotation=45, ha="right"); ax.set_ylabel("Downtime (hours)"); ax.set_title("Failure-code Pareto (top 10 by downtime)")
fig.tight_layout(); fig.savefig(f"{CHART_DIR}/06_failure_code_pareto.png"); plt.close(fig)
add("Equipment", "Top failure code by downtime", f"{fc.index[0]} ({fc['sum'].iloc[0] / 60:.1f} h)")

# ---------- 7. shift, fab area, day ----------
ysh = w.groupby("shift").apply(yld, include_groups=False); yfa = w.groupby("fab_area").apply(yld, include_groups=False)
fig, axs = plt.subplots(1, 2, figsize=(10, 4)); axs[0].bar(ysh.index, ysh.values, color=BLUE); axs[0].set_ylim(ysh.min() - 2, ysh.max() + 1); axs[0].set_title("Yield % by shift")
axs[1].bar(yfa.index, yfa.values, color=BLUE); axs[1].set_ylim(yfa.min() - 2, yfa.max() + 1); axs[1].set_title("Yield % by fab area"); plt.setp(axs[1].get_xticklabels(), rotation=20, ha="right")
fig.tight_layout(); fig.savefig(f"{CHART_DIR}/07_yield_by_shift_fab.png"); plt.close(fig)
for k, v in ysh.items(): add("Yield by shift", f"Shift {k}", round(v, 2))
add("Yield by fab area", "Range", f"{yfa.min():.2f}% to {yfa.max():.2f}%")
daily = w.groupby("date").agg(wafers=("wafer_id", "count")).reset_index(); daily["date"] = pd.to_datetime(daily.date)
fig, ax = plt.subplots(figsize=(10, 4)); ax.plot(daily.date, daily.wafers, color=GREY, lw=.8); ax.plot(daily.date, daily.wafers.rolling(7).mean(), color=BLUE, lw=2, label="7-day average")
ax.set_ylabel("Wafers completed per day"); ax.set_title("Daily throughput"); ax.legend(); fig.tight_layout(); fig.savefig(f"{CHART_DIR}/08_daily_throughput.png"); plt.close(fig)
add("Throughput", "Average wafers per day", round(daily.wafers.mean(), 1)); add("Throughput", "Busiest / quietest day", f"{daily.wafers.max()} / {daily.wafers.min()}")

# ---------- 8. cycle time ----------
fig, ax = plt.subplots(figsize=(9, 4.5))
for node, g in w.groupby("technology_node"): ax.hist(g.cycle_minutes, bins=40, alpha=.5, label=node)
ax.set_xlabel("Cycle time (minutes)"); ax.set_ylabel("Wafers"); ax.set_title("Cycle-time distribution by technology node"); ax.legend(); fig.tight_layout(); fig.savefig(f"{CHART_DIR}/09_cycle_time.png"); plt.close(fig)
ct = w.groupby("technology_node").cycle_minutes.mean().sort_values(); add("Cycle time", "Fastest node", f"{ct.index[0]} ({ct.iloc[0]:.0f} min)"); add("Cycle time", "Slowest node", f"{ct.index[-1]} ({ct.iloc[-1]:.0f} min)")
bn = w.groupby("process_stage").cycle_minutes.mean().sort_values(ascending=False); add("Cycle time", "Slowest process stage", f"{bn.index[0]} ({bn.iloc[0]:.0f} min)")

# ---------- 9. sensors before failures ----------
base = fs.groupby("equipment_key")[["temperature", "vibration"]].median()
rows = []
for ev in unp.itertuples():
    r = fs[(fs.equipment_key == ev.equipment_key) & (fs.timestamp < ev.event_start) & (fs.timestamp >= ev.event_start - pd.Timedelta(hours=48))].copy()
    r["h"] = (ev.event_start - r.timestamp).dt.total_seconds() / 3600; r["dt"] = r.temperature - base.loc[ev.equipment_key, "temperature"]; r["dv"] = r.vibration - base.loc[ev.equipment_key, "vibration"]
    rows.append(r[["h", "dt", "dv"]])
pre = pd.concat(rows); pre = pre[pre.h < 48]; pre["bin"] = (pre.h // 6 * 6).astype(int); g = pre.groupby("bin")[["dt", "dv"]].mean().sort_index(ascending=False)
fig, axs = plt.subplots(1, 2, figsize=(11, 4)); labs = [f"{b}-{b + 6}h" for b in g.index]
axs[0].plot(labs, g.dt, marker="o", color=RED); axs[0].set_title("Temperature above tool baseline (C)"); axs[1].plot(labs, g.dv, marker="o", color=RED); axs[1].set_title("Vibration above tool baseline (mm/s)")
for a in axs: a.set_xlabel("Time before unplanned failure"); plt.setp(a.get_xticklabels(), rotation=45)
fig.suptitle("Sensor drift before unplanned failures", y=1.02); fig.tight_layout(); fig.savefig(f"{CHART_DIR}/10_sensors_before_failure.png", bbox_inches="tight"); plt.close(fig)
add("Sensors", "Temperature rise 0-6 h before failure vs baseline (C)", round(g.dt.loc[0], 2)); add("Sensors", "Vibration rise 0-6 h before failure vs baseline (mm/s)", round(g.dv.loc[0], 2))
add("Sensors", "Temperature rise 24-48 h before failure (C)", round(g.dt.loc[[24, 30, 36, 42]].mean(), 2))

# ---------- 10. delivery ----------
lot = w.groupby("lot_id").agg(done=("completion_timestamp", "max"), plan=("planned_completion_date", "first"), prod=("product", "first")).reset_index()
lot["on_time"] = lot.done.dt.normalize() <= lot.plan; ot = lot.on_time.mean() * 100
add("Delivery", "Lots", len(lot)); add("Delivery", "On-time completion %", round(ot, 1))
lp = lot.groupby("prod").on_time.mean().sort_values() * 100; add("Delivery", "Lowest on-time product", f"{lp.index[0]} ({lp.iloc[0]:.1f}%)")

out = pd.DataFrame(S, columns=["topic", "item", "value"]); out.to_csv("eda_summary.csv", index=False)
print(out.to_string(index=False)); print(f"\nCharts saved in {CHART_DIR}/")
