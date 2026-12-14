# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

import os, csv, sys, time
import requests, pandas as pd
from requests_oauthlib import OAuth1

DRY_RUN = False

MATCH_FILE = "/lakehouse/default/Files/CustomerMapping_Review.xlsx"
SHEET_NAME = "1 Confirmed Matches"

COL_NETSUITE_ID  = "NetSuiteID"
COL_FILEMAKER_ID = "FileMakerID"
COL_STORED_FM_ID = "Stored FM ID"
COL_NS_NAME      = "NetSuite Name"
COL_FM_NAME      = "FileMaker Name"

FIELD_ID = "custentityid_filemaker"

ACCOUNT_ID_HYPHEN     = "6260614-sb1"
ACCOUNT_ID_UNDERSCORE = "6260614_SB1"
BASE_URL = f"https://{ACCOUNT_ID_HYPHEN}.suitetalk.api.netsuite.com/services/rest/record/v1"

REQUEST_DELAY_SECONDS = 0.35
MAX_RETRIES = 4
TIMEOUT = 30

OUT_DIR     = "output"
REPORT_PATH = os.path.join(OUT_DIR, "update_report.csv")
REVIEW_PATH = os.path.join(OUT_DIR, "held_for_review.csv")
CONFLICT_PATH = os.path.join(OUT_DIR, "stored_vs_matched_conflicts.csv")
REPORT_FIELDS = ["netsuite_id", "filemaker_id", "status", "http_status", "error"]
FATAL_HTTP = (400, 401, 403, 404)


def get_auth():
    return OAuth1(
        client_key=CONSUMER_KEY,
        client_secret=CONSUMER_SECRET,
        resource_owner_key=TOKEN_ID,
        resource_owner_secret=TOKEN_SECRET,
        realm=ACCOUNT_ID_UNDERSCORE,
        signature_method="HMAC-SHA256",
        signature_type="AUTH_HEADER",
    )

def load_and_partition():
    df = pd.read_excel(MATCH_FILE, sheet_name=SHEET_NAME)

    missing = {COL_NETSUITE_ID, COL_FILEMAKER_ID, COL_STORED_FM_ID} - set(df.columns)
    if missing:
        raise ValueError(f"Sheet is missing columns: {missing}. Actual: {list(df.columns)}")

    total = len(df)

    for col in (COL_NETSUITE_ID, COL_FILEMAKER_ID):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=[COL_NETSUITE_ID, COL_FILEMAKER_ID])
    df[COL_NETSUITE_ID] = df[COL_NETSUITE_ID].astype("int64")
    df[COL_FILEMAKER_ID] = df[COL_FILEMAKER_ID].astype("int64")

    dupe_ns = df[df.duplicated(subset=[COL_NETSUITE_ID], keep=False)]
    if len(dupe_ns):
        raise ValueError(f"{len(dupe_ns)} rows share a NetSuiteID. Resolve before writing.")

    stored = df[df[COL_STORED_FM_ID].notna()].copy()
    stored["_stored_num"] = pd.to_numeric(stored[COL_STORED_FM_ID], errors="coerce")
    conflicts = stored[stored["_stored_num"] != stored[COL_FILEMAKER_ID].astype("float64")]

    already_set = df[COL_STORED_FM_ID].notna()
    shared_fm   = df.duplicated(subset=[COL_FILEMAKER_ID], keep=False)

    held_back = df[~already_set & shared_fm].copy()
    to_write  = df[~already_set & ~shared_fm].copy().reset_index(drop=True)

    print(f"rows {total} | skip stored {int(already_set.sum())} | "
          f"conflicts {len(conflicts)} | held {len(held_back)} | queued {len(to_write)}")

    if len(conflicts):
        conflicts.drop(columns=["_stored_num"]).to_csv(CONFLICT_PATH, index=False)

    return to_write, held_back


def export_held_back(held):
    if held.empty:
        return
    cols = [c for c in (COL_FILEMAKER_ID, COL_NETSUITE_ID, COL_NS_NAME,
                        COL_FM_NAME, "How it matched") if c in held.columns]
    held.sort_values([COL_FILEMAKER_ID]).to_csv(REVIEW_PATH, index=False, columns=cols or None)
    print(f"held {len(held)} rows / {held[COL_FILEMAKER_ID].nunique()} FileMaker IDs -> {REVIEW_PATH}")


def load_completed():
    if not os.path.exists(REPORT_PATH):
        return set()
    done = set()
    with open(REPORT_PATH, newline="") as f:
        for row in csv.DictReader(f):
            if row.get("status") == "OK":
                done.add(str(row["netsuite_id"]))
    if done:
        print(f"resume: {len(done)} already written, skipping")
    return done


def verify_field(session, auth):
    probe = pd.read_excel(MATCH_FILE, sheet_name=SHEET_NAME)
    _p = pd.to_numeric(probe[COL_STORED_FM_ID], errors="coerce")
    probe = probe[_p.notna() & (_p % 1 == 0)]
    if probe.empty:
        print("no clean stored value to probe; confirm FIELD_ID manually")
        return

    row = probe.iloc[0]
    ns_id = int(row[COL_NETSUITE_ID])
    expected = int(row[COL_STORED_FM_ID])

    r = session.get(f"{BASE_URL}/customer/{ns_id}", auth=auth, timeout=TIMEOUT)
    if r.status_code != 200:
        sys.exit(f"verification GET on customer {ns_id} failed: {r.status_code} {r.text[:400]}")

    body = r.json()
    if FIELD_ID not in body:
        print(f"FIELD_ID '{FIELD_ID}' not present on customer {ns_id} (expected {expected})")
        for k in sorted(k for k in body if k.startswith("custentity")):
            print(f"    {k} = {body[k]!r}")
        sys.exit("set FIELD_ID correctly and re-run")

    actual = body[FIELD_ID]
    print(f"field ok: customer {ns_id} {FIELD_ID} = {actual!r} "
          f"(type {type(actual).__name__}, sheet {expected})")
    if str(actual).strip() != str(expected):
        print("  WARNING: stored value differs from sheet")


def update_customer(session, auth, ns_id, fm_id):
    url = f"{BASE_URL}/customer/{ns_id}"
    payload = {FIELD_ID: str(fm_id)}

    if DRY_RUN:
        return {"netsuite_id": ns_id, "filemaker_id": fm_id,
                "status": "DRY_RUN", "http_status": "", "error": ""}

    last = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.patch(url, json=payload, auth=auth, timeout=TIMEOUT)
        except requests.RequestException as e:
            last = str(e)[:400]
            time.sleep(2 ** attempt)
            continue

        if resp.status_code in (200, 204):
            return {"netsuite_id": ns_id, "filemaker_id": fm_id,
                    "status": "OK", "http_status": resp.status_code, "error": ""}

        if resp.status_code in FATAL_HTTP:
            return {"netsuite_id": ns_id, "filemaker_id": fm_id,
                    "status": f"FAILED_{resp.status_code}",
                    "http_status": resp.status_code, "error": resp.text[:500]}

        wait = int(resp.headers.get("Retry-After", 2 ** attempt)) if resp.status_code == 429 else 2 ** attempt
        last = resp.text[:500]
        if attempt < MAX_RETRIES:
            print(f"    id={ns_id} -> {resp.status_code}, retry in {wait}s ({attempt}/{MAX_RETRIES})")
            time.sleep(wait)

    return {"netsuite_id": ns_id, "filemaker_id": fm_id,
            "status": "FAILED_RETRIES_EXHAUSTED", "http_status": "", "error": last or ""}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    to_write, held_back = load_and_partition()
    export_held_back(held_back)

    auth = get_auth()
    completed = load_completed()

    new_report = not os.path.exists(REPORT_PATH)
    counts = {"OK": 0, "DRY_RUN": 0, "SKIPPED": 0, "FAILED": 0}

    with requests.Session() as session:
        session.headers.update({"Content-Type": "application/json",
                                "Accept": "application/json"})

        verify_field(session, auth)

        if DRY_RUN:
            print("DRY RUN -- nothing is written")
        else:
            print(f"LIVE RUN -- PATCHing {len(to_write) - len(completed)} records")

        with open(REPORT_PATH, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=REPORT_FIELDS)
            if new_report:
                writer.writeheader()

            total = len(to_write)
            try:
                for i, row in to_write.iterrows():
                    ns_id = int(row[COL_NETSUITE_ID])
                    fm_id = int(row[COL_FILEMAKER_ID])

                    if str(ns_id) in completed:
                        counts["SKIPPED"] += 1
                        continue

                    result = update_customer(session, auth, ns_id, fm_id)
                    writer.writerow(result)
                    f.flush()

                    counts[result["status"] if result["status"] in counts else "FAILED"] += 1

                    if result["status"].startswith("FAILED") or (i + 1) % 100 == 0:
                        print(f"[{i + 1}/{total}] {result['status']} NS {ns_id} -> FM {fm_id} "
                              f"{result['error'][:120]}")

                    time.sleep(REQUEST_DELAY_SECONDS)

            except KeyboardInterrupt:
                print("interrupted -- progress saved, re-run to resume")

    print("--- summary ---")
    for k, v in counts.items():
        print(f"  {k:<8} {v}")
    print(f"  report {REPORT_PATH}")
    if DRY_RUN:
        print("DRY RUN. Set DRY_RUN = False to write for real.")


main()

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
