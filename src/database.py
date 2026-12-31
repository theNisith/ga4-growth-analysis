"""Loads the GA4 file into DuckDB and builds the tables with the SQL files."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql"


def sql(name, **values):
    text = (SQL / name).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def build(csv_path):
    con = duckdb.connect()
    con.execute(sql("01_events.sql", csv=Path(csv_path).as_posix().replace("'", "''")))
    for step in ("02_sessions.sql", "03_purchases.sql", "07_daily.sql"):
        con.execute(sql(step))
    return con


def query(con, name, **values):
    return con.execute(sql(name, **values)).df()
