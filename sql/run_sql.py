"""Run every query in sql/analysis.sql with DuckDB and print the results.
Usage (from the project root):  python sql/run_sql.py
"""
from pathlib import Path
import re
import duckdb

ROOT = Path(__file__).resolve().parents[1]
sql = (ROOT / "sql" / "analysis.sql").read_text()
con = duckdb.connect()

# split on ';' at end of line, keep the '-- Qn.' header for each block
for block in re.split(r";\s*\n", sql):
    stmt = "\n".join(l for l in block.splitlines() if not l.strip().startswith("--")).strip()
    if not stmt:
        continue
    title = next((l.strip("- ").strip() for l in block.splitlines() if re.match(r"\s*-- Q\d+", l)), None)
    res = con.execute(stmt.replace("'data/", f"'{ROOT.as_posix()}/data/"))
    if res.description and not stmt.upper().startswith("CREATE"):
        print(f"\n=== {title} ===")
        print(res.df().to_string(index=False))
