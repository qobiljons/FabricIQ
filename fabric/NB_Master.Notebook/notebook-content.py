# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "5bf6fda4-393e-4cf9-bf3f-cd38211ee6d8",
# META       "default_lakehouse_name": "LH_Master",
# META       "default_lakehouse_workspace_id": "e1eeda9f-3ec7-41a8-8526-c4cee72f16b2",
# META       "known_lakehouses": [
# META         {
# META           "id": "5bf6fda4-393e-4cf9-bf3f-cd38211ee6d8"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

%pip install semantic-link-labs -q

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import math
import pandas as pd
from datetime import date

dates = pd.date_range("2025-01-01", "2027-12-31", freq="D")
dim_date = pd.DataFrame({
    "DateKey": dates.strftime("%Y%m%d").astype(int),
    "Date": dates.date,
    "Year": dates.year,
    "Quarter": "Q" + dates.quarter.astype(str),
    "YearQuarter": dates.year.astype(str) + "-Q" + dates.quarter.astype(str),
    "MonthNumber": dates.month,
    "MonthName": dates.strftime("%b"),
    "YearMonth": dates.strftime("%Y-%m"),
    "MonthStart": dates.to_period("M").to_timestamp().date,
    "WeekdayNumber": dates.dayofweek + 1,
    "WeekdayName": dates.strftime("%a"),
    "IsWeekend": dates.dayofweek >= 5,
})

dim_store = pd.DataFrame([
    ("ST01", "Seattle Downtown", "Seattle", "WA", "West", 42000, date(2018, 3, 1), 1.10),
    ("ST02", "Portland Pearl", "Portland", "OR", "West", 36000, date(2019, 6, 15), 0.85),
    ("ST03", "Denver Union", "Denver", "CO", "Central", 33000, date(2020, 9, 1), 0.90),
    ("ST04", "Chicago Loop", "Chicago", "IL", "Central", 45000, date(2017, 4, 10), 1.15),
    ("ST05", "Boston Back Bay", "Boston", "MA", "East", 39000, date(2018, 11, 5), 1.00),
    ("ST06", "New York Chelsea", "New York", "NY", "East", 46000, date(2016, 2, 20), 1.30),
], columns=["StoreKey", "StoreName", "City", "State", "Region", "SellingAreaSqFt", "OpenDate", "SizeFactor"])

dim_product = pd.DataFrame([
    ("PR01", "Vanilla Ice Cream 1.5qt", "Frozen", "Ice Cream", "Lakeshore Select", 6.99, 3.20, 60, [0.55,0.60,0.75,0.95,1.20,1.45,1.60,1.55,1.15,0.85,0.65,0.70]),
    ("PR02", "Four Cheese Pizza", "Frozen", "Pizza", "Northstar Kitchen", 8.49, 4.10, 50, [1.15,1.10,1.00,0.95,0.90,0.85,0.85,0.88,0.95,1.05,1.12,1.20]),
    ("PR03", "Whole Milk 1gal", "Dairy", "Milk", "Cascade Dairy", 3.49, 2.10, 140, [1.00,0.98,1.00,1.01,1.02,1.00,0.98,0.99,1.01,1.02,1.03,1.05]),
    ("PR04", "Greek Yogurt 32oz", "Dairy", "Yogurt", "Cascade Dairy", 5.29, 2.60, 45, [1.10,1.08,1.05,1.02,1.00,0.95,0.92,0.93,1.05,1.02,0.98,0.95]),
    ("PR05", "Medium Roast Coffee 12oz", "Grocery", "Coffee", "Harbor Pantry", 10.99, 5.40, 40, [1.20,1.15,1.05,0.95,0.90,0.85,0.82,0.85,0.95,1.05,1.15,1.30]),
    ("PR06", "Spring Mix Salad 5oz", "Produce", "Salad", "Green Valley", 4.99, 2.30, 55, [0.75,0.80,0.95,1.10,1.25,1.35,1.35,1.30,1.10,0.90,0.80,0.75]),
    ("PR07", "Sparkling Water 12pk", "Beverages", "Water", "Harbor Pantry", 6.49, 3.00, 50, [0.70,0.72,0.85,1.00,1.20,1.45,1.55,1.50,1.15,0.90,0.75,0.80]),
    ("PR08", "Sourdough Bread", "Bakery", "Bread", "Lakeshore Select", 4.49, 1.80, 65, [1.05,1.00,1.00,0.98,0.97,0.95,0.94,0.95,1.00,1.03,1.08,1.15]),
], columns=["ProductKey", "ProductName", "Category", "Subcategory", "Brand", "UnitPrice", "UnitCost", "BaseDailyUnits", "Season"])

weekday = [0.88, 0.85, 0.90, 0.95, 1.10, 1.25, 1.07]
holidays = {
    date(2025, 1, 1): 0.6, date(2025, 5, 26): 1.3, date(2025, 7, 4): 1.5, date(2025, 9, 1): 1.3,
    date(2025, 11, 26): 1.6, date(2025, 11, 27): 0.5, date(2025, 12, 24): 1.5, date(2025, 12, 25): 0.3,
    date(2025, 12, 31): 1.4, date(2026, 1, 1): 0.6, date(2026, 5, 25): 1.3, date(2026, 7, 4): 1.5,
    date(2026, 9, 7): 1.3,
}

stores = list(dim_store.itertuples(index=False))
products = list(dim_product.itertuples(index=False))
start = date(2025, 1, 1)
rows = []
for d in pd.date_range("2025-01-01", "2026-09-30", freq="D"):
    dd = d.date()
    t = (dd - start).days
    trend = 1 + 0.004 * t / 30.4
    for si, s in enumerate(stores):
        for pi, p in enumerate(products):
            wiggle = 1 + 0.06 * math.sin(t * 0.37 + si * 1.7 + pi * 0.9)
            units = round(p.BaseDailyUnits * s.SizeFactor * p.Season[dd.month - 1] * weekday[dd.weekday()] * holidays.get(dd, 1.0) * trend * wiggle)
            rows.append((int(dd.strftime("%Y%m%d")), s.StoreKey, p.ProductKey, units, round(units * p.UnitPrice, 2), round(units * p.UnitCost, 2)))

fact_sales = pd.DataFrame(rows, columns=["DateKey", "StoreKey", "ProductKey", "UnitsSold", "Revenue", "Cost"])

tables = {
    "dim_date": dim_date,
    "dim_store": dim_store.drop(columns=["SizeFactor"]),
    "dim_product": dim_product.drop(columns=["BaseDailyUnits", "Season"]),
    "fact_sales": fact_sales,
}
for name, df in tables.items():
    spark.createDataFrame(df).write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(name, len(df))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import inspect
import sempy_labs as labs
from sempy_labs.tom import connect_semantic_model

model = "SM_Master"
lakehouse = "LH_Master"
base_tables = ["dim_date", "dim_store", "dim_product", "fact_sales"]
table_list = [f"dbo.{t}" for t in base_tables]

fn = labs.directlake.generate_direct_lake_semantic_model
params = inspect.signature(fn).parameters

candidates = {
    "dataset": model,
    "tables": table_list,
    "lakehouse_tables": table_list,
    "lakehouse": lakehouse,
    "source": lakehouse,
    "overwrite": True,
    "refresh": False,
}
fn(**{k: v for k, v in candidates.items() if k in params})

with connect_semantic_model(dataset=model, readonly=False) as tom:
    names = [t.Name for t in tom.model.Tables]
    print("Tables in model:", names)
    n = {b: next(x for x in names if x == b or x.endswith(b)) for b in base_tables}

    tom.add_relationship(n["fact_sales"], "DateKey", n["dim_date"], "DateKey", "Many", "One")
    tom.add_relationship(n["fact_sales"], "StoreKey", n["dim_store"], "StoreKey", "Many", "One")
    tom.add_relationship(n["fact_sales"], "ProductKey", n["dim_product"], "ProductKey", "Many", "One")

    t = tom.model.Tables[n["dim_date"]]
    t.Columns["MonthName"].SortByColumn = t.Columns["MonthNumber"]
    t.Columns["WeekdayName"].SortByColumn = t.Columns["WeekdayNumber"]
    tom.mark_as_date_table(n["dim_date"], "Date")

    f = f"'{n['fact_sales']}'"
    d = f"'{n['dim_date']}'"
    measures = {
        "Total Units": (f"SUM({f}[UnitsSold])", "#,0"),
        "Total Revenue": (f"SUM({f}[Revenue])", "$#,0"),
        "Total Cost": (f"SUM({f}[Cost])", "$#,0"),
        "Gross Margin": ("[Total Revenue] - [Total Cost]", "$#,0"),
        "Gross Margin %": ("DIVIDE([Gross Margin], [Total Revenue])", "0.0%"),
        "Revenue YTD": (f"TOTALYTD([Total Revenue], {d}[Date])", "$#,0"),
        "Revenue LY": (f"CALCULATE([Total Revenue], SAMEPERIODLASTYEAR({d}[Date]))", "$#,0"),
        "Revenue YoY %": ("DIVIDE([Total Revenue] - [Revenue LY], [Revenue LY])", "0.0%"),
        "Units LY": (f"CALCULATE([Total Units], SAMEPERIODLASTYEAR({d}[Date]))", "#,0"),
    }
    for name, (expr, fmt) in measures.items():
        tom.add_measure(n["fact_sales"], name, expr, format_string=fmt)

labs.refresh_semantic_model(dataset=model)
print("SalesModel ready")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
