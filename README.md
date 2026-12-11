# Earthquake geotechnical hazard mapping

A reproducible retrospective study of the **2018 Hokkaido Eastern Iburi earthquake**, with observed InSAR, GIS terrain features and a spatial GNN benchmark.

## Start here

- [Conference manuscript draft](output/manuscript/paper_draft.docx) — 2 December; provisional layout, author review required
- [Manuscript review notes](output/manuscript/REVIEW_NOTES.txt)
- [External inventory source-region audit](reports/external_inventory_strata.md)
- [Graph structure and boundary diagnostic](reports/graph_signal_diagnostic.md)
- [Related-work evidence and contribution](reports/related_work_review.md)
- [Data-validity decisions](reports/data_validity_decisions.md)
- [Geographic influence analysis of saved validation predictions](reports/validation_influence.md)
- [IYGEC/Springer submission requirements and December schedule](reports/submission_requirements.md)
- [Source evidence review and unresolved external-validation issues](reports/source_evidence_review.md)
- [Three-page review brief](output/pdf/research_review_brief.pdf)
- [Portable review package](deliverables/earthquake_research_review_2026-12-01.zip) (evidence and GIS layers; not the full training environment)
- [Supervisor findings summary](reports/findings_summary.md)
- [GIS layer loading and interpretation guide](reports/gis_review_guide.md)
- [Research report and revised abstract](reports/research_report.md)
- [Results figure](reports/model_results.png)
- [Spatial hazard-score map](reports/hazard_map.png)
- [Full comparison table](reports/model_comparison.csv)
- [Independent cohort audit](reports/hokkaido_validation.json)
- [Implemented workflow diagram](reports/method_workflow.png)

## Completed result

6,473 cleaned mesh cells; 42 predictors; 23,662 directed graph edges. Spatial blocks and buffers separate training, validation and test data. Thirty fixed training runs compare logistic regression, Random Forest, MLP and GCN, with terrain-only and radar-availability controls.

The validation-selected Random Forest achieves held-out average precision **0.887**, ROC-AUC **0.932**, F1 **0.796**. Terrain-only Random Forest AP is 0.652; radar-availability control AP is 0.871. Full-feature GCN AP is 0.852 and MLP AP is 0.850. Paired spatial uncertainty does not establish a reliable graph advantage or a robust extra RF gain from LOS values beyond availability. These are retrospective cell-level results from one earthquake, not infrastructure damage estimates.

## Data and outputs

- `data/processed/hokkaido_v1/graph_raw.npz`: raw features, labels, graph, coordinates, identifiers and frozen partitions; safe to load with `allow_pickle=False`.
- `data/processed/hokkaido_v1/`: aligned terrain, land-cover and observed LOS rasters, mesh GeoJSON and provenance audit.
- `outputs/hokkaido_experiment_v1/`: 30 model artifacts, histories, fitted training-only transforms, validation lock, test predictions, uncertainty and diagnostic slices.
- `outputs/gis/heldout_scores.geojson`: held-out cells with selected-model and GCN scores.
- `outputs/gis/heldout_scores.tif`: selected held-out scores rasterized at 30 m; underlying support remains approximately 250 m.
- `outputs/gis/cell_scores.geojson`: all retained cells, explicitly distinguishing training/validation/test prediction roles.
- `outputs/gis/README.json`: output semantics and infrastructure-data status.

The September historical API requests failed, but a **January 2018 Geofabrik archive now provides verified pre-event road geometry**. See [road exposure map](reports/hokkaido_road_exposure.png) and `outputs/hokkaido_road_exposure_v1/heldout_scored_segments.geojson`: 1,007 road/cell segments, 135.09 km of mapped way geometry in held-out cells, including 37.32 km above the validation threshold. These are inspection-screening candidates, not measured damaged-road lengths. The archive is eight months before the earthquake and includes paths/tracks. The current GNN has terrain nodes; infrastructure is a downstream overlay.

The [research report](reports/research_report.md) now includes a separate USGS shaking-context supplement. Nine additional local RF fits compare feature groups on development data only; the original test and model selection remain unchanged. [Prospective external-validation protocol](reports/independent_validation_protocol.md) documents the next study and its unmet metadata requirements.

The zero-encoding sensitivity adds three development-only RF runs: validation AP is 0.807 with finite zeros retained versus 0.830 under the original missing-zero policy. This does not confirm either encoding. Kumamoto's external inventory is cleaned (80,541 meshes), but [documented eligibility checks](reports/external_validation_gate.json) do not yet permit an external test.

NITCON originals were preserved. Its cleaned Palu building assets remain in `data/processed/nitcon_palu_v1/`, but are geographically unrelated to Hokkaido and were not used for training. A separate, observed-domain overlap screen is in `outputs/palu_infrastructure_screening/building_candidates.geojson`, with measured overlap fractions and source IDs; see [building screening map](reports/palu_building_screening.png). These are not model-predicted damage labels. Reproduce this optional local-data demonstration with `python scripts/export_palu_screening.py`. [Palu feasibility history](reports/palu_feasibility_history.md) records why the available Palu deformation was unsuitable; historical statements there describe earlier work.

## Reproduction

To verify all prepared artifacts without downloads, training or test reselection:

```powershell
python scripts/verify_project.py
```

Run commands from this project directory. Python 3.12 was used; selected geospatial packages are installed locally in `.deps`, and other existing packages were reused. See `requirements.txt` and `reports/environment.json`. No API key or paid training service is needed. Downloads need internet access.

On a **fresh output directory**, data preparation is:

```powershell
python scripts/fetch_hokkaido.py
python scripts/prepare_hokkaido_labels.py
python scripts/fetch_hokkaido_terrain.py
python scripts/build_hokkaido.py
python scripts/validate_hokkaido.py
python -m unittest discover -s tests -v
```

`fetch_hokkaido_terrain.py` caches the public land-cover metadata in `data/catalogs/landcover2017.json` and reads only small geographic raster windows. No Palu data are needed to reproduce Hokkaido. Raw downloads are cached. Cohort builders intentionally refuse overwriting existing output directories.

```powershell
python scripts/run_experiment.py develop
python scripts/run_experiment.py evaluate
python scripts/analyze_hokkaido.py
python scripts/diagnose_hokkaido.py
python scripts/export_hokkaido.py
python scripts/verify_release.py
```

Development can resume unfinished runs only with the same config, cohort and code hashes. It refuses a completed selection lock; evaluation refuses an existing test-results file. Do not delete locks to tune on the consumed test set. Existing result analysis and GIS export can be rerun without retraining. Bootstrap intervals are cached for the immutable experiment.

The working infrastructure and shaking extensions are reproduced separately:

```powershell
python scripts/fetch_hokkaido_archive_roads.py
python scripts/export_archive_road_exposure.py
python scripts/fetch_shaking_context.py
python scripts/prepare_shaking_context.py
python scripts/export_shaking_context.py
python scripts/run_shaking_supplement.py
python scripts/audit_radar_metadata.py
python scripts/probe_kumamoto_sources.py
python scripts/verify_extensions.py
python scripts/prepare_zero_sensitivity.py
python scripts/run_zero_sensitivity.py
python scripts/prepare_kumamoto_inventory.py
python scripts/plot_workflow.py
python scripts/verify_robustness.py
```

The road fetch reads about 61.7 MB of a 241.1 MB dated ZIP, caching only road members. The ShakeMap grid is about 15.4 MB and checked against the provider's SHA-256. Preserve OSM attribution/ODbL terms. `fetch_hokkaido_roads.py` retains the unsuccessful September API approach for provenance; it is not the working reproduction path. The primary `outputs/gis/README.json` describes that older attempt; current archive exposure is separately versioned.

## Research boundaries

The target is GSI sampled ground-failure-point presence, not exact landslide geometry. Source radar CRS metadata is absent and geographic WGS84 is assumed; exact zeros are conservatively missing. No coherence layer was supplied. Scores are uncalibrated. One-event spatial holdout does not demonstrate geographic transfer, rapid operational latency, subsidence classification or safe routing. The report details these limitations and the remaining one-week priorities.
