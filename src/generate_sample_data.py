"""Generate a realistic SAMPLE (synthetic) manufacturing dataset with deliberate data-quality problems.

Used because real company data is confidential. Replace the files in data/raw with real exports
that follow docs/data_dictionary.md and the rest of the pipeline works unchanged.
"""
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from config import RAW, ensure_dirs

rng = np.random.default_rng(42)
random.seed(42)

START = datetime(2026, 4, 1)
DAYS = 180
PLANNED_MIN = 450  # minutes available per shift after breaks

machines = pd.DataFrame({
    "machine_id": ["M01", "M02", "M03", "M04", "M05", "M06"],
    "machine_name": ["CNC Lathe 1", "CNC Lathe 2", "CNC Milling 1", "VMC 1", "Press 1", "Assembly Line 1"],
    "machine_type": ["Turning", "Turning", "Milling", "Machining", "Pressing", "Assembly"],
})
products = pd.DataFrame({
    "product_id": ["P01", "P02", "P03", "P04", "P05"],
    "product_name": ["Shaft", "Bracket", "Gear Housing", "Flange", "Valve Body"],
    "ideal_cycle_sec": [40, 55, 90, 70, 110],
})
shifts = {"Shift 1": 6, "Shift 2": 14, "Shift 3": 22}

REASONS = ["Breakdown", "Tool Change", "Setup/Changeover", "Material Shortage",
           "Power Failure", "Operator Absence", "Quality Check"]
BASE_W = np.array([0.30, 0.20, 0.15, 0.12, 0.05, 0.05, 0.13])
DEFECTS = ["Dimension Error", "Surface Scratch", "Crack", "Burr", "Porosity"]
DEFECT_W = {
    "M01": [0.50, 0.15, 0.10, 0.15, 0.10], "M02": [0.45, 0.20, 0.10, 0.15, 0.10],
    "M03": [0.15, 0.10, 0.10, 0.55, 0.10], "M04": [0.20, 0.10, 0.45, 0.15, 0.10],
    "M05": [0.10, 0.60, 0.10, 0.10, 0.10], "M06": [0.20, 0.20, 0.10, 0.10, 0.40],
}
DT_FACTOR = {"M01": 1.0, "M02": 0.9, "M03": 1.9, "M04": 1.0, "M05": 1.2, "M06": 0.8}


def build_core():
    prod_rows, dt_rows, q_rows = [], [], []
    batch = 1
    for d in range(DAYS):
        day = START + timedelta(days=d)
        if day.weekday() == 6:  # Sunday off
            continue
        for mi, m in machines.iterrows():
            mid = m["machine_id"]
            for si, (sname, shour) in enumerate(shifts.items()):
                prod = products.iloc[(d + mi + si) % len(products)]
                cycle = int(prod["ideal_cycle_sec"])
                n_ev = rng.poisson(0.9 * DT_FACTOR[mid])
                total_dt = 0
                w = BASE_W.copy()
                if mid == "M03":
                    w[0] *= 2.2
                w = w / w.sum()
                for _ in range(n_ev):
                    reason = str(rng.choice(REASONS, p=w))
                    dur = float(rng.gamma(2.0, 14.0 * (1.8 if reason == "Breakdown" else 1.0)))
                    dur = int(max(5, min(dur, 150)))
                    if total_dt + dur > 300:
                        break
                    off = int(rng.integers(0, PLANNED_MIN - dur))
                    st = day + timedelta(hours=shour, minutes=off)
                    dt_rows.append({"date": day, "shift": sname, "machine_name": m["machine_name"],
                                    "start_time": st, "end_time": st + timedelta(minutes=dur), "reason": reason})
                    total_dt += dur
                run = PLANNED_MIN - total_dt
                perf = float(np.clip(rng.normal(0.84 if si == 2 else 0.88, 0.05), 0.6, 0.98))
                actual = int(run * 60 / cycle * perf)
                target = int(PLANNED_MIN * 60 / cycle * 0.83)
                rate = 0.03 + (0.02 if si == 2 else 0) + (0.015 if mid == "M05" else 0) + 0.0004 * total_dt
                rej = int(rng.binomial(actual, min(rate, 0.3)))
                dtype = str(rng.choice(DEFECTS, p=DEFECT_W[mid])) if rej > 0 else "None"
                prod_rows.append({"date": day, "shift": sname, "machine_name": m["machine_name"],
                                  "product_name": prod["product_name"], "planned_minutes": PLANNED_MIN,
                                  "ideal_cycle_sec": cycle, "target_qty": target, "actual_qty": actual})
                q_rows.append({"batch_id": f"B{batch:05d}", "date": day, "shift": sname,
                               "machine_name": m["machine_name"], "product_name": prod["product_name"],
                               "inspected_qty": actual, "rejected_qty": rej, "defect_type": dtype})
                batch += 1
    return pd.DataFrame(prod_rows), pd.DataFrame(dt_rows), pd.DataFrame(q_rows)


def build_inventory_suppliers():
    suppliers = pd.DataFrame({"supplier_id": ["S1", "S2", "S3", "S4"],
                              "supplier_name": ["Sri Steel Traders", "Kovai Metals", "Salem Alloys", "Precision Fasteners"],
                              "avg_delay": [0.3, 3.2, 1.0, 0.1]})
    materials = ["Steel Rod 20mm", "Steel Rod 32mm", "Aluminium Bar", "Brass Sheet", "Cast Iron Block", "Alloy Steel Billet",
                 "Hex Bolt M10", "Bearing 6204", "Cutting Oil", "Carbide Insert", "Packing Carton", "Paint Primer"]
    inv = []
    for i, name in enumerate(materials):
        daily = float(rng.integers(8, 90))
        reorder = int(daily * rng.integers(6, 12))
        stock = int(reorder * rng.choice([0.4, 0.7, 1.3, 2.0, 3.5], p=[0.17, 0.17, 0.3, 0.2, 0.16]))
        last_move = datetime(2026, 9, 27) - timedelta(days=int(rng.choice([1, 2, 3, 5, 9, 70, 95], p=[.25, .2, .2, .15, .1, .05, .05])))
        inv.append({"material_id": f"MT{i+1:02d}", "material_name": name, "supplier_id": suppliers["supplier_id"].iloc[i % 4],
                    "stock_qty": stock, "reorder_level": reorder, "avg_daily_consumption": daily, "last_movement_date": last_move})
    deliveries = []
    for k in range(320):
        sup = suppliers.iloc[int(rng.integers(0, 4))]
        po = START + timedelta(days=int(rng.integers(0, 170)))
        promised = po + timedelta(days=int(rng.integers(5, 15)))
        delay = int(round(rng.normal(sup["avg_delay"], 1.5)))
        ordered = int(rng.integers(100, 2000))
        acc = int(ordered * float(np.clip(rng.normal(0.985 if sup["supplier_id"] != "S2" else 0.95, 0.02), 0.8, 1)))
        deliveries.append({"po_number": f"PO{1000+k}", "supplier_id": sup["supplier_id"],
                           "material_id": f"MT{int(rng.integers(1, 13)):02d}", "po_date": po, "promised_date": promised,
                           "delivery_date": promised + timedelta(days=delay), "qty_ordered": ordered, "qty_accepted": acc})
    return suppliers.drop(columns="avg_delay"), pd.DataFrame(inv), pd.DataFrame(deliveries)


def variant(name, p=0.05):
    if rng.random() > p:
        return name
    return random.choice([name.lower(), name.upper() + " ", name.replace(" ", "-"), " " + name])


def messy_date(s):
    return s.strftime("%d/%m/%Y") if rng.random() < 0.2 else s.strftime("%Y-%m-%d")


def make_dirty(df, date_col="date", name_cols=(), qty_col=None, extra=None):
    df = df.copy()
    df[date_col] = df[date_col].apply(messy_date)
    for c in name_cols:
        df[c] = df[c].apply(variant)
    if qty_col:
        n = len(df)
        df.loc[df.sample(int(n * 0.015), random_state=1).index, qty_col] = np.nan
        neg = df.sample(6, random_state=2).index
        df.loc[neg, qty_col] = -df.loc[neg, qty_col].abs().fillna(100)
        big = df.sample(4, random_state=3).index
        df.loc[big, qty_col] = df.loc[big, qty_col].abs().fillna(100) * 10
    if extra:
        df = extra(df)
    dups = df.sample(int(len(df) * 0.01), random_state=4)
    return pd.concat([df, dups], ignore_index=True).sample(frac=1, random_state=5).reset_index(drop=True)


def main():
    ensure_dirs()
    prod, dt, q = build_core()
    suppliers, inv, deliv = build_inventory_suppliers()

    machines.to_csv(RAW / "machines.csv", index=False)
    products.to_csv(RAW / "products.csv", index=False)
    suppliers.to_csv(RAW / "suppliers.csv", index=False)

    make_dirty(prod, name_cols=("machine_name", "product_name"), qty_col="actual_qty").to_csv(RAW / "production_log.csv", index=False)

    def dt_extra(df):
        df["start_time"] = df["start_time"].dt.strftime("%Y-%m-%d %H:%M")
        df["end_time"] = df["end_time"].dt.strftime("%Y-%m-%d %H:%M")
        df.loc[df.sample(int(len(df) * 0.03), random_state=6).index, "reason"] = np.nan
        df["reason"] = df["reason"].apply(lambda x: x if (not isinstance(x, str) or rng.random() > 0.06) else x.upper())
        return df
    make_dirty(dt, name_cols=("machine_name",), extra=dt_extra).to_csv(RAW / "downtime_register.csv", index=False)

    def q_extra(df):
        idx = df[df["rejected_qty"] > 0].sample(25, random_state=7).index
        df.loc[idx, "defect_type"] = np.nan
        return df
    make_dirty(q, name_cols=("machine_name", "product_name"), extra=q_extra).to_csv(RAW / "quality_inspection.csv", index=False)

    inv["last_movement_date"] = inv["last_movement_date"].dt.strftime("%Y-%m-%d")
    inv.to_csv(RAW / "inventory_ledger.csv", index=False)
    for c in ("po_date", "promised_date", "delivery_date"):
        deliv[c] = deliv[c].dt.strftime("%Y-%m-%d")
    deliv.to_csv(RAW / "supplier_deliveries.csv", index=False)
    print("Sample raw data written to", RAW)


if __name__ == "__main__":
    main()
