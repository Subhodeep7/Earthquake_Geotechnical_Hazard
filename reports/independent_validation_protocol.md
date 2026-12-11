# Prospective cross-event validation

This is a design, **not a completed second-event result**. The machine-readable protocol is `configs/cross_event_protocol_v1.json`.

Use Hokkaido for development and the 2016 Kumamoto earthquake as the candidate external test. GSI's inventory catalog provides a compatible mesh-label framework, but suitable observed InSAR, pre-event land cover and shaking products must pass the documented feasibility gates before this protocol can be executed. Do not treat imagery, modeled fault displacement or missing radar as observed LOS.

The current Hokkaido scores cannot establish transfer. In particular, the three named orbit features cannot simply be assigned to three different target-event tracks. The new experiment therefore defines pooled absolute-LOS summaries from raster pixels and reports their remaining dependence on viewing geometry. It adds modeled shaking as a separate control before asking whether radar contributes additional information. This is a new representation, not a change to the completed benchmark.

Reuse the original training and validation regions for development, keep the original test out of tuning, and lock all new preprocessing/model/threshold decisions before running external-test inference. Retain the existing primary experiment unchanged. Log the external data acquisition, eligibility decisions and all exclusions. If documentation, coverage or label independence is inadequate, report the validation as infeasible rather than lower the gates after inspecting performance.

Source reconnaissance found two observed InSAR products and companion standard-deviation products in [GSI release 2025-006-S](https://research-opendata.gsi.go.jp/tech_data/2025-006-S/download-e.html). Header inspection found missing CRS tags in both tracks; the metadata gate remains unmet. The evidence is saved in `reports/kumamoto_feasibility_probe.json`.

The official inventory is now prepared in `data/processed/kumamoto_inventory_v1/`: 80,541 meshes, 1,268 positive and 79,273 negative, with NIED/NILIM source identifiers retained. Counts and geometry were audited for feasibility, but no external model predictions or performance were evaluated. The original mapping methods still require an independence review; publication of SAR analyses alongside an inventory does not by itself prove either independence or leakage. Current gate statuses are recorded in `reports/external_validation_gate.json`.

No cross-event accuracy, geographic generalization, infrastructure benefit or response-time claim is justified until this experiment is actually run. The January 2018 road overlay is a useful exposure demonstration but supplies no road-damage ground truth.

## Reporting addendum — 1 December 2026, before external inference

Inventory-only auditing identifies 74,392 NIED meshes (435 positive) and 6,149 NILIM meshes (833 positive). If the existing gates pass, report the prescribed metrics both pooled and separately by source, with counts and prevalence and the identical frozen model/threshold. This addendum follows inspection of source composition, not model predictions; it does not change eligibility, features, training or model selection. Do not compare source AP without its prevalence or interpret differences as provider quality. Details: `reports/external_inventory_strata.md`.
