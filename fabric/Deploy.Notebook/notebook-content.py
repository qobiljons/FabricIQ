# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

%pip install -q semantic-link-labs fabric-data-agent-sdk
import base64, re, time
import sempy.fabric as fabric
import base64, re, time
import notebookutils
LAKEHOUSE, TABLE, MODEL, AGENT = "LH_BindTest", "bind_test", "SM_BindTest", "DA_BindTest"
RETRY_AGENT = False   # True = try again to create the data agent in this workspace

api = fabric.FabricRestClient()
WS = fabric.get_workspace_id()

def items():
    return api.get(f"v1/workspaces/{WS}/items").json()["value"]

def find(name, kind):
    return next((i for i in items() if i["displayName"] == name and i["type"] == kind), None)

# ---------- SETUP: only runs if the semantic model is not here yet ----------
made_model = False
if find(MODEL, "SemanticModel"):
    print("Semantic model already exists: skipping setup, running the check only.")
else:
    # 1. Lakehouse (with schemas)
    lh = find(LAKEHOUSE, "Lakehouse")
    if not lh:
        api.post(f"v1/workspaces/{WS}/lakehouses", lro_wait=True,
                 json={"displayName": LAKEHOUSE, "creationPayload": {"enableSchemas": True}})
        for _ in range(12):
            time.sleep(10)
            lh = find(LAKEHOUSE, "Lakehouse")
            if lh:
                break
    print("lakehouse:", LAKEHOUSE, lh["id"])

    # 2. Table with 100 rows
    path = f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/{lh['id']}/Tables/dbo/{TABLE}"
    (spark.range(1, 101).selectExpr("id", "concat('speaker ', id) AS name")
          .write.format("delta").mode("overwrite").save(path))
    print("table rows:", spark.read.format("delta").load(path).count())

    # 3. Direct Lake semantic model
    from sempy_labs import refresh_semantic_model
    from sempy_labs.directlake import generate_direct_lake_semantic_model
    generate_direct_lake_semantic_model(dataset=MODEL, tables=[f"dbo.{TABLE}"],
                                        source=lh["id"], overwrite=True, refresh=False)
    made_model = True
    print("semantic model created:", MODEL)
    for attempt in range(1, 6):
        try:
            refresh_semantic_model(dataset=MODEL)
            print("refresh worked")
            break
        except Exception:
            print(f"refresh attempt {attempt}: table not visible yet, waiting 60 s")
            time.sleep(60)
    else:
        print("Refresh still failing. Carry on: the check works without it.")

# 4. Data agent
if (made_model or RETRY_AGENT) and not find(AGENT, "DataAgent"):
    try:
        from fabric.dataagent.client import create_data_agent
        agent = create_data_agent(AGENT)
        agent.add_datasource(MODEL, type="semantic_model")
        agent.publish()
        print("data agent created:", AGENT)
    except Exception as e:
        print(f"DATA AGENT NOT CREATED. By hand: New item > Data agent > add {MODEL}.\n ", e)

# ---------- CHECK: where do the model and the agent point? ----------
all_items = items()
known = {WS.lower(): "this workspace"}
known.update({i["id"].lower(): f"this workspace's {i['type']} '{i['displayName']}'" for i in all_items})
print("\nCHECK in workspace:", notebookutils.runtime.context["currentWorkspaceName"])
for name in [MODEL, AGENT]:
    item = next((i for i in all_items if i["displayName"] == name), None)
    if not item:
        print(f"\n{name}: not found in this workspace")
        continue
    print(f"\n{name}")
    parts = api.post(f"v1/workspaces/{WS}/items/{item['id']}/getDefinition",
                     lro_wait=True).json()["definition"]["parts"]
    seen = set()
    for p in parts:
        text = base64.b64decode(p["payload"]).decode("utf-8", "ignore")
        for line in text.splitlines():
            if not re.search(r"Sql\.Database|onelake|workspaceId|artifactId|itemId", line, re.I):
                continue
            for g in re.findall(r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}", line):
                if g.lower() not in seen:
                    seen.add(g.lower())
                    print("  ", g, "->", known.get(g.lower(), "ANOTHER WORKSPACE  <-- old connection"))
    if not seen:
        print("   no connection IDs found, check the lineage view")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import base64, re
import notebookutils
import sempy.fabric as fabric

MODEL, AGENT = "SM_BindTest", "DA_BindTest"

api = fabric.FabricRestClient()
WS = fabric.get_workspace_id()
all_items = api.get(f"v1/workspaces/{WS}/items").json()["value"]
known = {WS.lower(): "this workspace"}
known.update({i["id"].lower(): f"this workspace's {i['type']} '{i['displayName']}'" for i in all_items})

print("CHECK in workspace:", notebookutils.runtime.context["currentWorkspaceName"])
for name in [MODEL, AGENT]:
    item = next((i for i in all_items if i["displayName"] == name), None)
    if not item:
        print(f"\n{name}: not found in this workspace")
        continue
    print(f"\n{name}")
    parts = api.post(f"v1/workspaces/{WS}/items/{item['id']}/getDefinition",
                     lro_wait=True).json()["definition"]["parts"]
    seen = set()
    for p in parts:
        text = base64.b64decode(p["payload"]).decode("utf-8", "ignore")
        for line in text.splitlines():
            if not re.search(r"Sql\.Database|onelake|workspaceId|artifactId|itemId", line, re.I):
                continue
            for g in re.findall(r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}", line):
                if g.lower() not in seen:
                    seen.add(g.lower())
                    print("  ", g, "->", known.get(g.lower(), "ANOTHER WORKSPACE  <-- old connection"))
    if not seen:
        print("   no connection IDs found, check the lineage view")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import base64
import sempy.fabric as fabric

api = fabric.FabricRestClient()
WS = fabric.get_workspace_id()
all_items = api.get(f"v1/workspaces/{WS}/items").json()["value"]
agent = next(i for i in all_items if i["displayName"] == "DA_BindTest")
model = next(i for i in all_items if i["displayName"] == "SM_BindTest")
print("this workspace     :", WS)
print("this workspace's SM:", model["id"])

parts = api.post(f"v1/workspaces/{WS}/items/{agent['id']}/getDefinition",
                 lro_wait=True).json()["definition"]["parts"]
for p in parts:
    text = base64.b64decode(p["payload"]).decode("utf-8", "ignore")
    print("\n=====", p["path"], "=====")
    print(text[:1500])

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
