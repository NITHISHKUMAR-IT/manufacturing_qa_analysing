"""One-command pipeline: raw data -> clean -> database -> SQL KPIs (validated) -> analysis & charts.

Usage (from the src folder):
    python run_pipeline.py              # use existing files in data/raw
    python run_pipeline.py --sample     # generate the SAMPLE raw data first
"""
import sys
import time

import analysis_eda
import clean_data
import generate_sample_data
import load_to_db
import run_sql_queries


def step(title, fn):
    t = time.time()
    print(f"\n=== {title} ===")
    result = fn()
    print(f"--- done in {time.time() - t:.1f}s")
    return result


if __name__ == "__main__":
    start = time.time()
    if "--sample" in sys.argv:
        step("1. Generate sample raw data", generate_sample_data.main)
    step("2. Clean data", clean_data.main)
    step("3. Load into database", load_to_db.main)
    ok = step("4. Run SQL KPI queries + validation", run_sql_queries.main)
    step("5. Analysis, charts and insights", analysis_eda.main)
    print(f"\nPipeline finished in {time.time() - start:.1f}s | SQL validation: {'PASSED' if ok else 'FAILED'}")
