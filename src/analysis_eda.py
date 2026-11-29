"""Exploratory analysis: KPIs, charts (reports/figures) and auto-generated insights (reports/insights.md)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from config import CLEAN, FIGURES, REPORTS, ensure_dirs

sns.set_theme(style="whitegrid")


def save(name):
    plt.tight_layout()
    plt.savefig(FIGURES / name, dpi=150)
    plt.close()


def pareto(df, cat, val, title, fname, color="#2E75B6"):
    d = df.groupby(cat)[val].sum().sort_values(ascending=False)
    cum = d.cumsum() / d.sum() * 100
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.bar(d.index, d.values, color=color)
    ax.set_ylabel(val.replace("_", " ").title())
    ax.tick_params(axis="x", rotation=30)
    ax2 = ax.twinx()
    ax2.plot(d.index, cum.values, color="#C00000", marker="o")
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("Cumulative %")
    ax2.grid(False)
    ax.set_title(title)
    save(fname)
    return d, cum


def main():
    ensure_dirs()
    prod = pd.read_csv(CLEAN / "fact_production.csv", parse_dates=["date"])
    down = pd.read_csv(CLEAN / "fact_downtime.csv", parse_dates=["date"])
    qual = pd.read_csv(CLEAN / "fact_quality.csv", parse_dates=["date"])
    mach = pd.read_csv(CLEAN / "dim_machines.csv")
    inv = pd.read_csv(CLEAN / "inventory.csv")
    sup = pd.read_csv(CLEAN / "supplier_deliveries.csv")
    sname = pd.read_csv(CLEAN / "dim_suppliers.csv")
    names = dict(zip(mach["machine_id"], mach["machine_name"]))

    # ---- KPIs per machine
    p = prod.assign(ideal_min=prod["actual_qty"] * prod["ideal_cycle_sec"] / 60)
    g = p.groupby("machine_id").agg(planned=("planned_minutes", "sum"), run=("run_minutes", "sum"),
                                    ideal=("ideal_min", "sum"), actual=("actual_qty", "sum"), target=("target_qty", "sum"))
    q = qual.groupby("machine_id").agg(good=("good_qty", "sum"), insp=("inspected_qty", "sum"), rej=("rejected_qty", "sum"))
    k = g.join(q)
    k["availability"] = k["run"] / k["planned"] * 100
    k["performance"] = k["ideal"] / k["run"] * 100
    k["quality"] = k["good"] / k["insp"] * 100
    k["oee"] = k["availability"] * k["performance"] * k["quality"] / 10000
    k["target_attainment"] = k["actual"] / k["target"] * 100
    k.index = k.index.map(names)
    k = k.sort_values("oee")
    k[["availability", "performance", "quality", "oee", "target_attainment"]].round(2).to_csv(REPORTS / "kpi_summary.csv")

    plant = {
        "availability": g["run"].sum() / g["planned"].sum() * 100,
        "performance": g["ideal"].sum() / g["run"].sum() * 100,
        "quality": q["good"].sum() / q["insp"].sum() * 100,
        "target_attainment": g["actual"].sum() / g["target"].sum() * 100,
    }
    plant["oee"] = plant["availability"] * plant["performance"] * plant["quality"] / 10000
    pd.Series(plant).round(2).to_csv(REPORTS / "plant_kpis.csv", header=["value"])

    # ---- Charts
    m = prod.groupby("month")[["actual_qty", "target_qty"]].sum()
    ax = m.plot(marker="o", figsize=(8, 4.5), color=["#2E75B6", "#7F7F7F"])
    ax.set_title("Monthly production: actual vs target"); ax.set_ylabel("Units"); save("01_monthly_production_trend.png")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    colors = ["#C00000" if v < 72 else "#2E75B6" for v in k["oee"]]
    ax.barh(k.index, k["oee"], color=colors); ax.axvline(plant["oee"], color="k", ls="--", label=f"Plant OEE {plant['oee']:.1f}%")
    ax.set_title("OEE by machine (%)"); ax.legend(); save("02_oee_by_machine.png")

    mt = prod.groupby("machine_id")[["actual_qty", "target_qty"]].sum(); mt.index = mt.index.map(names)
    mt.plot(kind="bar", figsize=(8, 4.5), color=["#2E75B6", "#BFBFBF"]); plt.xticks(rotation=30)
    plt.title("Target vs actual output by machine"); save("03_target_vs_actual_by_machine.png")

    dr, dcum = pareto(down, "reason", "downtime_minutes", "Downtime Pareto by reason (minutes)", "04_downtime_pareto.png")
    d2 = down.copy(); d2["machine"] = d2["machine_id"].map(names)
    pareto(d2, "machine", "downtime_minutes", "Downtime by machine (minutes)", "05_downtime_by_machine.png", "#ED7D31")
    dfq = qual[qual["rejected_qty"] > 0]
    df_, dfcum = pareto(dfq, "defect_type", "rejected_qty", "Defect Pareto by type (rejected units)", "06_defect_pareto.png", "#C00000")

    qh = qual.assign(machine=qual["machine_id"].map(names)).groupby(["machine", "shift"]).apply(
        lambda x: x["rejected_qty"].sum() / x["inspected_qty"].sum() * 100, include_groups=False).unstack()
    plt.figure(figsize=(7, 4.5)); sns.heatmap(qh, annot=True, fmt=".1f", cmap="Reds"); plt.title("Defect rate % by machine and shift")
    save("07_defect_heatmap_machine_shift.png")

    daily = prod.merge(qual[["date", "shift", "machine_id", "rejected_qty", "inspected_qty"]], on=["date", "shift", "machine_id"])
    daily["defect_rate"] = daily["rejected_qty"] / daily["inspected_qty"] * 100
    r, pval = stats.pearsonr(daily["downtime_minutes"], daily["defect_rate"])
    plt.figure(figsize=(6.5, 4.5)); sns.regplot(data=daily, x="downtime_minutes", y="defect_rate", scatter_kws={"alpha": .25, "s": 10}, line_kws={"color": "red"})
    plt.title(f"Downtime vs defect rate (r = {r:.2f})"); save("08_downtime_vs_defect_scatter.png")
    corr = daily[["actual_qty", "downtime_minutes", "run_minutes", "rejected_qty", "defect_rate"]].corr()
    plt.figure(figsize=(6, 4.5)); sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0); plt.title("Correlation matrix")
    save("09_correlation_heatmap.png")

    inv["coverage_days"] = inv["stock_qty"] / inv["avg_daily_consumption"]
    inv["status"] = np.where(inv["stock_qty"] <= inv["reorder_level"], "Reorder now", np.where(inv["stock_qty"] <= inv["reorder_level"] * 1.25, "Watch", "OK"))
    iv = inv.sort_values("coverage_days")
    plt.figure(figsize=(8, 5)); sns.barplot(data=iv, y="material_name", x="coverage_days", hue="status",
                                            palette={"Reorder now": "#C00000", "Watch": "#ED7D31", "OK": "#2E75B6"}, dodge=False)
    plt.title("Stock coverage (days) by material"); save("10_stock_coverage.png")

    sp = sup.merge(sname, on="supplier_id").groupby("supplier_name").agg(
        deliveries=("po_number", "count"), on_time_pct=("on_time", lambda x: x.mean() * 100),
        avg_delay=("delay_days", "mean"), acceptance=("qty_accepted", "sum"), ordered=("qty_ordered", "sum"))
    sp["acceptance_pct"] = sp["acceptance"] / sp["ordered"] * 100
    sp = sp.sort_values("on_time_pct")
    plt.figure(figsize=(7, 4)); plt.barh(sp.index, sp["on_time_pct"], color="#2E75B6"); plt.title("Supplier on-time delivery %"); save("11_supplier_on_time.png")

    # ---- Auto insights
    worst, best = k.index[0], k.index[-1]
    sh = qual.groupby("shift").apply(lambda x: x["rejected_qty"].sum() / x["inspected_qty"].sum() * 100, include_groups=False)
    topr = dr.index[0]; top2 = dr.index[:2].tolist()
    brk_m = down[down["reason"] == "Breakdown"].groupby("machine_id")["downtime_minutes"].sum().sort_values(ascending=False)
    wm = qh.stack().sort_values(ascending=False)
    low_stock = iv[iv["status"] == "Reorder now"]["material_name"].tolist()
    worst_sup = sp.index[0]
    md = f"""# Auto-generated Insights (from the sample dataset)

> These numbers come from the SAMPLE data. If real company data is used, re-run the pipeline and use the new values.

## Plant KPIs
- OEE **{plant['oee']:.1f}%** (Availability {plant['availability']:.1f}%, Performance {plant['performance']:.1f}%, Quality {plant['quality']:.1f}%)
- Target attainment **{plant['target_attainment']:.1f}%**

## Insights
1. **{worst}** has the lowest OEE ({k.loc[worst, 'oee']:.1f}%) against {best} at {k.loc[best, 'oee']:.1f}%. Availability is its weakest component ({k.loc[worst, 'availability']:.1f}%).
2. **{topr}** causes {dr.iloc[0] / dr.sum() * 100:.1f}% of all downtime minutes ({int(dr.iloc[0]):,} min); the top two reasons ({', '.join(top2)}) cause {dcum.iloc[1]:.1f}%.
3. **{names[brk_m.index[0]]}** has the highest breakdown downtime ({int(brk_m.iloc[0]):,} min), which is the main contributor to its low availability.
4. **{df_.index[0]}** is the most frequent defect type ({df_.iloc[0] / df_.sum() * 100:.1f}% of rejected units); the top two defects account for {dfcum.iloc[1]:.1f}%.
5. **{sh.idxmax()}** has the highest defect rate ({sh.max():.2f}%) against {sh.min():.2f}% in {sh.idxmin()}. Highest machine-shift defect rate: **{wm.index[0][0]} / {wm.index[0][1]}** ({wm.iloc[0]:.2f}%).
6. Downtime and defect rate show a correlation of r = {r:.2f} (p {'< 0.001' if pval < 0.001 else '= ' + format(pval, '.3f')}). This is an association only, not proof of cause.
7. **{len(low_stock)} materials are at or below reorder level**: {', '.join(low_stock) if low_stock else 'none'}.
8. **{worst_sup}** has the lowest on-time delivery ({sp.iloc[0]['on_time_pct']:.1f}%, average delay {sp.iloc[0]['avg_delay']:.1f} days).

## Draft recommendations (to be reviewed with the mentor)
| Area | Recommendation | KPI improved |
|---|---|---|
| Downtime | Preventive maintenance plan for {names[brk_m.index[0]]} focused on breakdown causes | Availability, OEE |
| Quality | Add an in-process inspection check for {df_.index[0]} on the worst machine-shift combination | FPY, defect rate |
| Quality | Review operator practice and tool condition on {sh.idxmax()} | Defect rate |
| Inventory | Raise reorder levels / place orders for: {', '.join(low_stock) if low_stock else 'n/a'} | Stock-out risk |
| Supplier | Agree delivery targets with {worst_sup} and track weekly | On-time delivery % |
"""
    # what-if
    dt_total = down["downtime_minutes"].sum()
    saved = down[down["reason"] == topr]["downtime_minutes"].sum() * 0.25
    new_av = (g["run"].sum() + saved) / g["planned"].sum() * 100
    new_oee = new_av * plant["performance"] * plant["quality"] / 10000
    md += f"\n## What-if estimate\nIf '{topr}' downtime is reduced by 25% ({saved:,.0f} min), plant availability rises from {plant['availability']:.1f}% to about {new_av:.1f}% and OEE from {plant['oee']:.1f}% to about {new_oee:.1f}% (assumption-based estimate).\n"
    (REPORTS / "insights.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
