"""Build the MySQL database and run every analysis query.

Usage (from the project root):
    python sql/run_sql.py                  # schema + load + all queries
    python sql/run_sql.py --queries-only   # data already loaded

Connection settings come from environment variables (defaults in brackets):
    MYSQL_HOST [localhost]  MYSQL_PORT [3306]  MYSQL_USER [root]  MYSQL_PASSWORD []

The server must allow LOCAL INFILE once:  SET GLOBAL local_infile = 1;
"""
import os
import re
import sys
from pathlib import Path

import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)  # LOAD DATA paths are relative to the project root


def statements(path):
    """Yield (title, sql) for each statement in a .sql file."""
    text = path.read_text(encoding="utf-8")
    for block in re.split(r";\s*(?:--[^\n]*)?\n", text):
        sql = "\n".join(l for l in block.splitlines() if not l.strip().startswith("--")).strip()
        if sql:
            title = next((l.strip("- ").strip() for l in block.splitlines() if re.match(r"\s*-- Q\d+\.", l)), None)
            yield title, sql


con = pymysql.connect(
    host=os.getenv("MYSQL_HOST", "localhost"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", ""),
    charset="utf8mb4",
    local_infile=True,
    autocommit=True,
)

files = ["03_analysis.sql"] if "--queries-only" in sys.argv else ["01_schema.sql", "02_load_data.sql", "03_analysis.sql"]
pd.set_option("display.width", 200)

with con.cursor() as cur:
    for f in files:
        print(f"\n########## {f} ##########")
        for title, sql in statements(ROOT / "sql" / f):
            cur.execute(sql)
            if cur.description and (title or f == "02_load_data.sql"):
                df = pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])
                print(f"\n=== {title or 'Load check'} ===")
                print(df.to_string(index=False))
con.close()
