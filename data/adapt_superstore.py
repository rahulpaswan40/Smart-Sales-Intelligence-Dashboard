"""
Adapt the real Sample Superstore dataset to this project's schema.
=================================================================
Reads the real Kaggle/Tableau "Sample - Superstore" CSV (21 columns)
and converts it into raw_sales_data.csv using the exact column names
the rest of the pipeline expects.

This lets the whole project (cleaning -> EDA -> SQL -> Power BI -> AI agent)
run on REAL data instead of the synthetic generator.

Source columns (real):
    Row ID, Order ID, Order Date, Ship Date, Ship Mode, Customer ID,
    Customer Name, Segment, Country, City, State, Postal Code, Region,
    Product ID, Category, Sub-Category, Product Name, Sales, Quantity,
    Discount, Profit

Target columns (this project):
    order_id, order_date, ship_date, ship_mode, customer_id, customer_name,
    segment, region, city, category, product_name, quantity, unit_price,
    discount, sales, profit, profit_margin

Two columns are not present in the source and are derived:
    unit_price   = sales / quantity
    profit_margin = profit / sales * 100
"""

import os
import pandas as pd

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(DATA_DIR, "Superstore_full.csv")
TARGET = os.path.join(DATA_DIR, "raw_sales_data.csv")

# ---- 1. Load the real dataset ----
# The classic Superstore file is Latin-1 encoded in some copies; utf-8 in others.
try:
    df = pd.read_csv(SOURCE)
except UnicodeDecodeError:
    df = pd.read_csv(SOURCE, encoding="latin-1")

print(f"Loaded real Superstore data: {df.shape[0]} rows, {df.shape[1]} columns")

# ---- 2. Rename columns to this project's schema ----
rename_map = {
    "Order ID":      "order_id",
    "Order Date":    "order_date",
    "Ship Date":     "ship_date",
    "Ship Mode":     "ship_mode",
    "Customer ID":   "customer_id",
    "Customer Name": "customer_name",
    "Segment":       "segment",
    "Region":        "region",
    "City":          "city",
    "Category":      "category",
    "Product Name":  "product_name",
    "Quantity":      "quantity",
    "Discount":      "discount",
    "Sales":         "sales",
    "Profit":        "profit",
}
df = df.rename(columns=rename_map)

# ---- 3. Parse dates (source format is DD/MM/YY, e.g. 08/11/16) ----
df["order_date"] = pd.to_datetime(df["order_date"], format="%d/%m/%y", errors="coerce")
df["ship_date"]  = pd.to_datetime(df["ship_date"],  format="%d/%m/%y", errors="coerce")

# Write dates back as ISO strings so the downstream cleaner reads them the same
# way it read the synthetic data.
df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")
df["ship_date"]  = df["ship_date"].dt.strftime("%Y-%m-%d")

# ---- 4. Derive the two columns the source doesn't have ----
df["unit_price"] = (df["sales"] / df["quantity"]).round(2)
df["profit_margin"] = (df["profit"] / df["sales"] * 100).round(2)

# ---- 5. Keep only the target columns, in the project's order ----
target_cols = [
    "order_id", "order_date", "ship_date", "ship_mode",
    "customer_id", "customer_name", "segment", "region", "city",
    "category", "product_name", "quantity", "unit_price",
    "discount", "sales", "profit", "profit_margin",
]
df = df[target_cols]

# ---- 6. Save ----
df = df.sort_values("order_date").reset_index(drop=True)
df.to_csv(TARGET, index=False)

print(f"Saved project-format data to: {TARGET}")
print(f"Date range : {df['order_date'].min()} -> {df['order_date'].max()}")
print(f"Regions    : {sorted(df['region'].unique())}")
print(f"Categories : {sorted(df['category'].unique())}")
print(f"Total sales: {df['sales'].sum():,.0f}")
print(f"Total profit: {df['profit'].sum():,.0f}")
print(f"Avg margin : {df['profit_margin'].mean():.1f}%")
