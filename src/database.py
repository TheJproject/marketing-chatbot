# ABOUTME: CSV-to-SQLite data loader, query executor, and schema summary generator.
# ABOUTME: Handles all database operations for the marketing data chatbot.

import csv
import re
import sqlite3
from pathlib import Path

# Maps CSV headers to snake_case column names for the SQLite table
COLUMN_MAP = {
    "Year": ("year", "INTEGER"),
    "Quarter": ("quarter", "TEXT"),
    "Month": ("month", "TEXT"),
    "Week": ("week", "INTEGER"),
    "Date": ("date", "TEXT"),
    "Country": ("country", "TEXT"),
    "Media Category": ("media_category", "TEXT"),
    "Media Name": ("media_name", "TEXT"),
    "Communication": ("communication", "TEXT"),
    "Campaign Category": ("campaign_category", "TEXT"),
    "Product": ("product", "TEXT"),
    "Campaign Name": ("campaign_name", "TEXT"),
    "Revenue": ("revenue", "REAL"),
    "Cost": ("cost", "REAL"),
}

_WRITE_PATTERN = re.compile(r"^\s*(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE)\b", re.IGNORECASE)


def load_csv_to_sqlite(csv_path: str | Path) -> sqlite3.Connection:
    """Load marketing_data.csv into an in-memory SQLite database.

    Creates a single `marketing_data` table with snake_case columns,
    bulk-inserts all rows with type coercion, and adds indexes on
    frequently filtered columns.
    """
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    cols = list(COLUMN_MAP.values())
    col_defs = ", ".join(f"{name} {typ}" for name, typ in cols)
    conn.execute(f"CREATE TABLE marketing_data ({col_defs})")

    placeholders = ", ".join("?" for _ in cols)
    insert_sql = f"INSERT INTO marketing_data VALUES ({placeholders})"

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            values = []
            for csv_header, (_, col_type) in COLUMN_MAP.items():
                val = row[csv_header]
                if col_type == "INTEGER":
                    values.append(int(val))
                elif col_type == "REAL":
                    values.append(float(val))
                else:
                    values.append(val)
            rows.append(tuple(values))
        conn.executemany(insert_sql, rows)

    conn.execute("CREATE INDEX idx_year ON marketing_data (year)")
    conn.execute("CREATE INDEX idx_quarter ON marketing_data (quarter)")
    conn.execute("CREATE INDEX idx_product ON marketing_data (product)")
    conn.execute("CREATE INDEX idx_media_category ON marketing_data (media_category)")
    conn.commit()
    return conn


def execute_query(conn: sqlite3.Connection, sql: str) -> tuple[list[str], list[tuple]]:
    """Execute a read-only SQL query and return (column_names, rows).

    Rejects write operations. Appends LIMIT 500 if no LIMIT clause is present.
    """
    if _WRITE_PATTERN.match(sql):
        raise ValueError(f"Write operations are not allowed: {sql[:50]}")

    if not re.search(r"\bLIMIT\b", sql, re.IGNORECASE):
        sql = f"{sql.rstrip().rstrip(';')} LIMIT 500"

    cursor = conn.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    return columns, rows


def get_schema_summary(conn: sqlite3.Connection) -> str:
    """Generate a human-readable schema summary for the system prompt.

    Includes column names/types, row count, date range, and distinct values
    for all categorical columns.
    """
    lines = ["Table: marketing_data", ""]

    # Column info
    lines.append("Columns:")
    for name, typ in COLUMN_MAP.values():
        lines.append(f"  - {name} ({typ})")
    lines.append("")

    # Row count
    (count,) = conn.execute("SELECT COUNT(*) FROM marketing_data").fetchone()
    lines.append(f"Total rows: {count}")
    lines.append("")

    # Date range
    row = conn.execute("SELECT MIN(date), MAX(date) FROM marketing_data").fetchone()
    lines.append(f"Date range: {row[0]} to {row[1]}")
    lines.append("")

    # Distinct values for categorical columns
    categorical = [
        "year",
        "quarter",
        "month",
        "country",
        "media_category",
        "media_name",
        "communication",
        "campaign_category",
        "product",
        "campaign_name",
    ]
    for col in categorical:
        rows = conn.execute(f"SELECT DISTINCT {col} FROM marketing_data ORDER BY {col}").fetchall()
        values = [str(r[0]) for r in rows]
        lines.append(f"Distinct {col} ({len(values)}): {', '.join(values)}")

    return "\n".join(lines)
