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

# Fabric Notebook'ga (PySpark/Python) to'liq paste qiling va Run qiling.
# Notebook qaysi workspace'da bo'lsa, semantic model o'sha yerda yaratiladi.
import base64, time, requests
import sempy.fabric as fabric

MODEL_NAME = "RLS_Demo"
WS_ID = fabric.get_workspace_id()
TOKEN = notebookutils.credentials.getToken("pbi")
HDR = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
API = "https://api.fabric.microsoft.com/v1"

pbism = '{"version": "4.0", "settings": {}}'

database_tmdl = """database
	compatibilityLevel: 1604
"""

model_tmdl = """model Model
	culture: en-US
	defaultPowerBIDataSourceVersion: powerBI_V3

ref table UserRole
ref table Projects
ref role RLS_Users
"""

userrole_tmdl = """table UserRole

	column Email
		dataType: string
		sourceColumn: Email

	column Role
		dataType: string
		sourceColumn: Role

	partition UserRole = m
		mode: import
		source =
				let
					Source = #table(
						type table [Email = text, Role = text],
						{
							{"sarvar.bosimbekov@diservicesinc.com", "Member"},
							{"qobil.khayrullayev@diservicesinc.com", "Admin"}
						}
					)
				in
					Source
"""

projects_tmdl = """table Projects

	column ProjectId
		dataType: int64
		sourceColumn: ProjectId

	column ProjectName
		dataType: string
		sourceColumn: ProjectName

	column Budget
		dataType: int64
		sourceColumn: Budget

	column Visibility
		dataType: string
		sourceColumn: Visibility

	measure 'Total Budget' = SUM(Projects[Budget])

	partition Projects = m
		mode: import
		source =
				let
					Source = #table(
						type table [ProjectId = Int64.Type, ProjectName = text, Budget = Int64.Type, Visibility = text],
						{
							{1, "Website Redesign", 10000, "Public"},
							{2, "Mobile App", 25000, "Public"},
							{3, "CRM Migration", 40000, "Public"},
							{4, "Merger Plan X", 500000, "Confidential"},
							{5, "Salary Review 2026", 120000, "Confidential"}
						}
					)
				in
					Source
"""

# Admin hammasini ko'radi, Member faqat Public'ni ko'radi, UserRole'da yo'q user hech narsa ko'rmaydi.
role_tmdl = """role RLS_Users
	modelPermission: read

	tablePermission Projects =
			VAR _role =
				LOOKUPVALUE(
					UserRole[Role],
					UserRole[Email], LOWER(USERPRINCIPALNAME())
				)
			RETURN
				_role = "Admin"
					|| ( _role = "Member" && Projects[Visibility] = "Public" )
"""

files = {
    "definition.pbism": pbism,
    "definition/database.tmdl": database_tmdl,
    "definition/model.tmdl": model_tmdl,
    "definition/tables/UserRole.tmdl": userrole_tmdl,
    "definition/tables/Projects.tmdl": projects_tmdl,
    "definition/roles/RLS_Users.tmdl": role_tmdl,
}
parts = [
    {"path": p, "payload": base64.b64encode(c.encode()).decode(), "payloadType": "InlineBase64"}
    for p, c in files.items()
]

r = requests.post(f"{API}/workspaces/{WS_ID}/semanticModels", headers=HDR,
                  json={"displayName": MODEL_NAME, "definition": {"parts": parts}})
print("Create:", r.status_code, r.text[:500])
r.raise_for_status()

if r.status_code == 202:  # long-running operation
    op_url = r.headers["Location"]
    while True:
        time.sleep(int(r.headers.get("Retry-After", 3)))
        s = requests.get(op_url, headers=HDR).json()
        print("Status:", s.get("status"))
        if s.get("status") in ("Succeeded", "Failed"):
            if s["status"] == "Failed":
                raise RuntimeError(s)
            break

# Ma'lumotlarni yuklash (import mode -> refresh kerak)
time.sleep(5)
fabric.refresh_dataset(MODEL_NAME, workspace=WS_ID, refresh_type="full")
print("Refresh boshlandi. Model tayyor:", MODEL_NAME)


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

from pyspark.sql.types import DateType
from datetime import date

user_schema = StructType([
    StructField("user_id",    IntegerType(), False),
    StructField("first_name", StringType(),  False),
    StructField("last_name",  StringType(),  False),
    StructField("email",      StringType(),  True),
    StructField("country_id", IntegerType(), True),
    StructField("created_at", DateType(),    True),
])

user_data = [
    (101, "Qobiljon",   "Xayrullayev",    "qobil.khayrullayev@diservicesinc.com",   1, date(2025, 1, 15)),
    (102, "Sarvar",   "Bosimbekov",  "sarvar.bosimbekov@diservicesinc.com", 2, date(2025, 2, 3)),
]

df_user = spark.createDataFrame(user_data, user_schema)
df_user.write.format("delta").mode("overwrite").saveAsTable("user")
display(df_user)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
