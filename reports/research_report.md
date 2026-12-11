# Observed InSAR and spatial graph learning for post-earthquake ground-failure mapping

**Retrospective Hokkaido Eastern Iburi 2018 benchmark — 1 December 2026**

## Research outcome

A reproducible prototype is complete: independently sourced ground-failure labels, three observed ALOS-2 InSAR tracks, terrain and land cover, buffered geographic partitions, four model families, and GIS score layers. The strongest validation-selected model is Random Forest, not the GNN. This is useful evidence about the proposed framework rather than a reason to hide the baseline.

The implemented graph represents terrain meshes. Infrastructure is a downstream exposure extension; infrastructure nodes and road-connectivity message passing have **not** been validated. A dated January 2018 road archive now supports a Hokkaido road-screening demonstration. Neither road damage nor route safety is validated. The project does not yet demonstrate all capabilities in the original proposal.

## Abstract suitable for the completed experiment

Rapid identification of earthquake-related ground failure can support inspection planning where field access is limited. This study evaluates observed Interferometric Synthetic Aperture Radar (InSAR), terrain information and graph learning for retrospective mapping of the 2018 Hokkaido Eastern Iburi earthquake. Three published ALOS-2 displacement products were combined with elevation-derived features and 2017 land cover on approximately 250 m inventory meshes. After quality and geographic buffer exclusions, 6,473 cells formed a spatial graph. Logistic regression, Random Forest, a multilayer perceptron and a graph convolutional network were compared using terrain-only, radar-availability-control and full InSAR feature sets. Model selection used spatial validation blocks; a separate 1,353-cell test set was evaluated after selection was locked. The selected Random Forest achieved average precision of 0.887, compared with 0.652 for its terrain-only counterpart and 0.871 with radar availability alone. The full-feature GNN achieved 0.852, similar to the matched perceptron's 0.850. Spatial block uncertainty did not establish a consistent graph advantage or a robust incremental benefit of measured LOS values for Random Forest. GIS outputs preserve coverage and evaluation provenance. The findings support a reproducible screening workflow while emphasizing missingness controls, independent spatial evaluation and the need for additional earthquakes before operational use.

## Questions and scope

### Relation to existing research

InSAR with graph learning is an established research direction: [Kuang et al. (2022)](https://doi.org/10.3390/rs14081919) use graph aggregation and temporal attention for landslide displacement forecasting. [Sakai et al. (2022)](https://doi.org/10.1007/s10346-022-01909-4) study SAR displacement and topographic relationships with coseismic landslide occurrence. Neither combining these inputs nor applying a graph model alone constitutes the contribution here.

For the same Hokkaido event, [Aimaiti et al. (2019)](https://doi.org/10.3390/rs11202351) examine SAR-based landslide mapping, while [Jung and Yun (2020)](https://doi.org/10.3390/rs12020265) compare coherent and incoherent detection approaches in low-coherence conditions. Their evaluation units and radar inputs differ from ours; published accuracy figures are not directly comparable with this study's mesh-level AP. Our valid-data fractions are not measured coherence.

The contribution is a controlled empirical assessment of the incremental value of LOS summaries and neighbour aggregation, with radar-availability controls, matched neural baselines, buffered geographic evaluation and explicit uncertainty. It does not establish architecture novelty or a first application. The targeted review and access limitations are recorded in `reports/related_work_review.md`.

### Research questions

1. Does adding the observed radar product improve spatially held-out mapping compared with terrain alone?
2. How much improvement remains after accounting for the radar availability pattern?
3. Does neighbor aggregation improve over a neural model with the same layers and predictors?

The target is mapped slope-failure/landslide presence. Subsidence, liquefaction, building damage and road passability are not labeled outcomes. The study is post-event detection/association, not pre-event prediction. The implementation uses published processed InSAR; it does not claim to have processed raw satellite SLC acquisitions.

## Data and provenance

| Input | Source and interpretation | Processing |
|---|---|---|
| Ground-failure target | GSI Hokkaido slope-failure and landslide mesh inventories | Join 11,903 matching meshes; target is logical OR of the two existence fields |
| Observed deformation | GSI release of Kobayashi et al. (2019), ALOS-2 tracks 018, 116, 122 | Preserve signed LOS, convert official cm units to m; retain missingness |
| Terrain | Copernicus GLO-30 DSM, clipped public AWS tiles N42/E141 and N42/E142 | Project to EPSG:32654; derive slope, direction and local roughness |
| Land cover | Copernicus global 100 m land cover, 2017 epoch, v3.0.1 | Nearest-neighbor alignment; aggregate categorical fractions |

GSI defines the label as presence of sampled inventory points within approximately 250 m meshes. It is not an exact failure-polygon intersection or a count of independent failures. The source combines aerial interpretation and post-event LiDAR interpretation; LiDAR metadata is excluded from predictors. Zero labels mean no sampled inventory point, not guaranteed stable ground. Original vector CRS is JGD2000/EPSG:4612. [GSI inventory documentation](https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html).

The deformation download page explicitly specifies centimetres. Source TIFFs lack CRS tags; their geographic coordinates are interpreted as EPSG:4326 and that assumption is recorded. Exact zero raster values are conservatively treated as missing. No coherence raster was supplied, so nonzero availability is not a coherence-based reliability certificate. The source sign is preserved; LOS is not interpreted as vertical subsidence. [GSI displacement download](https://research-opendata.gsi.go.jp/tech_data/2025-008-C/download.html).

The acquisition table in the paper supplement gives 23 August–6 September 2018 for tracks 018 and 116 and 25 August–8 September for track 122: all 14-day intervals. The published processing includes atmospheric and ionospheric corrections. These are observed displacement products, not fault-model predictions. [Kobayashi et al. (2019)](https://doi.org/10.1186/s40623-019-1042-6).

All downloaded files and derived cohorts have SHA-256 provenance. Raw data remain separate from derived files. Land cover retains approximately 100 m native support; raster alignment to 30 m does not create finer observations. [Land-cover archive](https://doi.org/10.5281/zenodo.3518036).

## Cleaning and graph construction

![Implemented method and evaluation boundaries](method_workflow.png)

The two label layers contain 11,903 geometrically matching valid meshes and 3,317 positive union labels. Full meshes must fit inside the inner region of a 5 km projected block, at least 500 m from each block boundary. This removes 5,272 cells. Another 157 fail the 95% terrain-validity criterion and one has over 50% mapped water. The retained cohort has 6,473 cells and 23,662 directed edges.

The 42 features comprise 30 terrain/land-cover summaries and 12 radar summaries: mean LOS, standard deviation, 90th–10th percentile spread and valid fraction for each track. Coordinates, target-derived fields, density and interpretation method are excluded. Missing continuous radar values are median-imputed using training cells only. Standardization also uses training statistics only. No missing displacement is filled before spatial aggregation.

Edges join immediate north/south/east/west mesh neighbors within the same partition; self loops are added by the model. There are no train–validation–test graph edges. Spatial block membership is assigned using a fixed hash and seed before fitting models. A 1 km excluded gap separates retained polygons across block boundaries. Independently measured minimum cross-partition centroid distances exceed 1.27 km. No source landslide identifiers are supplied, so separation does not certify independence of every physical failure.

| Partition | Cells | Positive cells | Blocks |
|---|---:|---:|---:|
| Training | 4,295 | 1,039 | 24 |
| Validation | 825 | 307 | 6 |
| Test | 1,353 | 498 | 7 |

Spatial partitioning addresses local leakage, but this remains one interspersed-block holdout within one event, not a new-region transfer experiment. Structured validation is motivated by the general concerns discussed by [Roberts et al. (2017)](https://doi.org/10.1111/ecog.02881).

## Models and fixed evaluation protocol

Each family is compared with three feature sets: terrain; terrain plus the three radar valid fractions; and terrain plus all radar summaries. The middle set is an availability control and contains no displacement values.

Logistic regression uses balanced class weights and C=1. Random Forest uses 300 trees, maximum depth 12 and minimum leaf size 5. The MLP and GCN have two 32-unit hidden layers, ReLU, 0.2 dropout and the same trainable parameter counts at a given input dimension. The GCN adds symmetric normalized adjacency aggregation before both hidden layers. Its operator follows the standard normalized graph-convolution approach of [Kipf and Welling (2017)](https://arxiv.org/abs/1609.02907).

Neural fitting uses weighted binary cross-entropy, AdamW, learning rate 0.003, weight decay 0.001, up to 200 epochs and validation-AP early stopping with patience 25. Seeds 2026, 2027 and 2028 are used for Random Forest and neural models; deterministic logistic regression is fitted once. There are 30 runs and no hyperparameter sweep. CPU training elapsed time summed across runs is approximately 177 seconds, excluding imports, data preparation and evaluation. No paid model-training API was used; this does not measure Codex credits.

Selection uses mean validation average precision across the prescribed seeds. Predictions are averaged across seeds; the ensemble decision threshold maximizes validation F1. The lock records configuration, cohort, code and model hashes. All 12 prescribed comparisons were then evaluated on the test partition once. Average precision (AP) is the sklearn non-interpolated summary, not trapezoidal PR area. Scores are uncalibrated, especially under class weighting.

## Results

| Model | Terrain AP | Terrain + availability AP | Terrain + full InSAR AP |
|---|---:|---:|---:|
| Logistic regression | 0.640 | 0.826 | 0.811 |
| Random Forest | 0.652 | 0.871 | **0.887** |
| MLP | 0.657 | 0.759 | 0.850 |
| GCN | 0.672 | 0.700 | 0.852 |

Test prevalence is 0.368. The selected Random Forest has ROC-AUC 0.932, precision 0.715, recall 0.900 and F1 0.796 at its validation-derived threshold 0.3799. Its confusion counts are TN=676, FP=179, FN=50 and TP=448. The highest-ranked 10% of test cells contain 26.1% of positive cells. These are cell-level inventory results, not percentages of actual failures or damaged infrastructure.

![Model comparisons](model_results.png)

### Spatial uncertainty and interpretation

A paired bootstrap resamples the seven held-out blocks, including all their cells, for 1,000 replicates. The selected model's descriptive 95% AP interval is [0.619, 0.923]. The broad interval reflects strongly heterogeneous blocks and the small number of independent spatial units.

| Prescribed comparison | AP difference | Paired block interval |
|---|---:|---:|
| Full-feature GCN minus full-feature MLP | +0.0023 | [-0.0544, +0.0157] |
| Full-feature RF minus availability-control RF | +0.0158 | [-0.0263, +0.0401] |

These intervals include zero. This experiment does not establish GNN superiority or a robust extra RF benefit from LOS magnitudes beyond the availability pattern. The large terrain-to-radar improvement must not be described as purely deformation-driven. The MLP's full-versus-availability contrast has interval [0.0080, 0.2240], but multiple comparisons and seven spatial blocks prevent a broad significance claim.

Exploratory slices, performed after locking predictions without tuning, reinforce the limitations. Among 545 test cells with over 90% availability in all tracks, only 46 are positive; selected-model AP is 0.375. In 551 cells with under 50% availability in at least one track, 368 are positive and AP is 0.941. AP depends on prevalence, so these are not directly comparable accuracy estimates; they reveal strong association between missingness and labels. All 498 test positives occur in the LiDAR-interpreted subset. The interpretation-method field was not a predictor, but geography and mapping completeness remain potential confounders.

## Maps and GIS deliverables

![Spatial partitions, inventory and held-out scores](hazard_map.png)

![Prepared predictors](hokkaido_inputs.png)

`outputs/gis/heldout_scores.geojson` and `heldout_scores.tif` contain the held-out predictions. `cell_scores.geojson` includes the full retained cohort, with explicit fields identifying in-sample training predictions, validation predictions used for selection and held-out test predictions. Both the selected model score and full-feature GCN score are exported. White/nodata areas are unknown, not low hazard. The raster has 30 m output pixels solely for GIS compatibility; predictive support remains approximately 250 m.

`inspection_candidate` uses the validation threshold for demonstration only. No road/building damage or route safety is inferred. September historical OSM API requests returned HTTP 406, timeouts and DNS failures. A subsequent dated archive acquisition resolved the geometry gap: the [Geofabrik Hokkaido January 2018 archive](https://download.geofabrik.de/asia/japan/hokkaido/) supplies 4,221 clipped road/path records. Its WGS84 projection is documented in the shapefile PRJ. Approximately 61.7 MB of road members were read using HTTP ranges from the 241.1 MB ZIP; source hashes and archive ETag are saved.

The archive predates the earthquake by approximately eight months; it does not certify road completeness or construction dates. Intersections with retained held-out cells yield 1,007 segment records, totalling 135.09 km of mapped way geometry. Of that, 37.32 km lies in cells above the locked validation threshold. This is **screening-candidate length, not damaged-road length**. Separate carriageways and paths may contribute to mapped lengths. Across the whole bounding box, 1,106.44 km of mapped geometry lies outside retained scored cells; those sections are unknown, not low hazard.

Outputs are in `outputs/hokkaido_road_exposure_v1/`. The all-partitions layer retains training/validation/test provenance; the held-out layer is the preferred demonstration. Geometry checks verify that each segment lies within its assigned cell and carries the exact previously saved score. No infrastructure labels were fabricated and no original model was retrained. Attribution: © OpenStreetMap contributors, ODbL 1.0; extract by Geofabrik; clipped/intersected by this project.

![Historical road exposure demonstration](hokkaido_road_exposure.png)

## Exploratory shaking-context supplement

A separate USGS ShakeMap layer was obtained for [event us2000h8ty](https://earthquake.usgs.gov/earthquakes/eventpage/us2000h8ty). The selected USGS product was revised on 6 November 2018, not during the initial emergency response. Its approximately 0.0167° grid was sampled at mesh centroids by bilinear interpolation. The source's SHA-256 was verified against USGS product metadata. MMI, PGA (% g), PGV (cm/s) and three spectral-acceleration fields are stored separately from the frozen predictors. Interpolation does not create 250 m shaking measurements.

Nine fixed Random Forest fits (the same three seeds and hyperparameters as before) compare terrain+shaking, terrain+shaking+availability and terrain+shaking+full InSAR. Shaking predictors are MMI, log(1+PGA in % g) and log(1+PGV in cm/s). Fitting uses only the original training cells; reporting uses only the original validation cells. The test partition was not evaluated and its threshold/model selection remain unchanged.

| Development-only feature set | Mean-seed validation AP | Ensemble validation AP |
|---|---:|---:|
| Terrain + shaking | 0.681 | 0.681 |
| Terrain + shaking + radar availability | 0.778 | 0.779 |
| Terrain + shaking + full InSAR | 0.830 | 0.830 |

Radar retains a positive association with validation performance after these shaking controls, but the previously used validation set makes this an **exploratory supplement**, not fresh confirmation or causal evidence. The original full-InSAR RF mean-seed validation AP was approximately 0.829, so adding shaking barely changes that model's validation ranking performance. Supplementary model hashes, preprocessing states and predictions are in `outputs/shaking_supplement_v1/`.

![Retrospective shaking context](shaking_context.png)

## Development robustness checks

### Geographic influence of development results

A post-hoc diagnostic reuses saved ensemble validation predictions without retraining. Across six leave-one-block-out scoring subsets, full-feature GCN minus MLP AP remains negative, ranging from -0.195 to -0.043 (pooled difference -0.061). Full-feature RF minus the availability-control RF remains positive, ranging from +0.081 to +0.122 (pooled difference +0.104). The RF full-versus-terrain difference ranges from +0.299 to +0.410. These are overlapping scoring subsets of previously used validation data, not independent replications, cross-validation fits or confidence intervals.

The larger validation gain from LOS values contrasts with the much smaller held-out RF gain (+0.016, whose paired interval includes zero). Thus, development benefits should not be generalized uniformly across locations. AP also depends on prevalence and ranking composition. All block compositions and per-block metrics, including null AP/AUC for single-class blocks, are recorded in `reports/validation_influence.json`. No original selection, threshold or test result changed.

### Graph structure and label-boundary diagnostic

An additional development-only graph diagnostic finds 87.9% same-label training edges, compared with a 78.6% mean after 1,000 within-block label permutations. This is descriptive clustering, not proof of useful aggregation. On 365 validation cells with an oppositely labelled neighbour, full-feature GCN AP is 0.638 versus MLP AP 0.736; on 460 cells whose neighbours all share their label, AP is 0.970 versus 0.969. The GCN's uncalibrated Brier score is worse in both groups. These label-defined slices have different prevalence and reuse development data; they do not prove smoothing causes errors. Complete evidence and limitations are in `reports/graph_signal_diagnostic.md`.

### Alternative zero encoding

The source TIFFs designate NaN as nodata but also contain many exact zeros. Their zero-value meaning remains undocumented in the consulted sources. To quantify dependence on this assumption, a separate, predeclared development-only stress test retains every finite zero as valid and recalculates the same 12 radar features. Terrain features, partitions, Random Forest settings and seeds remain unchanged. Only the 5,120 training/validation cells are reaggregated; the test partition is not evaluated.

The alternative changes radar availability in 3,291 development cells. Mean valid fractions increase by 0.163, 0.166 and 0.191 for tracks 018, 116 and 122. Three fixed RF runs give ensemble validation AP 0.807, versus 0.830 for the original zero-as-missing model. Mean absolute score change is 0.063 and score-rank correlation is 0.964. This suggests similar overall rankings but meaningful sensitivity of numeric scores to encoding. Neither convention is confirmed by performance; the original convention is not selected or replaced on the strength of this comparison.

Artifacts are in `data/processed/zero_sensitivity_v1/` and `outputs/zero_sensitivity_v1/`; the configuration is `configs/zero_sensitivity_v1.json`. This supplements, rather than removes, the source-metadata limitation.

## NITCON reuse and Palu feasibility

The existing NITCON Palu data were read without modification. The cleaned asset set contains 113 paired tiles and 30,762 exact-geometry-unique pre-event building records after rejecting 631 out-of-tile records and merging one exact duplicate. Clipped/overlapping footprints may still duplicate physical buildings. A separate overlap audit finds 1,317 records intersecting the 25 published local landslide-domain features.

Those optical building data are not geotechnical labels and do not overlap the broader Palu inventory cohort. The tested Palu LiCSAR pair supplied accepted LOS on no mapped-failure pixels. Hokkaido was selected to obtain actual overlapping observed deformation; NITCON was not mixed into geographically unrelated training data. Palu remains a documented data-feasibility case and separate exposure example.

The separate `outputs/palu_infrastructure_screening/building_candidates.geojson` adds measured domain-overlap areas and fractions in EPSG:32750 and the intersecting source-domain identifiers. It contains no learned hazard or damage scores. Boundary accuracy and physical building uniqueness remain unverified. Reference: [Ian Watkinson (2019), landslide domains, CC BY 4.0](https://doi.org/10.17637/rh.9205184.v1).

![Separate Palu building overlap screen](palu_building_screening.png)

## Limits and remaining research

This is a completed, auditable prototype experiment, not an operational hazard service or a publication-ready multi-event validation. Principal limits are one event, seven test blocks, aggregated and potentially incomplete labels, uncertain raster CRS metadata, an assumed exact-zero missing-data rule and absence of coherence. The source processing and inventory releases were published after the earthquake, so response latency has not been demonstrated. The DEM is a DSM, and its temporal provenance and ancillary filling should be checked before a strict historical deployment claim.

Observed LOS may encode broad tectonic motion, vegetation/decorrelation patterns or geography as well as local failure. The primary experiment lacks explicit shaking controls; the development-only supplement now explores them, but geology, soil and rainfall remain uncontrolled. No causal link between displacement and landsliding is established. The regular terrain graph is an initial spatial model, not a heterogeneous infrastructure network. Errors may cluster over distances longer than the buffer. Threshold transfer and calibration remain untested.

For the remaining week, prioritize source confirmation of raster CRS/zero semantics, independent road-damage/building evidence, geology controls and external-event evaluation. A prospective Kumamoto protocol is saved in `configs/cross_event_protocol_v1.json`. Its official inventory is now cleaned: 80,541 meshes, 1,268 positive and 79,273 negative. Both candidate observed-InSAR TIFFs lack CRS tags; missing-data semantics, label-event alignment, positive-class radar coverage and original label independence are also unresolved. Article section 2.1 now confirms radar acquisitions on 15 and 29 April 2016, but this does not establish alignment with every failure in the sequence inventory. The original NIED source lists airborne SAR among mapping inputs, whereas a later article describes aerial-only mapping; this discrepancy requires clarification (see source_evidence_review.md). The gate decision is recorded in `reports/external_validation_gate.json`: no external model inference or accuracy claim. The external inventory prevalence is about 1.57%, much lower than the Hokkaido test prevalence, so AP would also need prevalence-aware interpretation. The present test set is consumed and must not be reused to tune models. A more sophisticated GNN is justified only after these data and evaluation issues are addressed.

## Source attribution and required inventory references

- Geospatial Information Authority of Japan: [inventory page and usage instructions](https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html). Derived layers are modified research outputs, not GSI-endorsed products.
- Iwahashi, J., Endo, R. and Nakano, T. (2022). Past earthquake-induced ground-hazard locations aggregated to quarter regional meshes. *Journal of the Geospatial Information Authority of Japan*, 135, 69–74. [DOI](https://doi.org/10.57499/JOURNAL_135_06).
- Yamagishi, H. and Iwahashi, J. (2020). 地震による斜面災害のGISを用いた地形・地質解析. In *地震による地すべり災害 ― 2018年北海道胆振東部地震*, Hokkaido University Press. Original inventory interpretation and GIS production credited to Yamagishi by GSI.
- Iwahashi, J. and Endo, R. (2023). 地震時地盤災害推計装置（SGDAS）の推計結果の定量的検証について. *Journal of the Geospatial Information Authority of Japan*, 136, 33–43. [DOI](https://doi.org/10.57499/JOURNAL_136_03).
- Kobayashi, T., Hayashi, K. and Yarai, H. (2019). Geodetically estimated location and geometry of the fault plane involved in the 2018 Hokkaido Eastern Iburi earthquake. *Earth, Planets and Space*, 71, 62. [DOI](https://doi.org/10.1186/s40623-019-1042-6).
- Copernicus DEM GLO-30 public tiles and [Copernicus 2017 global land cover](https://doi.org/10.5281/zenodo.3518036). Preserve original provider attribution and license terms when distributing data.

Detailed machine-readable results: `outputs/hokkaido_experiment_v1/test_results.json`, `uncertainty.json`, `diagnostics.json`; full comparison table: `reports/model_comparison.csv`. Source and build hashes are stored alongside the processed data and experiment lock.
