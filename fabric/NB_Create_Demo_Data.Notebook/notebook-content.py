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

%pip install -q semantic-link-labs fabric-data-agent-sdk
import time
import sempy.fabric as fabric
from sempy_labs import refresh_semantic_model
from sempy_labs.directlake import generate_direct_lake_semantic_model

LAKEHOUSE, AGENT, N = "LH_BindTest", "DA_BindTest_Multi", 5

api = fabric.FabricRestClient()
WS = fabric.get_workspace_id()

def find(name, kind):
    items = api.get(f"v1/workspaces/{WS}/items").json()["value"]
    return next((i for i in items if i["displayName"] == name and i["type"] == kind), None)

# 1. Lakehouse
lh = find(LAKEHOUSE, "Lakehouse")
if not lh:
    api.post(f"v1/workspaces/{WS}/lakehouses", lro_wait=True,
             json={"displayName": LAKEHOUSE, "creationPayload": {"enableSchemas": True}})
    while not lh:
        time.sleep(10)
        lh = find(LAKEHOUSE, "Lakehouse")
print("lakehouse:", LAKEHOUSE)

# 2. Five tables with data, five semantic models
for n in range(1, N + 1):
    table, model = f"bind_test_{n}", f"SM_BindTest_{n}"
    path = f"abfss://{WS}@onelake.dfs.fabric.microsoft.com/{lh['id']}/Tables/dbo/{table}"
    (spark.range(1, 100 * n + 1).selectExpr("id", "concat('row ', id) AS name")
          .write.format("delta").mode("overwrite").save(path))
    generate_direct_lake_semantic_model(dataset=model, tables=[f"dbo.{table}"],
                                        source=lh["id"], overwrite=True, refresh=False)
    print(f"created {model} on {table} ({100 * n} rows)")

for n in range(1, N + 1):
    for attempt in range(3):
        try:
            refresh_semantic_model(dataset=f"SM_BindTest_{n}")
            break
        except Exception:
            print(f"SM_BindTest_{n}: not ready, waiting 60 s")
            time.sleep(60)

# 3. One data agent that uses all five models
try:
    from fabric.dataagent.client import create_data_agent
    agent = create_data_agent(AGENT)
    for n in range(1, N + 1):
        agent.add_datasource(f"SM_BindTest_{n}", type="semantic_model")
    agent.publish()
    print("data agent created:", AGENT)
except Exception as e:
    print("DATA AGENT STEP FAILED:", str(e)[:200])
print(f"Open {AGENT} and confirm it lists the 5 models. If not, add them with 'Add sources'.")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

import base64, json, re, uuid
import sempy.fabric as fabric

N = 5
api = fabric.FabricRestClient()
WS = fabric.get_workspace_id()
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/dataAgent/definition"
TYPES = {"int64": "Int64", "string": "String", "double": "Double", "datetime": "DateTime",
         "boolean": "Boolean", "decimal": "Decimal"}

def get_items():
    return api.get(f"v1/workspaces/{WS}/items").json()["value"]

def find(name, kind):
    return next((i for i in get_items() if i["displayName"] == name and i["type"] == kind), None)

def get_parts(item_id):
    return api.post(f"v1/workspaces/{WS}/items/{item_id}/getDefinition",
                    lro_wait=True).json()["definition"]["parts"]

def part(path, obj):
    payload = base64.b64encode(json.dumps(obj, indent=2).encode("utf-8")).decode("ascii")
    return {"path": path, "payload": payload, "payloadType": "InlineBase64"}

def model_tables(model, fallback_table):
    """Tables and columns of a semantic model, read from its definition."""
    tables = []
    for p in get_parts(model["id"]):
        if not re.search(r"tables/.+\.tmdl$", p["path"]):
            continue
        text = base64.b64decode(p["payload"]).decode("utf-8")
        name = re.search(r"^table\s+(.+)$", text, re.M).group(1).strip().strip("'")
        head, *cols = re.split(r"^\s+column\s+", text, flags=re.M)
        tag = re.search(r"lineageTag:\s*(\S+)", head)
        children = []
        for c in cols:
            body = re.split(r"^\s+(?:partition|measure|hierarchy)\s", c, flags=re.M)[0]
            dtype = re.search(r"dataType:\s*(\S+)", body)
            ctag = re.search(r"lineageTag:\s*(\S+)", body)
            children.append({"id": ctag.group(1) if ctag else str(uuid.uuid4()),
                             "is_selected": True,
                             "display_name": c.splitlines()[0].strip().strip("'"),
                             "type": "semantic_model.column",
                             "data_type": TYPES.get(dtype.group(1).lower(), "String") if dtype else "String",
                             "description": None, "children": []})
        tables.append({"id": tag.group(1) if tag else str(uuid.uuid4()), "is_selected": True,
                       "display_name": name, "type": "semantic_model.table",
                       "description": None, "children": children})
    if not tables:   # definition not readable as TMDL: use the known test table
        cols = [("id", "Int64"), ("name", "String")]
        tables = [{"id": str(uuid.uuid4()), "is_selected": True, "display_name": fallback_table,
                   "type": "semantic_model.table", "description": None,
                   "children": [{"id": str(uuid.uuid4()), "is_selected": True, "display_name": c,
                                 "type": "semantic_model.column", "data_type": t,
                                 "description": None, "children": []} for c, t in cols]}]
    return tables

# ---------- create one agent per semantic model ----------
for n in range(1, N + 1):
    model_name, agent_name = f"SM_BindTest_{n}", f"DA_BindTest_{n}"
    model = find(model_name, "SemanticModel")
    if not model:
        print(f"{agent_name}: SKIPPED, {model_name} not found")
        continue
    source = {"$schema": f"{SCHEMA}/dataSource/1.0.0/schema.json",
              "artifactId": model["id"], "workspaceId": WS,
              "dataSourceInstructions": None, "displayName": model_name,
              "type": "semantic_model", "userDescription": None, "metadata": None,
              "elements": model_tables(model, f"bind_test_{n}")}
    definition = {"parts": [
        part("Files/Config/data_agent.json", {"$schema": f"{SCHEMA}/dataAgent/2.1.0/schema.json"}),
        part("Files/Config/draft/stage_config.json",
             {"$schema": f"{SCHEMA}/stageConfiguration/1.0.0/schema.json", "aiInstructions": None}),
        part(f"Files/Config/draft/semantic-model-{model_name}/datasource.json", source)]}
    existing = find(agent_name, "DataAgent")
    try:
        if existing:
            api.post(f"v1/workspaces/{WS}/items/{existing['id']}/updateDefinition",
                     json={"definition": definition}, lro_wait=True)
        else:
            api.post(f"v1/workspaces/{WS}/items", lro_wait=True,
                     json={"displayName": agent_name, "type": "DataAgent", "definition": definition})
    except Exception as e:
        print(f"{agent_name}: ERROR {str(e)[:300]}")

# ---------- verify: read each agent back ----------
print("\nVERIFY")
for n in range(1, N + 1):
    agent_name, model = f"DA_BindTest_{n}", find(f"SM_BindTest_{n}", "SemanticModel")
    agent = find(agent_name, "DataAgent")
    if not agent:
        print(f"   {agent_name:<16} NOT CREATED")
        continue
    attached = any("semantic-model-" in p["path"] and model and
                   model["id"] in base64.b64decode(p["payload"]).decode("utf-8", "ignore")
                   for p in get_parts(agent["id"]))
    print(f"   {agent_name:<16} " + (f"OK, source SM_BindTest_{n} attached" if attached
                                     else "SOURCE MISSING"))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
