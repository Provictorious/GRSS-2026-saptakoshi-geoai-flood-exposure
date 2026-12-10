#!/usr/bin/env python
"""
Authors: Navid Al Faiyaz Provi and Jameel Ahmed
Course: Earth Observation and GeoAI for Climate-Resilient Urban Systems — IEEE GRSS School 2026
Host: Interdisciplinary Transformation University (IT:U), Linz, Austria
Submitted to: Dr. Shaily Gandhi


PLAN B for Sentinel-1: build data/raw/s1_pre_vv.tif and data/raw/s1_post_vv.tif from RTC GeoTIFFs you obtained elsewhere
(e.g. ASF Vertex "On Demand" RTC products, which are free with a NASA Earthdata login - see README: Sentinel-1 fallback).

Folder layout expected (put the *_VV.tif files there, unzipped):
    data/external_s1/pre/   -> acquisitions from the dry baseline window (May-June 2024)
    data/external_s1/post/  -> acquisitions right after the flood (27 Sep - 08 Oct 2024)

Run (Cell 3 of the notebook must have produced data/raw/copernicus_dem_60m.tif first - it defines the target grid):
    python prepare_external_s1.py                # default: power scale (HyP3 default)
    python prepare_external_s1.py --scale db     # if you downloaded dB products
    python prepare_external_s1.py --scale amplitude

What it does: reads every VV GeoTIFF, treats 0 / NaN as nodata, converts to linear power, resamples (average) onto the exact
60 m DEM grid, takes the per-pixel median per window and writes the two GeoTIFFs the notebook expects.
"""
import argparse, sys
from pathlib import Path
import numpy as np
import rioxarray
from rasterio.enums import Resampling

ap = argparse.ArgumentParser()
ap.add_argument("--pre-dir",  default="data/external_s1/pre")
ap.add_argument("--post-dir", default="data/external_s1/post")
ap.add_argument("--grid",     default="data/raw/copernicus_dem_60m.tif")
ap.add_argument("--out-dir",  default="data/raw")
ap.add_argument("--scale", choices=["power", "amplitude", "db"], default="power")
a = ap.parse_args()

if not Path(a.grid).exists():
    sys.exit(f"Target grid {a.grid} not found - run Cell 3 first (the DEM download is independent of Sentinel-1).")
grid = rioxarray.open_rasterio(a.grid, masked=True).squeeze("band", drop=True)

def build(folder, outname):
    files = sorted(Path(folder).glob("*.tif")) + sorted(Path(folder).glob("*.tiff"))
    vv = [f for f in files if "vv" in f.name.lower()] or files
    if not vv:
        sys.exit(f"No GeoTIFFs found in {folder}")
    layers = []
    for f in vv:
        da = rioxarray.open_rasterio(f, masked=True).squeeze("band", drop=True).astype("float32")
        da = da.where(da != 0)                                   # 0 = nodata in HyP3 products
        if a.scale == "amplitude": da = da ** 2
        elif a.scale == "db":      da = 10 ** (da / 10.0)
        da = da.where(da > 0)
        layers.append(da.rio.reproject_match(grid, resampling=Resampling.average))
        print(f"   {f.name}: median linear VV = {float(np.nanmedian(layers[-1])):.4f}")
    med = np.nanmedian(np.stack([l.values for l in layers]), axis=0).astype("float32")
    out = grid.copy(data=med)
    for k in ("_FillValue", "nodata", "missing_value"): out.attrs.pop(k, None)
    for k in ("_FillValue", "missing_value"): out.encoding.pop(k, None)
    out = out.rio.write_nodata(np.nan, encoded=True)
    path = Path(a.out_dir) / outname
    out.rio.to_raster(path, compress="deflate")
    print(f"-> wrote {path}  ({len(vv)} scenes, valid {np.isfinite(med).mean()*100:.1f}%)")

print("PRE-flood:");  build(a.pre_dir,  "s1_pre_vv.tif")
print("POST-flood:"); build(a.post_dir, "s1_post_vv.tif")
print("Done. Re-run notebook Cell 3 (it will skip cached files) and continue with Cell 4.")
