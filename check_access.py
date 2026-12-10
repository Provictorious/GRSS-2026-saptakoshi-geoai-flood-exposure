#!/usr/bin/env python
"""
Authors: Navid Al Faiyaz Provi and Jameel Ahmed
Course: Earth Observation and GeoAI for Climate-Resilient Urban Systems — IEEE GRSS School 2026
Host: Interdisciplinary Transformation University (IT:U), Linz, Austria
Submitted to: Dr. Shaily Gandhi


Preflight check - run this BEFORE the notebook (about 1-2 minutes).

    python check_access.py

It tests, one by one, everything the notebook needs from the internet:
  1. Python libraries        4. Can pixels really be READ (Sentinel-1 / Sentinel-2 / DEM)
  2. Planetary Computer STAC  5. Open-Meteo (ERA5-Land rainfall)
  3. Scenes exist for the AOI 6. Overpass (OpenStreetMap)
and prints PASS / WARN / FAIL with the exact fix for each problem.
"""
import importlib, os, sys, time

BBOX = [86.85, 26.45, 87.20, 26.78]
WINDOWS = {"s1_pre": "2024-05-01/2024-06-10", "s1_post": "2024-09-27/2024-10-08", "s2_pre": "2024-04-15/2024-05-30"}
STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
RESULTS = []

def report(name, status, msg=""):
    RESULTS.append((name, status, msg))
    print(f"[{status:4}] {name}" + (f"  ->  {msg}" if msg else ""), flush=True)

# 1 ------------------------------------------------------------------ libraries
needed = ["numpy", "pandas", "scipy", "sklearn", "matplotlib", "requests", "xarray", "rioxarray", "rasterio",
          "geopandas", "shapely", "folium", "pystac_client", "planetary_computer", "odc.stac"]
missing = []
for m in needed:
    try: importlib.import_module(m)
    except Exception: missing.append(m)
if missing:
    report("Python libraries", "FAIL", "missing: " + ", ".join(missing) + "  -> pip install -r requirements.txt")
    print("\nInstall the libraries first, then re-run this script."); sys.exit(1)
report("Python libraries", "PASS")

import requests, rasterio, pystac_client, planetary_computer
HEAD = {"User-Agent": "GRSS-GeoAI-flood-student-project/1.0 (preflight)"}
if os.environ.get("PC_SDK_SUBSCRIPTION_KEY"):
    report("PC_SDK_SUBSCRIPTION_KEY", "PASS", "environment variable is set")
else:
    report("PC_SDK_SUBSCRIPTION_KEY", "WARN", "not set - Sentinel-1 RTC probably needs it (README section 3)")

# 2 ------------------------------------------------------------------ STAC reachable
try:
    r = requests.get(STAC_URL, headers=HEAD, timeout=30); r.raise_for_status()
    report("Planetary Computer STAC reachable", "PASS")
except Exception as e:
    report("Planetary Computer STAC reachable", "FAIL", f"{type(e).__name__}: {str(e)[:100]} -> firewall/proxy? ask IT to allow planetarycomputer.microsoft.com and *.blob.core.windows.net")
    print("\nWithout STAC access the satellite download cannot work from this machine."); sys.exit(1)

cat = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)

# 3 ------------------------------------------------------------------ scenes exist
probes = {}
def count(label, **kw):
    try:
        items = list(cat.search(max_items=60, bbox=BBOX, **kw).item_collection())
        probes[label] = items
        report(f"Scenes: {label}", "PASS" if items else "FAIL", f"{len(items)} found" + ("" if items else " - nothing for this AOI/time window"))
    except Exception as e:
        probes[label] = []
        txt = f"{type(e).__name__}: {str(e)[:140]}"
        hint = "  (Sentinel-1 RTC access restriction -> set PC_SDK_SUBSCRIPTION_KEY, README section 3)" if "s1" in label and any(k in txt.lower() for k in ("401", "403", "forbidden", "unauthor", "token")) else ""
        report(f"Scenes: {label}", "FAIL", txt + hint)

count("S1 RTC pre-flood",  collections=["sentinel-1-rtc"], datetime=WINDOWS["s1_pre"])
count("S1 RTC post-flood", collections=["sentinel-1-rtc"], datetime=WINDOWS["s1_post"])
count("S2 L2A pre-flood",  collections=["sentinel-2-l2a"], datetime=WINDOWS["s2_pre"], query={"eo:cloud_cover": {"lt": 60}})
count("Copernicus DEM",    collections=["cop-dem-glo-30"])
count("JRC surface water", collections=["jrc-gsw"])

# 4 ------------------------------------------------------------------ pixels readable
def read_test(label, item, asset):
    if item is None:
        report(f"Read pixels: {label}", "WARN", "skipped (no scene)"); return
    try:
        href = item.assets[asset].href
        with rasterio.Env(GDAL_HTTP_MAX_RETRY=2, GDAL_HTTP_RETRY_DELAY=1):
            with rasterio.open(href) as src:
                win = rasterio.windows.Window(src.width // 2, src.height // 2, 32, 32)
                arr = src.read(1, window=win)
        report(f"Read pixels: {label}", "PASS", f"read {arr.shape} block from {item.id[:40]}")
    except Exception as e:
        report(f"Read pixels: {label}", "FAIL", f"{type(e).__name__}: {str(e)[:140]}")

read_test("Sentinel-1 RTC (VV)", probes["S1 RTC post-flood"][0] if probes["S1 RTC post-flood"] else None, "vv")
read_test("Sentinel-2 (B04)",    probes["S2 L2A pre-flood"][0]  if probes["S2 L2A pre-flood"]  else None, "B04")
read_test("Copernicus DEM",      probes["Copernicus DEM"][0]    if probes["Copernicus DEM"]    else None, "data")

# 5 ------------------------------------------------------------------ Open-Meteo
try:
    r = requests.get("https://archive-api.open-meteo.com/v1/archive", headers=HEAD, timeout=40,
                     params=dict(latitude=26.6, longitude=87.0, start_date="2024-09-25", end_date="2024-09-29",
                                 daily="precipitation_sum", models="era5_land", timezone="UTC"))
    r.raise_for_status()
    vals = r.json()["daily"]["precipitation_sum"]
    report("Open-Meteo ERA5-Land", "PASS", f"daily rain 25-29 Sep 2024 at 26.6N/87.0E: {vals}")
except Exception as e:
    report("Open-Meteo ERA5-Land", "FAIL", f"{type(e).__name__}: {str(e)[:120]}  (HTTP 429 = rate limit, wait a few minutes)")

# 6 ------------------------------------------------------------------ Overpass
ok = False
for url in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
    try:
        r = requests.post(url, data={"data": '[out:json][timeout:25];node["place"="town"](26.55,86.85,26.75,87.2);out count;'}, headers=HEAD, timeout=40)
        r.raise_for_status(); r.json(); ok = True
        report("Overpass (OpenStreetMap)", "PASS", url); break
    except Exception as e:
        last = f"{type(e).__name__}: {str(e)[:100]}"
if not ok:
    report("Overpass (OpenStreetMap)", "FAIL", last + "  -> see README troubleshooting (Geofabrik fallback)")

# summary ------------------------------------------------------------------
print("\n================ SUMMARY ================")
bad = [r for r in RESULTS if r[1] == "FAIL"]
if not bad:
    print("Everything required is reachable. Open the notebook and run it top to bottom.")
else:
    for n, s, m in bad: print(f" - {n}: {m}")
    if any("S1" in n or "Sentinel-1" in n for n, s, m in bad):
        print("\nSentinel-1 problem -> README section 3 (subscription key) or section 11 (Plan B: ASF on-demand RTC).")
sys.exit(1 if bad else 0)
