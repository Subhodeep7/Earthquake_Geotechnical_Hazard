# GIS review guide

The exported vectors use longitude/latitude WGS84 coordinates (EPSG:4326). The score raster uses WGS84 / UTM zone 54N (EPSG:32654). The assumption of WGS84 for the **source radar** remains separately disclosed; a valid output CRS does not prove the input datum.

## Layers to load

Start a GIS project in EPSG:32654 and add these files, retaining their declared source CRS:

1. `outputs/hokkaido_road_exposure_v1/roads_20180101.geojson` — all clipped historical road/path geometry; use thin grey lines.
2. `outputs/gis/heldout_scores.geojson` — held-out terrain cells; use graduated colour on `selected_score`, range 0–1, with partial transparency.
3. `outputs/hokkaido_road_exposure_v1/heldout_scored_segments.geojson` — road segments carrying held-out terrain-cell scores; use graduated line colour on `selected_score`.
4. `outputs/hokkaido_road_exposure_v1/heldout_inspection_candidates.geojson` — the 257 flagged segment records; use a contrasting outline or thicker line for inspection screening.

The selected model is Random Forest. The `gcn_insar_score` field permits comparison with the GNN output. The raster `outputs/gis/heldout_scores.tif` is an alternative view of the selected score, not an independent result. Do not force layers with different CRS into the same coordinates; use the GIS's on-the-fly reprojection.

QGIS supports graduated renderers for numerical attributes; see its [official vector symbology documentation](https://docs.qgis.org/latest/en/docs/user_manual/working_with_vector/vector_properties.html). The 0–1 colour range is descriptive, not a probability calibration or safety classification.

## Fields and interpretation

| Field | Meaning |
|---|---|
| `selected_score` | Uncalibrated ground-failure score from the locked selected model |
| `gcn_insar_score` | Full-feature GCN score on the same cell |
| `split` / `prediction_role` | Distinguishes held-out evaluation, validation used for selection and in-sample predictions |
| `inspection_candidate` | Score exceeds the validation-derived threshold, approximately 0.3799 |
| `mesh_id` / `node_id` | Links a road segment to its terrain cell |
| `road_record_id` / `osm_id` | Links a segment to the archived mapped way record |
| `length_m` | Projected segment length; summed mapped geometry is not necessarily unique physical corridor length |
| `road_class` | Archived class, including roads, paths and tracks |
| `damage_status` | `not_assessed`; no road-damage label exists |

White raster cells and grey roads outside scored cells are **unknown**, not low hazard. The 30 m raster pixels represent approximately 250 m cell scores; zooming in does not reveal 30 m predictions. Do not use the full-cohort score layer for a figure described as entirely held out.

## Suggested review steps

- Identify a flagged road segment and verify its mesh ID, score, archive date and prediction role.
- Compare its surrounding cell with the inventory and observed-input maps in the report.
- Review missing-radar coverage before interpreting the score. A high score does not prove measurable local deformation or structural damage.
- Check paths/tracks separately from public roads. No access permissions, bridge condition or route connectivity have been established.
- Treat the candidate layer as a demonstration for field-inspection planning, not navigation guidance.

## Attribution

Road data: © OpenStreetMap contributors, ODbL 1.0; historical extract by Geofabrik, clipped and intersected by this project. Preserve the [OSM copyright and license notice](https://www.openstreetmap.org/copyright) when redistributing derived road layers. GSI inventory and deformation sources, modifications and required citations are documented in the research report and source-provenance records. The results are project-derived and not provider-endorsed.
