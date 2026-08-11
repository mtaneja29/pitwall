"""Precompute PitWall API responses into static JSON for CDN serving.

Runs against the live backend (which already parses and disk-caches sessions)
and writes files the frontend fetches directly from the static host —
skipping the backend entirely for these combos. The frontend picks static
vs live per-request via the manifest (see frontend/src/api.js).

Usage:
    python scripts/precompute.py

Edit YEAR / ROUNDS / SESSION below to change coverage. Sequential on purpose:
the backend serializes session loads behind a lock, so one request at a time
is what keeps the free tier from OOM-ing. The manifest is rewritten after
each race, so a partial/interrupted run is still fully usable.
"""
import json
import os
import time
import urllib.error
import urllib.request

API = os.environ.get("PITWALL_API", "https://pitwall-9t5c.onrender.com")
OUT = os.path.join(os.path.dirname(__file__), "..", "frontend", "public", "data")

# --- coverage: expand these to precompute more ---
YEAR = 2024
ROUNDS = [1, 8, 16, 24]  # Bahrain, Monaco, Monza, Abu Dhabi
SESSION = "Q"

manifest = {"schedule": [], "drivers": [], "telemetry": []}


def get(path, timeout=180, retries=2):
    # First load of a race can take 60-100s on the free tier; retry a couple
    # times before giving up so a single dropped connection isn't fatal.
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(f"{API}{path}", timeout=timeout) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt == retries:
                raise
            print(f"   retry after error: {e}")
            time.sleep(10)


def write(rel, data):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(data, f, separators=(",", ":"))  # compact: no whitespace


def save_manifest():
    write("manifest.json", manifest)


print(f"API: {API}")
print(f"schedule {YEAR}")
write(f"schedule/{YEAR}.json", get(f"/schedule?year={YEAR}"))
manifest["schedule"].append(str(YEAR))
save_manifest()

for rnd in ROUNDS:
    dkey = f"{YEAR}-{rnd}-{SESSION}"
    print(f"drivers {dkey}")
    drivers = get(f"/drivers?year={YEAR}&round={rnd}&session={SESSION}")
    write(f"drivers/{dkey}.json", drivers)
    manifest["drivers"].append(dkey)

    for d in drivers["drivers"]:
        code = d["code"]
        tkey = f"{dkey}-{code}"
        print(f"   telemetry {tkey}")
        try:
            tel = get(f"/telemetry?year={YEAR}&round={rnd}&driver={code}&session={SESSION}")
        except Exception as e:
            print(f"   SKIP {tkey}: {e}")
            continue
        write(f"telemetry/{tkey}.json", tel)
        manifest["telemetry"].append(tkey)
        time.sleep(1)  # be gentle on the free tier

    save_manifest()  # usable even if a later race fails

print(f"done: {len(manifest['telemetry'])} telemetry files, "
      f"{len(manifest['drivers'])} driver lists, {len(manifest['schedule'])} schedules")
