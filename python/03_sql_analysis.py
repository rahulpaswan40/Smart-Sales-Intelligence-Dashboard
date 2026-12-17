"""
SQL Analysis
============
This script:
1. Loads the cleaned data into a SQLite database
2. Reads the queries from sql/analysis_queries.sql (single source of truth)
3. Runs each query, prints the result, and saves everything to a report

Keeping the queries in the .sql file (instead of hardcoding them here) means
there is exactly one place to edit them, and the file stays readable as a
standalone SQL showcase. The queries use GROUP BY, HAVING, window functions
(RANK, DENSE_RANK, ROW_NUMBER, LAG, FIRST_VALUE), CTEs, subqueries (including a
correlated subquery), INTERSECT, running totals and CASE WHEN.
"""

import os
import re
import sqlite3
import pandas as pd

# Anchor all paths to the project root so this script runs from any directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
SQL_FILE = os.path.join(BASE_DIR, "sql", "analysis_queries.sql")
REPORTS_DIR = os.path.join(BASE_DIR, "outputs", "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# ---- 1. Load data into SQLite ----
df = pd.read_csv(os.path.join(DATA_DIR, "cleaned_sales_data.csv"))

# Create a database connection and write the data into a table called "sales"
conn = sqlite3.connect(os.path.join(DATA_DIR, "sales.db"))
df.to_sql("sales", conn, if_exists="replace", index=False)
print("Loaded", len(df), "rows into the 'sales' table\n")


# ---- 2. Read and parse the queries from the .sql file ----
def load_queries(sql_path):
    """
    Read analysis_queries.sql and split it into (title, query) pairs.

    The file uses this layout for each query:

        -- ----------------------------------------------------------
        -- Q01_category_summary
        -- ----------------------------------------------------------
        SELECT ... ;;

    So we split on the '-- Qxx_name' header comment to grab the title,
    then take the SQL that follows (trailing ';' / ';;' removed).
    """
    with open(sql_path, "r", encoding="utf-8") as f:
        text = f.read()

    queries = []
    # Split into blocks that each start at a "-- Qxx_..." title line.
    blocks = re.split(r"^--\s*(Q\d+[^\n]*)\s*$", text, flags=re.MULTILINE)
    # re.split with one capturing group gives: [pre, title1, body1, title2, body2, ...]
    for i in range(1, len(blocks), 2):
        title = blocks[i].strip()
        body = blocks[i + 1]
        # Remove separator comment lines (---- ...) and blank noise
        body = re.sub(r"^--.*$", "", body, flags=re.MULTILINE)
        # Drop trailing semicolons (the file uses ';;')
        sql = body.strip().rstrip(";").strip()
        if sql:
            queries.append((title, sql))
    return queries


queries = load_queries(SQL_FILE)
print(f"Loaded {len(queries)} queries from {os.path.relpath(SQL_FILE, BASE_DIR)}\n")


# ---- 3. Run each query, print it, and collect it for the report ----
report_blocks = []
for title, query in queries:
    print("=" * 60)
    print(title)
    print("=" * 60)
    try:
        result = pd.read_sql_query(query, conn)
        printable = result.to_string(index=False)
        if result.empty:
            printable = "(no rows returned)"
    except Exception as e:
        printable = f"[ERROR running query: {e}]"
    print(printable)
    print()

    report_blocks.append("=" * 60)
    report_blocks.append(title)
    report_blocks.append("=" * 60)
    report_blocks.append(printable)
    report_blocks.append("")

# ---- 4. Save all query results to a report file ----
report_path = os.path.join(REPORTS_DIR, "sql_results.txt")
with open(report_path, "w", encoding="utf-8") as f:
    f.write("\n".join(report_blocks))

conn.close()
print(f"SQL analysis complete. Database saved to data/sales.db")
print(f"Ran {len(queries)} queries. Results saved to outputs/reports/sql_results.txt")
