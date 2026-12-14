# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "b63e9875-822f-406e-b0c5-bba02e2485f9",
# META       "default_lakehouse_name": "LH_Bronze",
# META       "default_lakehouse_workspace_id": "e1eeda9f-3ec7-41a8-8526-c4cee72f16b2",
# META       "known_lakehouses": [
# META         {
# META           "id": "b63e9875-822f-406e-b0c5-bba02e2485f9"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

# MAGIC %%configure -f
# MAGIC { "defaultLakehouse": { "name": "LH_Bronze" } }

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# MAGIC %%sql
# MAGIC CREATE SCHEMA IF NOT EXISTS test;
# MAGIC 
# MAGIC CREATE TABLE IF NOT EXISTS test.speakers_raw (
# MAGIC     id INT, name STRING, company STRING, conf_date DATE
# MAGIC ) USING DELTA;
# MAGIC 
# MAGIC INSERT INTO test.speakers_raw VALUES
# MAGIC  (1, 'Ana Lopez',  'Acme Legal',   DATE'2024-03-10'),
# MAGIC  (2, 'Ben Carter', 'North Bank',   DATE'2023-11-02'),
# MAGIC  (3, 'Chen Wei',   'Maple Health', DATE'2025-01-20'),
# MAGIC  (4, 'Dana Ross',  'Acme Legal',   DATE'2022-06-15');
# MAGIC 
# MAGIC CREATE MATERIALIZED LAKE VIEW IF NOT EXISTS test.speakers_recent AS
# MAGIC SELECT id, name, company, conf_date
# MAGIC FROM test.speakers_raw
# MAGIC WHERE conf_date >= '2024-01-01';

# METADATA ********************

# META {
# META   "language": "sparksql",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

ctx = notebookutils.runtime.context
print("notebook runs in:", ctx["currentWorkspaceName"], ctx["currentWorkspaceId"])
print("default lakehouse:", spark.conf.get("trident.lakehouse.id"),
      "in workspace", spark.conf.get("trident.workspace.id"))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
