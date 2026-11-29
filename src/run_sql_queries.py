"""Run every query in sql/02_kpi_queries.sql, save results to reports/sql_results and
validate the SQL OEE against an independent pandas calculation."""
import re

import numpy as np
import pandas as pd
from sqlalchemy import create_engine

from config import CLEAN, DB_URL, SQL_DIR, SQL_RESULTS, ensure_dirs


def load_queries():
    text_ = (SQL_DIR / "02_kpi_queries.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\s*$", text_, flags=re.M)
    return {parts[i]: parts[i + 1].strip().rstrip(";") for i in range(1, len(parts), 2)}


def pandas_oee():
    p = pd.read_csv(CLEAN / "fact_production.csv")
    q = pd.read_csv(CLEAN / "fact_quality.csv")
    m = pd.read_csv(CLEAN / "dim_machines.csv")
    g = p.assign(ideal_min=p["actual_qty"] * p["ideal_cycle_sec"] / 60).groupby("machine_id").agg(
        planned=("planned_minutes", "sum"), run=("run_minutes", "sum"), ideal=("ideal_min", "sum"))
    k = q.groupby("machine_id").agg(good=("good_qty", "sum"), insp=("inspected_qty", "sum"))
    d = g.join(k)
    d["oee"] = (d["run"] / d["planned"]) * (d["ideal"] / d["run"]) * (d["good"] / d["insp"]) * 100
    return m.merge(d["oee"].reset_index(), on="machine_id")[["machine_name", "oee"]]


def main():
    ensure_dirs()
    engine = create_engine(DB_URL)
    results = {}
    with engine.connect() as conn:
        for name, sql in load_queries().items():
            df = pd.read_sql(sql, conn)
            df.to_csv(SQL_RESULTS / f"{name}.csv", index=False)
            results[name] = df
            print(f"{name:40s} rows={len(df)}")
    sql_oee = results["q06_oee_per_machine_cte"][["machine_name", "oee_pct"]]
    check = sql_oee.merge(pandas_oee(), on="machine_name")
    check["diff"] = (check["oee_pct"] - check["oee"]).abs()
    print("\nOEE validation (SQL vs pandas):")
    print(check.round(3).to_string(index=False))
    ok = bool(np.all(check["diff"] < 0.05))
    print("VALIDATION", "PASSED" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
