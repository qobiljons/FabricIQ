# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

import base64, re
import sempy.fabric as fabric

api = fabric.FabricRestClient()
WS = fabric.get_workspace_id()
items = api.get(f"v1/workspaces/{WS}/items").json()["value"]
my_lakehouses = {i["displayName"]: i["id"] for i in items if i["type"] == "Lakehouse"}
my_ids = {v.lower() for v in my_lakehouses.values()}

ID = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"
ONELAKE = re.compile(rf"(onelake\.dfs\.fabric\.microsoft\.com/)({ID})/({ID})")
old_names, failed = {}, False

def same_named_lakehouse(old_ws, old_lh):
    key = (old_ws.lower(), old_lh.lower())
    if key not in old_names:
        try:
            old_names[key] = api.get(f"v1/workspaces/{old_ws}/items/{old_lh}").json()["displayName"]
        except Exception:
            old_names[key] = None
    return my_lakehouses.get(old_names[key]), old_names[key]

for m in sorted((i for i in items if i["type"] == "SemanticModel"), key=lambda i: i["displayName"]):
    url = f"v1/workspaces/{WS}/semanticModels/{m['id']}"
    try:
        parts = api.post(f"{url}/getDefinition", lro_wait=True).json()["definition"]["parts"]
        parts = [p for p in parts if p["path"] != ".platform"]
        c, problems = {"found": 0, "changed": 0}, []
        for p in parts:
            text = base64.b64decode(p["payload"]).decode("utf-8")

            def swap(mt):
                c["found"] += 1
                old_ws, old_lh = mt.group(2), mt.group(3)
                if old_ws.lower() == WS.lower() and old_lh.lower() in my_ids:
                    return mt.group(0)
                new_lh, name = same_named_lakehouse(old_ws, old_lh)
                if not new_lh:
                    problems.append(f"no lakehouse named '{name}' here" if name
                                    else "cannot read the old lakehouse's name")
                    return mt.group(0)
                c["changed"] += 1
                return f"{mt.group(1)}{WS}/{new_lh}"

            p["payload"] = base64.b64encode(ONELAKE.sub(swap, text).encode("utf-8")).decode("ascii")

        if problems:
            status, failed = "NOT FIXED: " + "; ".join(sorted(set(problems))), True
        elif c["found"] == 0:
            status = "no lakehouse connection found, skipped"
        elif c["changed"] == 0:
            status = "OK, already this workspace"
        else:
            api.post(f"{url}/updateDefinition", json={"definition": {"parts": parts}}, lro_wait=True)
            status = "FIXED: was the old workspace, now this workspace"
    except Exception as e:
        status, failed = f"ERROR: {str(e)[:150]}", True
    print(f"{m['displayName']:<24} {status}")

if failed:
    raise RuntimeError("Some semantic models were not fixed. See the list above.")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
