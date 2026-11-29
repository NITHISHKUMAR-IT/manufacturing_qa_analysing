"""Clean the raw files in data/raw and write analysis-ready tables to data/cleaned.

Steps (each logged to reports/cleaning_log.txt):
  1. Standardise machine / product / shift / reason labels
  2. Convert dates and time stamps to proper types
  3. Remove duplicate records
  4. Treat negative values and outliers (IQR rule), fill missing values
  5. Derive downtime minutes, run minutes, month, week and quality fields
"""
import re

import numpy as np
import pandas as pd

from config import CLEAN, RAW, REPORTS, ensure_dirs

LOG = []


def log(msg):
    LOG.append(msg)
    print(msg)


def key(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def parse_dates(s):
    s = s.astype(str).str.strip()
    iso = s.str.match(r"^\d{4}-")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    out[iso] = pd.to_datetime(s[iso], format="%Y-%m-%d")
    out[~iso] = pd.to_datetime(s[~iso], format="%d/%m/%Y")
    return out


def add_calendar(df):
    df["month"] = df["date"].dt.strftime("%Y-%m")
    iso = df["date"].dt.isocalendar()
    df["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    return df


def clean_production(machines, products):
    df = pd.read_csv(RAW / "production_log.csv")
    log(f"[production] raw rows: {len(df)}")
    mk = dict(zip(machines["machine_name"].map(key), machines["machine_id"]))
    pk = dict(zip(products["product_name"].map(key), products["product_id"]))
    df["machine_id"] = df["machine_name"].map(key).map(mk)
    df["product_id"] = df["product_name"].map(key).map(pk)
    df["shift"] = df["shift"].str.strip().str.title()
    df["date"] = parse_dates(df["date"])
    log(f"[production] labels standardised, mixed date formats converted, unmapped machines: {df['machine_id'].isna().sum()}")

    n = len(df)
    df = df.drop_duplicates(subset=["date", "shift", "machine_id", "product_id", "target_qty", "actual_qty"])
    df = df.drop_duplicates(subset=["date", "shift", "machine_id"])
    log(f"[production] duplicate rows removed: {n - len(df)}")

    neg = df["actual_qty"] < 0
    log(f"[production] negative quantities set to missing: {int(neg.sum())}")
    df.loc[neg, "actual_qty"] = np.nan

    grp = df.groupby(["machine_id", "product_id"])["actual_qty"]
    q1, q3 = grp.transform(lambda x: x.quantile(0.25)), grp.transform(lambda x: x.quantile(0.75))
    upper = q3 + 3 * (q3 - q1)
    out = df["actual_qty"] > upper
    log(f"[production] outliers above IQR upper fence set to missing: {int(out.sum())}")
    df.loc[out, "actual_qty"] = np.nan

    miss = int(df["actual_qty"].isna().sum())
    df["actual_qty"] = df["actual_qty"].fillna(grp.transform("median")).round().astype(int)
    log(f"[production] missing actual_qty filled with machine-product median: {miss}")

    df = add_calendar(df)
    return df.reset_index(drop=True)


def clean_downtime(machines):
    df = pd.read_csv(RAW / "downtime_register.csv")
    log(f"[downtime] raw rows: {len(df)}")
    mk = dict(zip(machines["machine_name"].map(key), machines["machine_id"]))
    df["machine_id"] = df["machine_name"].map(key).map(mk)
    df["shift"] = df["shift"].str.strip().str.title()
    df["date"] = parse_dates(df["date"])
    df["start_time"] = pd.to_datetime(df["start_time"])
    df["end_time"] = pd.to_datetime(df["end_time"])
    n = len(df)
    df = df.drop_duplicates(subset=["machine_id", "start_time", "end_time"])
    log(f"[downtime] duplicate rows removed: {n - len(df)}")
    df["downtime_minutes"] = ((df["end_time"] - df["start_time"]).dt.total_seconds() / 60).round().astype(int)
    bad = (df["downtime_minutes"] <= 0) | (df["downtime_minutes"] > 600)
    log(f"[downtime] invalid durations removed: {int(bad.sum())}")
    df = df[~bad]
    miss = int(df["reason"].isna().sum())
    df["reason"] = df["reason"].fillna("Unknown").str.strip().str.title()
    log(f"[downtime] missing reasons set to 'Unknown': {miss}")
    df = add_calendar(df).reset_index(drop=True)
    df.insert(0, "downtime_id", ["D" + str(i + 1).zfill(5) for i in range(len(df))])
    return df


def clean_quality(machines, products):
    df = pd.read_csv(RAW / "quality_inspection.csv")
    log(f"[quality] raw rows: {len(df)}")
    mk = dict(zip(machines["machine_name"].map(key), machines["machine_id"]))
    pk = dict(zip(products["product_name"].map(key), products["product_id"]))
    df["machine_id"] = df["machine_name"].map(key).map(mk)
    df["product_id"] = df["product_name"].map(key).map(pk)
    df["shift"] = df["shift"].str.strip().str.title()
    df["date"] = parse_dates(df["date"])
    n = len(df)
    df = df.drop_duplicates(subset=["batch_id"])
    log(f"[quality] duplicate batches removed: {n - len(df)}")
    df["rejected_qty"] = df[["rejected_qty", "inspected_qty"]].min(axis=1)
    df["inspected_qty"] = df["inspected_qty"].clip(lower=0)
    miss = int(((df["rejected_qty"] > 0) & df["defect_type"].isna()).sum())
    df.loc[(df["rejected_qty"] > 0) & df["defect_type"].isna(), "defect_type"] = "Unknown"
    df["defect_type"] = df["defect_type"].fillna("None").str.strip().str.title()
    log(f"[quality] rejected batches with missing defect type set to 'Unknown': {miss}")
    df["good_qty"] = df["inspected_qty"] - df["rejected_qty"]
    df = add_calendar(df)
    return df[["batch_id", "date", "month", "week", "shift", "machine_id", "product_id",
               "inspected_qty", "rejected_qty", "good_qty", "defect_type"]].reset_index(drop=True)


def main():
    ensure_dirs()
    machines = pd.read_csv(RAW / "machines.csv")
    products = pd.read_csv(RAW / "products.csv")
    suppliers = pd.read_csv(RAW / "suppliers.csv")

    prod = clean_production(machines, products)
    down = clean_downtime(machines)
    qual = clean_quality(machines, products)

    dsum = down.groupby(["date", "shift", "machine_id"], as_index=False)["downtime_minutes"].sum()
    prod = prod.merge(dsum, on=["date", "shift", "machine_id"], how="left")
    prod["downtime_minutes"] = prod["downtime_minutes"].fillna(0).astype(int)
    prod["run_minutes"] = (prod["planned_minutes"] - prod["downtime_minutes"]).clip(lower=1)
    prod.insert(0, "production_id", ["PR" + str(i + 1).zfill(5) for i in range(len(prod))])
    prod = prod[["production_id", "date", "month", "week", "shift", "machine_id", "product_id", "planned_minutes",
                 "downtime_minutes", "run_minutes", "ideal_cycle_sec", "target_qty", "actual_qty"]]
    down = down[["downtime_id", "date", "month", "week", "shift", "machine_id", "start_time", "end_time",
                 "reason", "downtime_minutes"]]

    inv = pd.read_csv(RAW / "inventory_ledger.csv", parse_dates=["last_movement_date"])
    deliv = pd.read_csv(RAW / "supplier_deliveries.csv", parse_dates=["po_date", "promised_date", "delivery_date"])
    deliv["delay_days"] = (deliv["delivery_date"] - deliv["promised_date"]).dt.days
    deliv["on_time"] = (deliv["delay_days"] <= 0).astype(int)
    log(f"[supplier] deliveries: {len(deliv)}, on-time: {int(deliv['on_time'].sum())}")

    dates = pd.DataFrame({"date": pd.date_range(prod["date"].min(), prod["date"].max())})
    dates["year"], dates["month_no"] = dates["date"].dt.year, dates["date"].dt.month
    dates["month"] = dates["date"].dt.strftime("%Y-%m")
    dates["month_name"] = dates["date"].dt.strftime("%b %Y")
    dates["week"] = dates["date"].dt.isocalendar().year.astype(str) + "-W" + dates["date"].dt.isocalendar().week.astype(str).str.zfill(2)
    dates["weekday"] = dates["date"].dt.day_name()

    out = {"dim_machines": machines, "dim_products": products[["product_id", "product_name", "ideal_cycle_sec"]],
           "dim_suppliers": suppliers, "dim_date": dates, "fact_production": prod, "fact_downtime": down,
           "fact_quality": qual, "inventory": inv, "supplier_deliveries": deliv}
    for name, df in out.items():
        df.to_csv(CLEAN / f"{name}.csv", index=False)
        log(f"[saved] {name}.csv rows={len(df)}")
    (REPORTS / "cleaning_log.txt").write_text("\n".join(LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
