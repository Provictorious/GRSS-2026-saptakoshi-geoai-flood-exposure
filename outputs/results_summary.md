# Results summary — Saptakoshi flood susceptibility and infrastructure exposure

Authors: Navid Al Faiyaz Provi, Jameel Ahmed  
Course: Earth Observation and GeoAI for Climate-Resilient Urban Systems, IEEE GRSS School 2026  
Host: Interdisciplinary Transformation University (IT:U), Linz, Austria  
Submitted to: Dr. Shaily Gandhi

Study area: [86.85, 26.45, 87.2, 26.78] (WGS84), 1,280.2 km2, 60 m grid, EPSG:32645.  
Flood event: 2024-09-27/2024-10-08 post-flood radar vs 2024-05-01/2024-06-10 baseline.

## 1. Observed inundation (Sentinel-1)
- Newly inundated area: **15.61 km2** (1,561 ha)
- Permanent river channels masked (JRC > 50%): 17.7 km2
- Elevation range: 67-314 m
- Mean HAND proxy: 2.80 m (flooded) vs 7.15 m (dry)
- Valid SAR pixels: 100.0% | Sentinel-2 gaps filled: 0.00%

## 2. Model performance (5-fold spatial-block cross-validation, balanced sample of 8,672 pixels)
| Model | ROC_AUC | PR_AUC | Optimal_Threshold | F1_Score | Precision | Recall | ROC_AUC_fold_mean | ROC_AUC_fold_std |
|---|---|---|---|---|---|---|---|---|
| Random Forest (Spatial CV) | 0.8697 | 0.8499 | 0.3 | 0.7934 | 0.7734 | 0.8146 | 0.875 | 0.0575 |
| HistGradientBoosting (Spatial CV) | 0.8567 | 0.8438 | 0.3 | 0.7771 | 0.8315 | 0.7295 | 0.8533 | 0.0834 |

## 3. Predictor importance (Random Forest, Gini)
| Feature | Importance |
|---|---|
| Pre-Flood NDWI | 28.42 % |
| Pre-Flood NDVI | 19.3 % |
| 5-Day Storm Rain (mm) | 15.57 % |
| HAND Proxy (m) | 13.54 % |
| Elevation (m) | 10.7 % |
| Local Relief Std (m) | 7.64 % |
| Slope (deg) | 4.84 % |

## 4. Infrastructure exposure
- Mapped roads: 1,100.8 km (1,458 ways)
- High susceptibility (>= 0.65): **5.6 km (0.5%)**; pixel-wise check 12.5 km
- Moderate (0.4-0.65): 20.4 km | Low: 1,074.9 km
- Road length intersecting the SAR-observed flood: **0.3 km (0.0%)**
- Bridges in the high tier: **9 of 163** mapped bridge ways
- Settlements in the high tier: **0 of 143** (SAR-flooded neighbourhood: 0)

| OSM class group | High risk (>= 0.65) [km] | Moderate (0.40-0.65) [km] | Low (< 0.40) [km] | Total [km] |
|---|---|---|---|---|
| trunk (Mahendra Hwy) | 1.6 | 0.1 | 64.5 | 66.1 |
| primary / secondary | 0.4 | 2.7 | 85.7 | 88.8 |
| tertiary / unclassified | 3.6 | 17.6 | 924.7 | 945.8 |
| **Total network** | **5.6** | **20.4** | **1074.9** | **1100.8** |

## 5. Files
`fig0_input_layers_quicklook.png`, `fig1_saptakoshi_geoai_exposure.png`, `fig2_hydro_terrain_exposure_breakdown.png`, `nepal_interactive_exposure_map.html`, `nepal_exposed_roads.geojson`, `nepal_exposed_settlements.geojson`, `model_evaluation_metrics.csv`, `feature_importances.csv`, `road_exposure_by_class.csv`, `road_exposure_by_group.csv`, `preprocessing_qc.csv`.

_Susceptibility values are relative scores from a balanced training sample, not calibrated probabilities; the 0.65 / 0.40 tier thresholds are conventions._