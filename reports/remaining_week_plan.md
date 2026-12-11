# One-week research delivery plan

The initial data, model and evaluation milestone is complete. Preserve the frozen Hokkaido experiment as the reference result. Its test set is now consumed; do not use it for further model selection.

| Day / milestone | Work | Acceptance criterion |
|---|---|---|
| 1 — completed | Audit NITCON, check Palu feasibility, acquire Hokkaido labels and observed InSAR | Source hashes, honest coverage audit, no substituted labels |
| 2 — completed prototype | Clean/project rasters, construct buffered spatial graph, run fixed baselines and GCN | Six meaningful unit tests and independent geometry/split audit pass |
| 3 — completed first experiment | Lock validation selection, evaluate once, quantify spatial uncertainty, export GIS | Saved model hashes and exported test scores agree; negative findings reported |
| 4 — road milestone completed; metadata unresolved | January 2018 road archive acquired, clipped and intersected with frozen scores; source CRS/zero-value questions documented | Road geometry/score checks pass; provider confirmation and independent damage labels remain outstanding |
| 5 — partial completion | USGS shaking context prepared; nine development-only control fits completed; prospective Kumamoto protocol and header probe saved | Geology and actual external-event evaluation remain; metadata gate has not passed |
| 6 — stress checks and interpretation | Examine source missingness semantics, mapping-method confounding and temporal data availability; review GIS with a geotechnical supervisor | Conclusions survive review or are narrowed explicitly; no safety claims from scores |
| 7 — submission package | Adapt report to institution format, verify citations/licenses, prepare methods diagram and presentation | Abstract matches implemented terrain-graph scope; all tables trace to saved outputs |

If only the completed prototype is submitted, describe it as a **single-event retrospective benchmark with historical road exposure and a separate Palu infrastructure-overlap demonstration**. Do not call it a validated infrastructure-aware GNN, a universal geotechnical hazard classifier, or a demonstrated rapid-response system.

Keep compute small: reuse prepared arrays and models; no broad architecture sweep. Spend effort on independent data, uncertainty and source verification before bigger models. A second event with honest results is more valuable than repeatedly tuning this already-used test set.
