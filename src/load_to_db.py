"""Load cleaned CSVs into the database (MySQL or SQLite) and create the reporting views."""
import pandas as pd
from sqlalchemy import create_engine, text

from config import CLEAN, DB_URL, SQL_DIR

TABLES = ["dim_machines", "dim_products", "dim_suppliers", "dim_date", "fact_production",
          "fact_downtime", "fact_quality", "inventory", "supplier_deliveries"]
DATE_COLS = {"dim_date": ["date"], "fact_production": ["date"], "fact_downtime": ["date", "start_time", "end_time"],
             "fact_quality": ["date"], "inventory": ["last_movement_date"],
             "supplier_deliveries": ["po_date", "promised_date", "delivery_date"]}


def run_script(conn, path):
    sql = path.read_text(encoding="utf-8")
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        lines = [ln for ln in stmt.splitlines() if not ln.strip().startswith("--")]
        stmt = "\n".join(lines).strip()
        if stmt:
            conn.execute(text(stmt))


def main():
    engine = create_engine(DB_URL)
    mysql = engine.dialect.name == "mysql"
    with engine.begin() as conn:
        if mysql:
            run_script(conn, SQL_DIR / "01_schema.sql")
        else:
            conn.execute(text("DROP VIEW IF EXISTS vw_production_enriched"))
            conn.execute(text("DROP VIEW IF EXISTS vw_machine_oee"))
        for t in TABLES:
            df = pd.read_csv(CLEAN / f"{t}.csv", parse_dates=DATE_COLS.get(t, []))
            df.to_sql(t, conn, if_exists="append" if mysql else "replace", index=False)
            count = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"{t:22s} CSV rows={len(df):5d}  DB rows={count:5d}  {'OK' if count == len(df) else 'MISMATCH'}")
        run_script(conn, SQL_DIR / "03_views.sql")
    print("Database loaded:", engine.url.render_as_string(hide_password=True))


if __name__ == "__main__":
    main()
