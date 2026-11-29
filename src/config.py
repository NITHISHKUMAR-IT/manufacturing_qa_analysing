"""Project configuration. Database URL comes from the MFG_DB_URL environment variable.

MySQL example (PowerShell):
    $env:MFG_DB_URL = "mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/manufacturing_db"
If the variable is not set, a local SQLite file is used so the pipeline still runs.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "cleaned"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
SQL_RESULTS = REPORTS / "sql_results"
SQL_DIR = ROOT / "sql"
DB_URL = os.getenv("MFG_DB_URL", f"sqlite:///{(ROOT / 'data' / 'manufacturing.db').as_posix()}")


def ensure_dirs():
    for p in (RAW, CLEAN, FIGURES, SQL_RESULTS):
        p.mkdir(parents=True, exist_ok=True)
