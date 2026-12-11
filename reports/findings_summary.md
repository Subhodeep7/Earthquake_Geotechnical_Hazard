# Research findings for supervisor review

**Study:** retrospective ground-failure mapping for the 2018 Hokkaido Eastern Iburi earthquake, with terrain graphs, observed InSAR and a historical road-exposure demonstration.

## What is complete

- 6,473 cleaned approximately 250 m meshes, 42 predictors and a spatial graph with 23,662 directed edges.
- Buffered train/validation/test partitions, training-only preprocessing and a recorded model-selection lock.
- Thirty fixed baseline/GNN runs, nine development-only shaking-control runs and three zero-encoding sensitivity runs; no broad hyperparameter search.
- Held-out GIS scores, historical road/cell intersections and a separate Palu building-overlap demonstration using cleaned NITCON assets.
- Source hashes, saved predictions, model artifacts, meaningful unit tests and independent consistency checks.

## Main result

| Held-out comparison | Average precision |
|---|---:|
| Random Forest, terrain only | 0.652 |
| Random Forest, terrain + radar availability | 0.871 |
| Random Forest, terrain + full InSAR | **0.887** |
| MLP, terrain + full InSAR | 0.850 |
| GCN, terrain + full InSAR | 0.852 |

The selected Random Forest has precision 0.715, recall 0.900 and F1 0.796 at a validation-derived threshold. AP is a precision–recall ranking summary, **not percentage accuracy**. Test prevalence is 0.368; there are only seven held-out spatial blocks.

Paired block intervals include zero for the GCN–MLP difference and the full-InSAR–availability RF difference. The experiment therefore does not establish graph superiority or a robust extra RF benefit from LOS values beyond their availability pattern. This negative finding belongs in the abstract and discussion.

## Sensitivity and practical outputs

The development-only shaking comparison has validation AP 0.681 for terrain+shaking, 0.779 with radar availability and 0.830 with full InSAR. These are exploratory results on reused validation data, not fresh test results.

Retaining finite raster zeros as valid changes ensemble validation AP from 0.830 to 0.807. Score-rank correlation is 0.964, but mean absolute score change is 0.063. The source encoding must be confirmed; performance cannot determine the correct convention.

Historical road geometry produces 1,007 held-out road/cell segments. Of 135.09 km of mapped way geometry in held-out cells, 37.32 km across 257 segments exceeds the screening threshold. These include paths and tracks and are **inspection candidates, not verified damaged roads**. The archive is dated January 2018, approximately eight months before the earthquake.

## What is not established

The graph has terrain nodes, with infrastructure overlaid afterward. Road damage, building damage, subsidence classes, route passability, geographic transfer and real-time response latency are not validated. Radar CRS and exact-zero semantics remain assumptions. No coherence raster was supplied.

Kumamoto's external inventory is prepared (80,541 cells, 1,268 positive), but the external test has not been run. Required metadata, acquisition/label timing, positive-class coverage and original label-independence checks remain open. The publisher page for Sakai et al. (2022) exposes only a subscription preview, which does not resolve its detailed inventory methods; no restricted content was accessed.

## Appropriate submission wording

“A reproducible single-event retrospective benchmark of observed InSAR and terrain graph learning, with missingness controls, spatial uncertainty and historical infrastructure-exposure screening.”

Avoid claims that the GNN is best, that 88.7% of infrastructure damage was detected, that the scores are calibrated probabilities, or that this is a validated operational rapid-response system. The full report, data provenance and code support the narrower wording above.

Detailed methods, citations and limitations: [research report](research_report.md). Implemented architecture: [workflow](method_workflow.png). Outstanding external-validation requirements: [gate record](external_validation_gate.json).
