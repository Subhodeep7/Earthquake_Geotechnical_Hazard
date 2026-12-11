# Post-earthquake geotechnical hazard mapping

## Status — 1 December 2026

Terrain and land-cover preprocessing and geographic graph splits are complete for a Palu 2018 retrospective pilot. No model has been trained and no accuracy is claimed. The full deformation experiment remains blocked by missing reliable LOS data on mapped failures. A terrain-versus-coherence pilot is feasible, but would answer a narrower question than the original abstract.

The initial workspace was empty. This project reuses NITCON data through read-only references and independently downloaded research data. Original NITCON data and model files are unchanged.

## Prepared assets

- `data/processed/terrain_palu_v1/`: 30 m projected elevation, slope, downslope direction components, local roughness and aligned 2017 land cover. Complete numeric coverage inside the study boundary; land cover remains natively approximately 100 m. Elevation is a DSM, not a bare-earth DTM.
- `data/processed/licsar_palu_v1/`: aligned coherence, masked LOS range change and raw unwrapped phase for descending frame 134D_09191_141311, pair 20180607–20181005. Phase is not interpolated into missing areas.
- `data/processed/cohort_palu_v1/`: frozen 300 m cells, raw features, graph and train/validation/test membership. 8,844 nodes, 32,784 directed edges, 350 positive cells. Training: 5,516/217 positive; validation: 1,482/26; test: 1,846/107. A 6 km block hash assigns splits before feature/model selection; excluded block borders separate retained cells by at least 600 m. No cross-split graph edges or shared landslide source polygons.
- `reports/cohort_validation.json` and `reports/prepared_inputs.png`: independent data checks and scientific diagnostic figure.

- `data/processed/nitcon_palu_v1/`: 113 audited Palu pairs, 30,762 unique exact pre-event building geometries, source hashes, tile polygons, and rejection records. 631 building records outside the source tile tolerance are excluded pending review. One exact duplicate merged; partially overlapping or clipped footprints can still represent the same building. Counts are records, not certified unique buildings.
- `data/processed/watkinson_2019_v1/`: 25 valid landslide-domain features; 13 NITCON tiles and 1,317 candidate building records intersect them. Domains describe failure morphology and are not 25 independent landslide events. No unlabelled area has been assigned a negative label.
- `data/processed/sar_palu_v1/`: 9,392 observed reduced SAR records, retaining method, orbit, incidence, displacement units, quadtree area, source member and row. Includes 2,837 InSAR, 3,043 MAI, 1,251 azimuth-offset and 2,261 range-offset records. These methods are not interchangeable.
- `reports/coverage_audit.png`: spatial coverage diagnostic, not a hazard prediction.
- `reports/validation.json`: checks and explicit unverified properties.
- `data/processed/dans_palu_v1/`: broader co-seismic inventory with 706 valid polygons and one published study boundary, converted from explicitly public MapInfo files. MIF/MID record counts match, source CRS verified from the file header (WGS84 / UTM 50S), and coordinates transformed to EPSG:4326. Two polygons are not fully inside the boundary and are flagged, not clipped away. This inventory is farther south than the local Watkinson domains; do not merge them without reconciling mapping methods.

## Data decision

### Updated finding after terrain and dense-radar acquisition

The current LiCSAR portal has a descending frame covering Palu, including a 120-day event-spanning pair. The exact file links resolve through CEDA (directory pair URLs have no trailing slash). Dense coherence is available for 99.87% of the surveyed area; raw unwrapped phase covers 0.32%; after coherence >= 0.3, LOS covers 0.166%. No mapped-failure raster pixels or retained positive cells have accepted LOS observations. The survey median coherence is approximately 0.039. A dense grid does not imply useful deformation coverage.

Only 36 of 8,844 cohort cells have any accepted LOS. LOS is excluded from the model feature matrix. It is retained separately for auditing. No zero-displacement imputation, phase interpolation, or fabricated hazard labels was used. Coherence is potentially useful as a surface-change feature, but it is not a displacement measurement and the long interval confounds earthquake changes with other processes.

**Research choice:** retain Palu for an explicitly described terrain/coherence GNN pilot, or choose another event with adequate observed displacement if the original InSAR-deformation claim must be demonstrated. This turn does not silently change that claim or train an inaccurately described model.

The broader study area has zero intersection with the available NITCON tile footprints. NITCON assets can support a separate Palu urban exposure example; they are not features in this broader landslide cohort.

### Earlier discovery findings

**Do not train a local GNN from this combination yet.** Only two InSAR observation centers fall inside the downloaded domains (20 within 1 km). Median equivalent InSAR support width is approximately 538 m, calculated as sqrt(quadtree area), not actual cell shape. The archive does not supply coherence or quadtree boundaries. It is useful regional context, but interpolation would not create new independent local observations.

The first ARIA CMR query for September–October 2018 over Palu returned no entries. This is a result of the recorded query, not proof that no radar products exist anywhere. The USGS Zhao inventory metadata was obtained, but ScienceBase returned HTTP 403 with an access challenge for the data landing page. No download was bypassed.

Follow-up: the broader DANS inventory and its published study-area boundary were successfully acquired. There are 423 reduced InSAR centers inside that boundary, but only one center inside a mapped landslide and 234 within 1 km of landslides. This is not a measure of radar-pixel coverage because observations represent quadtree areas whose geometry is absent. It reinforces the need for denser radar or a justified regional aggregation design. Next verify survey timing/coverage, acquire DEM and land cover, and resolve radar support before committing to Palu or changing event. Do not spend compute on model tuning before this gate passes.

## Research protocol

Question: Does InSAR information and local graph context improve held-out spatial ground-failure mapping over terrain-only and non-graph baselines?

1. Secure overlapping independent labels, surveyed coverage, deformation with quality information, elevation and suitable-date land cover. Derive terrain features in metres. Keep infrastructure exposure separate from failure labels.
2. Freeze spatial train/validation/test regions and buffers before fitting preprocessing. Prevent graph connections across split boundaries; group overlapping imagery. Treat unmapped terrain as unknown.
3. Compare logistic regression, Random Forest and one small GNN using the same features and held-out regions. Compare terrain-only, terrain plus radar, and graph context. Select thresholds on validation only.
4. Report PR-AUC, precision, recall, F1, spatial error maps and support/coverage masks. Use a few final seeds, not a large parameter search. A single-event result is not evidence of geographic transfer.
5. Export GIS inspection-priority layers; do not equate deformation with structural damage or certify access-route safety.

## Reproduction

Python 3.12 is available. Existing NumPy, Shapely, tifffile, requests and matplotlib are reused; h5py and pyproj are installed in project-local `.deps`. `requirements.txt` lists dependencies but is not a complete environment lock.

Rasterio and affine are also installed in `.deps`. Global land cover was not downloaded: a small geographic window was read from the archived Zenodo raster. The three saved terrain/land-cover source clips total approximately 10.7 MB; the two full LiCSAR files total approximately 3.5 MB. A 13 MB LiCSAR portal index was cached once for discovery.

Run from this directory:

```powershell
python scripts/prepare_nitcon.py --source 'C:\Users\mitra\Documents\NitCon Project' --out data/processed/nitcon_palu_v1
python scripts/fetch_hazard_reference.py
python scripts/prepare_hazard_reference.py
python scripts/fetch_sar_reference.py
python scripts/prepare_sar.py
python scripts/fetch_wider_inventory.py
python scripts/prepare_wider_inventory.py
python scripts/validate_and_plot.py
python scripts/fetch_terrain.py
python scripts/prepare_terrain.py
python scripts/discover_radar.py
python scripts/fetch_dense_radar.py
python scripts/prepare_dense_radar.py
python scripts/build_cohort.py
python scripts/validate_cohort.py
python scripts/plot_prepared_data.py
python -m unittest discover -s tests -v
```

Prepared-data scripts refuse to overwrite completed outputs. To reproduce, use a separate checkout/output location or adapt the output directory deliberately. Downloads require the saved repository metadata in `data/catalogs`; these metadata snapshots and the raw/processed data remain local and are ignored by Git. Source-record manifests reference the original imagery rather than duplicating hundreds of MB. Scripts do not provide an unattended fresh-machine acquisition pipeline yet.

## Provenance and limitations

- Watkinson & Hall (2019), independent landslide morphology and geospatial data: https://doi.org/10.17637/rh.9205184.v1 (CC BY 4.0). Do not reinterpret this as a complete regional landslide inventory.
- Broerse et al. data supplement to Simons et al. (2022): https://doi.org/10.4121/19168442 ; paper https://doi.org/10.1029/2022JB024191 . Repository metadata says CC BY-NC 4.0, while the archive README says CC BY-NC 2.0. Preserve both and clarify before redistribution; this local academic preprocessing does not resolve the discrepancy.
- Zhao (2021/2022), wider inventory candidate: https://doi.org/10.5066/P991GWV4 . Metadata acquired; geometry not yet downloaded.
- DANS multi-temporal inventories: https://doi.org/10.17026/dans-26p-urya (repository CC0-1.0). Public co-seismic Palu MIF/MID and study-area files downloaded with repository checksums; restricted sidecar files were not requested. Associated study: https://doi.org/10.3389/feart.2021.700546 . Co-seismic versus post-seismic files were kept separate.
- NASA ARIA product documentation: https://aria.caltech.edu/products/aria-s1-gunw . Candidate source, not used measurements in current outputs.
- NITCON: local xBD-derived assets. Retain original dataset terms. Optical building damage is not ground-failure supervision.
- Copernicus GLO-30 DSM, AWS 2021 release: https://registry.opendata.aws/copernicus-dem/ ; https://copernicus-dem-30m.s3.amazonaws.com/readme.html . Spatially clipped, bilinear reprojection for elevation. No assumption that all underlying fill observations predate the earthquake.
- Copernicus LC100 2017 v3.0.1: https://doi.org/10.5281/zenodo.3518036 . Discrete classification, nearest-neighbor alignment and cell class fractions. Epoch 2017 does not establish real-time availability or exclude later ancillary processing.
- LiCSAR documentation: https://comet.nerc.ac.uk/comet-lics-portal-product-details/ ; method https://doi.org/10.3390/rs12152430 . Source phase radians, coherence bytes scaled by 255, zeros in phase treated as missing. Range change = phase * wavelength / (4*pi), positive away from satellite, using nominal Sentinel-1 carrier frequency 5.405 GHz. This is apparent LOS change with an unverified reference, not vertical subsidence.

### Inventory discrepancy and label interpretation

The associated paper describes new failures mapped using optical imagery, including source and depositional areas together. It reports 725 co-seismic Palu failures; this archived MIF/MID contains 706 records. Retain and cite the downloadable version as used; the discrepancy is unresolved. The paper describes late-September pre-event and early-October post-event imagery. Surveyed cells without mapped polygons are labelled 'no mapped failure', not field-verified stable ground. Two source polygons extending beyond the supplied survey boundary remain flagged. The cohort is conservatively inside an eroded survey boundary.

### Next experiment protocol

If proceeding with the narrower pilot: compare terrain/land-cover-only logistic regression and Random Forest with otherwise identical coherence-augmented versions, then a compact GNN with the same input features. Fit imputers and scalers on training only; use validation to select thresholds/hyperparameters. Keep the frozen test untouched until selection is complete. Report PR-AUC, precision/recall/F1 and area prioritization, with spatial block uncertainty. Do not describe this as validated deformation-driven mapping. A 26-positive-cell validation set is small and parameter search must remain minimal.

Acquisition dates, displacement sign conventions, residual atmospheric/unwrapping errors, pixel alignment, full label coverage and source footprints' positional accuracy still require verification. No synthetic labels, training scores, or operational claims are introduced.
