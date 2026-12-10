# Saptakoshi GeoAI — Flood Susceptibility Modelling and Critical-Infrastructure Exposure Mapping
 
**Authors:** Navid Al Faiyaz Provi · Jameel Ahmed
 
**Course:** Earth Observation and GeoAI for Climate-Resilient Urban Systems — IEEE GRSS School 2026  
**Host:** Interdisciplinary Transformation University (IT:U), Linz, Austria  
**Submitted to:** Dr. Shaily Gandhi
 
![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Status](https://img.shields.io/badge/status-research%20prototype-orange)
 
A reproducible, cloud-native workflow that fuses **Sentinel-1 radar, Sentinel-2 optical imagery, a Copernicus DEM, JRC surface-water history, ERA5 rainfall and OpenStreetMap** to
(1) map the flooding caused by the 26–28 September 2024 monsoon storm in the Saptakoshi (Koshi) floodplain of south-eastern Nepal,
(2) train a **spatially cross-validated** machine-learning model that predicts flood susceptibility without river-gauge data, and
(3) quantify how many kilometres of road, how many bridges and how many settlements lie in high-susceptibility zones.
 
---
 
## Table of contents
 
1. [Motivation and research question](#1-motivation-and-research-question)
2. [Study area and event](#2-study-area-and-event)
3. [Method at a glance](#3-method-at-a-glance)
4. [Datasets](#4-datasets)
5. [Repository structure](#5-repository-structure)
6. [Getting started](#6-getting-started)
7. [Running the pipeline](#7-running-the-pipeline)
8. [Outputs and how to view the results](#8-outputs-and-how-to-view-the-results)
9. [Data preprocessing in detail](#9-data-preprocessing-in-detail)
10. [Modelling and exposure methodology](#10-modelling-and-exposure-methodology)
11. [Configuration reference](#11-configuration-reference)
12. [Reproducibility and testing status](#12-reproducibility-and-testing-status)
13. [Limitations](#13-limitations)
14. [Troubleshooting](#14-troubleshooting)
15. [Sentinel-1 fallback (no Planetary Computer key)](#15-sentinel-1-fallback-no-planetary-computer-key)
16. [Future work](#16-future-work)
17. [License, citation and acknowledgements](#17-license-citation-and-acknowledgements)
18. [References](#18-references)
 
---
 
## 1. Motivation and research question
 
Monsoon floods on Nepal's Terai plain repeatedly cut transport lifelines and displace rural communities. River gauges are sparse and are often damaged when discharge peaks,
and optical satellites are blind under monsoon cloud. C-band synthetic aperture radar (SAR) sees through cloud, so it can provide objective flood observations when they are needed.
 
> **Research question.** Can a spatially cross-validated GeoAI pipeline — combining Sentinel-1 SAR inundation labels, pre-flood Sentinel-2 indices, Copernicus DEM
> hydro-topographic derivatives and storm rainfall — predict floodplain inundation susceptibility without local stream gauges, and quantify flood exposure along critical roads
> and settlements?
 
Objectives:
 
1. Delineate observed inundation with Sentinel-1 backscatter change detection, masked by slope and permanent water.
2. Predict susceptibility with interpretable hydro-geomorphic predictors, evaluated under strict **spatial-block cross-validation** to avoid spatial leakage.
3. Quantify the exposure of OpenStreetMap roads, bridges and settlements.
4. Keep everything reproducible: public APIs, cached data, a single parameterised notebook.
 
## 2. Study area and event
 
| | |
|---|---|
| Region | Saptakoshi floodplain and Mahendra (East–West) Highway corridor, Sunsari and Saptari districts, Nepal |
| Bounding box (WGS84) | 86.85°E – 87.20°E, 26.45°N – 26.78°N (≈ 35 × 37 km, ≈ 1 270 km²) |
| Grid | UTM 45N (EPSG:32645), 60 m pixels (≈ 580 × 610) |
| Flood event | Monsoon storm of 26–28 September 2024 |
| Radar baseline / post-flood | 2024-05-01 → 2024-06-10 / 2024-09-27 → 2024-10-08 |
| Optical baseline | 2024-04-15 → 2024-05-30 |
| Rainfall window | 2024-09-25 → 2024-09-29 |
 
All of these are parameters in notebook **Cell 2**, so the workflow can be moved to another basin or event by editing one cell.
 
## 3. Method at a glance
 
```mermaid
flowchart LR
    A[STAC: Sentinel-1/2, DEM, JRC] --> P
    B[Open-Meteo: ERA5 rain] --> P
    C[Overpass: OSM roads, places] --> X
    P[Cell 5<br/>Preprocessing + QC] --> F[Cells 6-7<br/>SAR flood labels<br/>+ 7 predictors]
    F --> M[Cell 8<br/>Spatial-block CV<br/>RF vs HistGB]
    M --> S[(Susceptibility GeoTIFF)]
    S --> X[Cell 9<br/>Infrastructure exposure]
    F --> X
    X --> O[Cells 10-12<br/>Figures, web map,<br/>results summary]
```
 
| Stage | Notebook cells | Result |
|---|---|---|
| Setup and parameters | 1–2 | folders, all constants in one place |
| Data acquisition | 3–4 | cached rasters / CSV / GeoJSON in `data/raw/` |
| **Data preprocessing and QC** | 5 | harmonised layers, QC table, quick-look figure |
| Feature engineering and labels | 6–7 | `feature_stack.npz`, `sar_flood_label.tif` |
| GeoAI modelling | 8 | metrics, feature importance, `geoai_susceptibility_prob.tif` |
| Exposure analysis | 9 | road / bridge / settlement tables and GeoJSON |
| Outputs | 10–12 | 300-dpi figures, interactive map, `results_summary.md`, results ZIP |
 
## 4. Datasets
 
All data are public. Nothing is downloaded by hand: the notebook asks each service only for the study area and streams just those pixels
(Cloud-Optimized GeoTIFF byte ranges through `odc-stac`).
 
| # | Dataset | Used for | Resolution | Access (what the code calls) | Account | Cached file(s) |
|---|---|---|---|---|---|---|
| 1 | **Sentinel-1 RTC** (VV, gamma-0 power) | Pre/post-flood change detection → flood labels | 10 m native | Microsoft Planetary Computer STAC `sentinel-1-rtc` | **Subscription key** (see [6.2](#62-sentinel-1-access)) | `s1_pre_vv.tif`, `s1_post_vv.tif` |
| 2 | **Sentinel-2 L2A** (B03, B04, B08, SCL) | Pre-flood NDVI / NDWI, cloud mask | 10 m native | same STAC, `sentinel-2-l2a` | none | `s2_pre_green/red/nir.tif` |
| 3 | **Copernicus DEM GLO-30** | Elevation, slope, relief, HAND proxy | 30 m | same STAC, `cop-dem-glo-30` | none | `copernicus_dem_60m.tif` |
| 4 | **JRC Global Surface Water** (occurrence) | Mask of permanent river channels | 30 m | same STAC, `jrc-gsw` | none | `jrc_water_occurrence.tif` |
| 5 | **ERA5 / ERA5-Land** daily precipitation | 5-day storm rainfall predictor | ≈ 9–31 km | REST `https://archive-api.open-meteo.com/v1/archive` (16 points, `models=era5_seamless`) | none (free, non-commercial, rate-limited) | `era5_storm_rainfall_grid.csv` |
| 6 | **OpenStreetMap** roads, bridges, places | Assets for the exposure analysis | vector | Overpass API `https://overpass-api.de/api/interpreter` | none | `osm_roads.geojson`, `osm_settlements.geojson` |
 
Browse the catalogues: [Sentinel-1 RTC](https://planetarycomputer.microsoft.com/dataset/sentinel-1-rtc) ·
[Sentinel-2 L2A](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a) ·
[Copernicus DEM](https://planetarycomputer.microsoft.com/dataset/cop-dem-glo-30) ·
[JRC GSW](https://planetarycomputer.microsoft.com/dataset/jrc-gsw) ·
[Open-Meteo historical API](https://open-meteo.com/en/docs/historical-weather-api) ·
[Geofabrik Nepal extract](https://download.geofabrik.de/asia/nepal.html).
 
**Network requirements.** HTTPS access to `planetarycomputer.microsoft.com`, `*.blob.core.windows.net`, `archive-api.open-meteo.com` and `overpass-api.de`.
`check_access.py` verifies this (section 6.4).
 
**Licences and attribution of the input data**
 
| Data | Terms |
|---|---|
| Sentinel-1 / Sentinel-2 | Free, full and open (Copernicus). Credit: *Contains modified Copernicus Sentinel data [2024]*. Sentinel-1 RTC processing by Catalyst, hosted on Planetary Computer |
| Copernicus DEM GLO-30 | © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA |
| JRC Global Surface Water | Free and open; cite Pekel et al. (2016) |
| ERA5 / ERA5-Land | Copernicus Climate Change Service; cite Hersbach et al. (2020) and Muñoz-Sabater et al. (2021). Served by Open-Meteo (CC BY 4.0) |
| OpenStreetMap | © OpenStreetMap contributors, ODbL 1.0 |
 
## 5. Repository structure
 
```
.
├── Saptakoshi_GeoAI_Flood_Exposure.ipynb   # the full pipeline (12 documented code cells)
├── README.md
├── LICENSE
├── requirements.txt                        # Python dependencies
├── check_access.py                         # preflight test of every online source
├── prepare_external_s1.py                  # optional Sentinel-1 fallback (section 15)
├── .gitignore
├── data/                                   # created at run time
│   ├── raw/                                # cached downloads (GeoTIFF, CSV, GeoJSON)
│   ├── external_s1/{pre,post}/             # optional: Sentinel-1 products from another source
│   └── processed/                          # preprocessed layers, feature stack, flood label, susceptibility map
└── outputs/                                # created at run time: figures, tables, GeoJSON, web map, results_summary.md
```
 
## 6. Getting started
 
### 6.1 Prerequisites
 
* Python ≥ 3.10 and Jupyter (JupyterLab, Notebook or VS Code); 4 GB RAM is sufficient at 60 m resolution.
* Internet access for the first run (later runs are offline, because every download is cached).
* A Planetary Computer subscription key for Sentinel-1 (or the fallback in section 15).
 
### 6.2 Sentinel-1 access
 
The Planetary Computer Sentinel-1 **RTC** collection states that an account is required to obtain the tokens needed to read its pixels; the other collections work anonymously.
 
1. Request an account at <https://planetarycomputer.microsoft.com/account/request>. Approval is manual and its duration is not guaranteed, so request it early.
2. After approval, copy the **subscription key** from your profile on the Planetary Computer developer portal.
3. Make the key available to the code, **without writing it into the notebook**:
   ```bash
   export PC_SDK_SUBSCRIPTION_KEY="your_key_here"     # before starting Jupyter, or add to ~/.bashrc
   ```
4. Without a key everything except Sentinel-1 still runs; see section 15 for a free alternative source.
 
### 6.3 Installation
 
```bash
git clone <repository-url> saptakoshi-geoai && cd saptakoshi-geoai   # or copy the files into one folder
 
# Option A — virtual environment (recommended)
python3 -m venv geoai_env && source geoai_env/bin/activate           # Windows: geoai_env\Scripts\activate
pip install -r requirements.txt
python -m ipykernel install --user --name=geoai_env --display-name "Python (GeoAI Flood)"
 
# Option B — conda (use this if pip cannot build rasterio / geopandas because GDAL is missing)
conda create -n geoai -c conda-forge python=3.11 geopandas rioxarray rasterio scikit-learn scipy matplotlib folium requests ipykernel
conda activate geoai && pip install pystac-client planetary-computer odc-stac
python -m ipykernel install --user --name=geoai --display-name "Python (GeoAI Flood)"
```
 
Select the kernel **Python (GeoAI Flood)** when opening the notebook. The same steps work on a remote Jupyter server (upload the files with the Jupyter *Upload* button or `scp`).
Other Jupyter environments such as Google Colab should work with `!pip install -r requirements.txt`, but we have not tested them.
 
### 6.4 Preflight check
 
```bash
python check_access.py
```
 
The script tests, one by one: Python libraries → Planetary Computer reachable → scenes exist for the study area → pixels can actually be read (Sentinel-1, Sentinel-2, DEM) →
Open-Meteo → Overpass, and prints **PASS / WARN / FAIL** with the fix for each failure. Everything except Sentinel-1 should pass before continuing.
 
| Message | Meaning and fix |
|---|---|
| `STAC reachable` FAIL | Firewall or proxy: allow the hosts listed in section 4, or run the download cells on another network |
| `Scenes: S1 RTC …` FAIL with 401/403 | Key missing or invalid (section 6.2). `0 found` means no RTC product for that area and window: use section 15 |
| `Read pixels` FAIL | Token problem or blocked blob-storage domain |
| `Open-Meteo` FAIL (429) | Rate limit; wait a few minutes |
| `Overpass` FAIL | Server busy or blocked; retry later or run Cell 4 on another network |
 
## 7. Running the pipeline
 
**Interactively:** open `Saptakoshi_GeoAI_Flood_Exposure.ipynb`, set `CONTACT_EMAIL` in Cell 2 (Overpass and Open-Meteo ask clients to identify themselves), and run the cells top to bottom (**Run → Run All Cells**).
Running cell by cell the first time is useful because every stage prints its own checks.
 
**Headless:**
 
```bash
jupyter nbconvert --to notebook --execute Saptakoshi_GeoAI_Flood_Exposure.ipynb \
        --output executed.ipynb --ExecutePreprocessor.timeout=3600
```
 
**What to check after each stage**
 
| Cell | Does | Healthy output |
|---|---|---|
| 1–2 | Imports, folders, parameters | `S1 key set: True` once the key is exported |
| 3 | STAC download → 7 GeoTIFFs | printed Sentinel-1 dates and orbit (expect only one or two post-flood passes); `valid pixels` near 100 %; no `FAILED` line |
| 4 | Rainfall CSV + OSM GeoJSON | 16 rain nodes; non-zero counts of roads, bridges, settlements |
| 5 | **Preprocessing and QC** | QC table with plausible ranges; no `WARNING` about low valid-pixel share; quick-look figure |
| 6–7 | Labels and predictors | flood-pixel count in the hundreds to hundreds of thousands (the cell stops with an explanation below 200); dataset summary |
| 8 | Spatial-block CV and final model | metrics table, fold standard deviation, importance ranking |
| 9 | Exposure analysis | km by risk tier, bridges and settlements in the high tier, km intersecting observed flooding |
| 10–11 | Figures and interactive map | files in `outputs/` |
| 12 | Results summary and ZIP | `outputs/results_summary.md`, `Saptakoshi_GeoAI_results.zip` |
 
**Caching.** Files that already exist in `data/raw/` are never downloaded again. To refresh, set `FORCE_DOWNLOAD = True` in Cell 2 or delete the specific file.
Each layer is downloaded independently, so a failure in one source does not discard the others.
 
## 8. Outputs and how to view the results
 
Everything produced by a run is written to `outputs/` and `data/processed/`. The quickest way in is **`outputs/results_summary.md`**, which collects all key numbers in one page.
 
| File | What it is | How to view |
|---|---|---|
| `outputs/results_summary.md` | Flooded area, model metrics, importance ranking, exposure totals | any text / Markdown viewer |
| `outputs/nepal_interactive_exposure_map.html` | Interactive map: susceptibility heat-layer, roads by risk tier, settlements, popups | open in a web browser |
| `outputs/fig1_saptakoshi_geoai_exposure.png` | 4-panel figure: observed flood · susceptibility · exposed infrastructure · predictor importance | image viewer |
| `outputs/fig2_hydro_terrain_exposure_breakdown.png` | HAND-proxy distributions (flooded vs dry) and road exposure by highway class | image viewer |
| `outputs/fig0_input_layers_quicklook.png`, `preprocessing_qc.csv` | Quick-look and statistics of the harmonised inputs | image viewer / spreadsheet |
| `outputs/model_evaluation_metrics.csv`, `feature_importances.csv` | Cross-validation metrics (ROC-AUC, PR-AUC, F1, precision, recall, per-fold spread), Gini importances | spreadsheet |
| `outputs/road_exposure_by_class.csv`, `road_exposure_by_group.csv` | Road kilometres by highway class and risk tier | spreadsheet |
| `outputs/nepal_exposed_roads.geojson`, `nepal_exposed_settlements.geojson` | Per-road and per-settlement risk attributes (WGS84) | QGIS, geopandas |
| `data/processed/geoai_susceptibility_prob.tif` | Susceptibility surface, 60 m, EPSG:32645, NaN = permanent water | QGIS / any GIS |
| `data/processed/sar_flood_label.tif` | Observed flood mask (1 = newly inundated) | QGIS / any GIS |
| `data/processed/preprocessed_layers.npz`, `feature_stack.npz` | Analysis-ready arrays | `numpy.load` |
| `Saptakoshi_GeoAI_results.zip` | Outputs, processed rasters and code in one archive | unzip |
 
**Reading the results**
 
* **Susceptibility** is a *relative score* from 0 to 1. The model is trained on a class-balanced sample, so the values are not calibrated flood probabilities.
* **Risk tiers** for roads and settlements: `HIGH RISK` ≥ 0.65 · `MODERATE` 0.40 – 0.65 · `LOW` < 0.40. These are conventions (adjust `HIGH_T`, `MOD_T`).
  A road way is high risk if its mean score is ≥ 0.65 or at least 40 % of its 60 m pieces exceed 0.65.
* **Observed exposure** (`km_sar_flooded`) counts road length that falls on radar-detected floodwater, an observation-based number independent of the model.
* **ROC-AUC** is computed on spatially held-out blocks. A value near 0.5 means uninformative labels; a value near 0.99 deserves a check for leakage before it is trusted.
* In QGIS: add the two GeoTIFFs and the two GeoJSON files, set the susceptibility raster to a singleband pseudocolour ramp from 0 to 1, and style the roads by `risk_tier`.
 
## 9. Data preprocessing in detail
 
Cell 5 converts the cached raw downloads into one harmonised, quality-controlled layer set. Download-time cleaning (Cell 3) and preprocessing (Cell 5) together do the following.
 
| Step | Where | What we do | Why |
|---|---|---|---|
| Spatial subsetting | Cell 3 | Stream only the bounding box in EPSG:32645 at 60 m | small data volume, one common grid |
| Orbit matching | Cell 3 | Use pre- and post-flood Sentinel-1 scenes from the same orbit direction and relative orbit | backscatter is only comparable under the same viewing geometry |
| Radar resampling | Cell 3 | Resample 10 m → 60 m by **averaging** | preserves speckle statistics better than nearest-neighbour |
| Cloud masking | Cell 3 | Mask Sentinel-2 pixels flagged cloud, shadow, cirrus, saturated, snow or no-data in the SCL layer; take the per-pixel median | clean pre-flood surface state |
| Radiometric scaling | Cell 3 | Convert Sentinel-2 digital numbers to reflectance (scale 1e-4, offset −0.1 where needed) | NDVI / NDWI are ratios and need true reflectance |
| Nodata handling | Cell 3 | Sentinel-1 `-32768` / non-positive values, DEM fill values and JRC `255` are removed or set to “no water” | prevents sentinel values entering statistics |
| Grid harmonisation | Cell 5 | Verify every raster shares the DEM grid; reproject any that does not | pixel-exact stacking |
| Quality control | Cell 5 | Valid-pixel share and percentile table → `preprocessing_qc.csv`; warn below 90 % valid | catch failed downloads early |
| Decibel conversion | Cell 5 | Sentinel-1 linear → dB; pixels lacking a valid pre *and* post value are marked invalid | “no data” must never be learned as “dry” |
| Gap filling | Cell 5 | Fill Sentinel-2 pixels cloud-masked in all scenes with the scene median | keeps the predictor complete |
| Permanent-water mask | Cell 5 | JRC occurrence > 50 % | separates old water from new floodwater |
| Rainfall surface | Cell 5 | Inverse-distance weighting (p = 2) of the 16 ERA5 points | continuous predictor on the common grid |
| Blob removal | Cell 6 | Remove flood clusters smaller than 4 pixels | suppress speckle-induced false positives |
 
## 10. Modelling and exposure methodology
 
**Flood labels.** A pixel is labelled newly inundated if all hold:
`VV_post < −15.5 dB`, `VV_post − VV_pre < −3.0 dB`, `slope < 6°`, and not permanent water. Thresholds are parameters (Cell 2).
 
**Predictors (7).** Elevation · slope · HAND proxy · local relief · pre-flood NDVI · pre-flood NDWI · 5-day storm rain.
The HAND proxy is `max(0, Z − Z_min over a 51 × 51 px window)` (≈ 3 km), a lightweight stand-in for true Height Above Nearest Drainage (Nobre et al., 2011).
 
**Training domain.** The label rule contains the slope condition, so a model trained on all pixels could learn that rule from the slope predictor instead of learning flood physics.
By default we therefore train only inside the *observable domain* (valid SAR, slope < 6°, not permanent water) and then apply the model everywhere outside permanent water
(`TRAIN_ON_OBSERVABLE_DOMAIN`).
 
**Spatial-block cross-validation.** The study area is divided into 5 × 5 = 25 blocks; `GroupKFold` (5 folds) guarantees that every validation fold lies in blocks never seen in training.
We benchmark Random Forest (200 trees, depth 12) and HistGradientBoosting (200 iterations, learning rate 0.06) on a class-balanced sample (up to 15 000 pixels per class) and report
ROC-AUC, PR-AUC, F1, precision, recall (at the F1-optimal threshold of the out-of-fold predictions, so F1 is slightly optimistic) and the per-fold ROC-AUC spread.
The final Random Forest is fitted on the full sample to produce the susceptibility map.
 
**Infrastructure exposure.** Each OSM road is cut into pieces of about 60 m and the rasters are sampled at each piece mid-point using exact pixel indexing from the raster transform;
points outside the raster are dropped. Permanent-channel pixels (which the model does not score) receive maximum exposure so that **bridges over the river are not reported as safe**.
Settlements are scored on a 3 × 3 pixel neighbourhood. Roads, bridges and settlements are then assigned to risk tiers (section 8) and aggregated by OSM highway class.
A pixel-wise kilometre count and the SAR-observed road exposure are reported as independent sensitivity checks.
 
## 11. Configuration reference
 
All parameters live in Cell 2.
 
| Parameter | Default | Meaning |
|---|---|---|
| `BBOX`, `TARGET_CRS`, `RES` | see section 2 | study area, projection, pixel size (m) |
| `WINDOWS` | see section 2 | STAC date ranges for Sentinel-1 baseline / post-flood and Sentinel-2 baseline |
| `RAIN_START`, `RAIN_END` | 2024-09-25, 2024-09-29 | rainfall accumulation window |
| `SAR_POST_DB`, `SAR_DIFF_DB` | −15.5, −3.0 | flood thresholds (dB) |
| `MAX_SLOPE_DEG` | 6 | terrain steeper than this is excluded from labelling |
| `PERM_WATER_PCT` | 50 | JRC occurrence above which water is “permanent” |
| `MIN_CLUSTER_PX` | 4 | minimum flood-cluster size |
| `HAND_WIN`, `RELIEF_WIN` | 51, 15 | HAND-proxy and relief windows (pixels) |
| `N_BLOCKS_PER_SIDE`, `N_FOLDS`, `N_PER_CLASS`, `RANDOM_SEED` | 5, 5, 15 000, 42 | cross-validation design |
| `TRAIN_ON_OBSERVABLE_DOMAIN` | `True` | avoid learning the label's slope rule |
| `HIGH_T`, `MOD_T` | 0.65, 0.40 | risk-tier thresholds |
| `ROAD_STEP_M`, `PERM_WATER_RISK` | 60, 1.0 | road sampling step; score given to permanent-channel pixels |
| `FORCE_DOWNLOAD` | `False` | ignore the cache |
| `CONTACT_EMAIL` | — | identifies the client to Overpass / Open-Meteo |
 
## 12. Reproducibility and testing status
 
* Random seed fixed (`RANDOM_SEED`); all inputs cached after the first run; every parameter in one cell; dependency list in `requirements.txt`.
* Live data services change over time (scene availability, OSM edits), so a re-download can produce slightly different numbers. Keep `data/raw/` to reproduce a run exactly.
* **Testing performed:** the processing, modelling, exposure, figure, map, summary and bundling cells were executed end to end on synthetic rasters stored in the real file formats,
  and the Sentinel-1/2, DEM and JRC download functions were exercised against local mock STAC items with the real `odc-stac` library (orbit filtering, masking, scaling, writing).
  The live calls to Planetary Computer, Open-Meteo and Overpass depend on external services; `check_access.py` exists to verify them in your environment.
 
## 13. Limitations
 
* **Labels are not ground truth.** They come from a thresholded SAR image. Double-bounce in built-up areas, wet soil and vegetation effects, radar shadow and the short post-flood window can bias them.
  Independent validation (Copernicus EMS or UNOSAT flood extents, Nepal's BIPAD incident records, optical imagery) is not included.
* **Revisit gap.** Sentinel-1A revisited every 12 days in 2024, so only one or two post-flood scenes exist per orbit and the flood peak may be missed.
* **Coarse rainfall.** ERA5 / ERA5-Land are far coarser than our grid, so the rainfall predictor is nearly uniform over the study area and carries limited local information.
* **HAND proxy and DEM.** The minimum-filter HAND is not drainage-network HAND, and Copernicus DEM is a surface model (vegetation and buildings included).
* **Static susceptibility.** The model ranks relative susceptibility; it does not simulate flood depth or timing.
* **Uncalibrated scores, conventional tiers.** Balanced sampling means scores are not probabilities; the 0.65 / 0.40 tiers are conventions and merit sensitivity testing.
* **OSM completeness.** Rural tracks, culverts and small bridges may be missing; bridge tags apply to the bridge way only.
 
## 14. Troubleshooting
 
| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Wrong kernel, or `pip install -r requirements.txt` not run in that environment |
| Cell 3: `get_s1 FAILED … 401/403` | Section 6.2 (key), otherwise section 15 |
| Cell 3: Sentinel-1 “No scenes found” | No RTC product for that area/window: section 15, or widen `WINDOWS` |
| Cell 3 slow | Normal for Sentinel-2 (many scenes); progress is cached per layer |
| Cell 4: Open-Meteo 429 | Wait a few minutes and re-run (finished steps are cached) |
| Cell 4: Overpass fails | Retry later, or run Cell 4 on another network and copy `data/raw/osm_*.geojson` into place |
| Cell 5: low valid-pixel `WARNING` | Re-check the corresponding download in Cell 3 / `preprocessing_qc.csv` |
| Cell 6: “Fewer than 200 flood pixels” | Inspect the Sentinel-1 dates printed by Cell 3; loosen `SAR_POST_DB` / `SAR_DIFF_DB` or move the post-flood window |
| Flooded area > 30 % of the study area | Thresholds too loose, or seasonal paddy flooding in the baseline: tighten thresholds, review the baseline window |
| ROC-AUC ≈ 0.5 / ≈ 0.99 | Uninformative labels / possible leakage: inspect labels and features before trusting |
| `MemoryError` | Raise `RES` (e.g. 90–120 m), delete `data/raw/*.tif`, re-run |
 
Any cell that needs internet can be run on another machine; the notebook only requires the cached files to be present in `data/raw/`.
 
## 15. Sentinel-1 fallback (no Planetary Computer key)
 
A free NASA Earthdata account is enough for the Alaska Satellite Facility (ASF) on-demand RTC service.
 
1. Run Cell 3 anyway: DEM, Sentinel-2 and JRC are saved (Sentinel-1 reports `FAILED`, as expected). The DEM defines the target grid.
2. In ASF Vertex (<https://search.asf.alaska.edu>) search Sentinel-1, mode IW, level GRD_HD, polarisation VV+VH, area = the study area, one date range at a time, using the **same orbit direction and path** for both windows
   (baseline 2024-05-01 → 2024-06-10, post-flood 2024-09-27 → 2024-10-08).
3. Send the scenes to the **On Demand** queue as **RTC (gamma-0)**, 30 m, **power** scale, speckle filter on. When processing finishes, download and unzip the `*_VV.tif` files.
   (We could not test the ASF web interface, so button names may differ slightly.)
4. Place the files in `data/external_s1/pre/` and `data/external_s1/post/` and run:
   ```bash
   python prepare_external_s1.py            # add --scale db or --scale amplitude if your products are not in power scale
   ```
   The script writes `data/raw/s1_pre_vv.tif` and `s1_post_vv.tif` on the DEM grid. Re-run Cell 3 (cached files are skipped) and continue with Cell 4.
   State in any write-up that the Sentinel-1 RTC data came from ASF HyP3 instead of Planetary Computer.
 
## 16. Future work
 
* Multi-orbit (ascending + descending) and VH-polarisation composites to reduce directional shadow bias.
* A drainage-network HAND (flow direction and accumulation) in place of the proxy.
* Independent validation against Copernicus EMS / UNOSAT products and BIPAD incident records.
* Higher-resolution rainfall (gauge or radar merged products) and coupling with GloFAS discharge forecasts for lead-time warnings.
* Building footprints (GHSL) for population and asset-level exposure; calibrated probabilities and a tier-threshold sensitivity analysis.
 
## 17. License, citation and acknowledgements
 
**Authors:** Navid Al Faiyaz Provi and Jameel Ahmed.
 
This project was carried out for the course *Earth Observation and GeoAI for Climate-Resilient Urban Systems — IEEE GRSS School 2026*, hosted by the Interdisciplinary Transformation University (IT:U), Linz, Austria, and submitted to Dr. Shaily Gandhi.
 
**Code** is released under the MIT License (see `LICENSE`). **Input data** keep their original licences (section 4); derived products must retain the attributions listed there.
 
If you use this work, please cite it as:
 
```bibtex
@software{saptakoshi_geoai_2026,
  title  = {Saptakoshi GeoAI: Multi-Sensor Flood Susceptibility Modelling and Critical-Infrastructure Exposure Mapping},
  author = {Provi, Navid Al Faiyaz and Ahmed, Jameel},
  year   = {2026},
  note   = {Research prototype developed for the IEEE GRSS School 2026 (Earth Observation and GeoAI for Climate-Resilient Urban Systems), Interdisciplinary Transformation University (IT:U), Linz, Austria}
}
```
 
We thank the organisers of the IEEE GRSS School 2026 and the Interdisciplinary Transformation University (IT:U), Linz, for hosting the course, and Dr. Shaily Gandhi for her guidance. We also acknowledge the European Commission and ESA (Copernicus programme), Microsoft Planetary Computer, the JRC, ECMWF / the Copernicus Climate Change Service, Open-Meteo, the Alaska Satellite Facility
and the OpenStreetMap contributors for the open data and services that make this workflow possible.
 
## 18. References
 
1. Breiman, L. (2001). Random Forests. *Machine Learning*, 45(1), 5–32.
2. Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146(730), 1999–2049.
3. Muñoz-Sabater, J., et al. (2021). ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13, 4349–4383.
4. Nobre, A. D., et al. (2011). Height Above the Nearest Drainage – a hydrologically relevant new terrain model. *Journal of Hydrology*, 404(1–2), 13–29.
5. Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global surface water and its long-term changes. *Nature*, 540, 418–422.
6. Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929.
7. OpenStreetMap contributors. Planet dump retrieved via the Overpass API, <https://www.openstreetmap.org>.
 