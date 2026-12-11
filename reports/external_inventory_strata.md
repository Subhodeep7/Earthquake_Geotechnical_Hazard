# Kumamoto inventory source and coverage audit

Feasibility analysis of existing labels and raster headers only. No external model was fitted, selected or evaluated, and no new cohort exclusions were applied.

| Source group | Meshes | Positive | Negative | Positive fraction | 5 km blocks containing positives |
|---|---:|---:|---:|---:|---:|
| NIED | 74,392 | 435 | 73,957 | 0.585% | 114 |
| NILIM | 6,149 | 833 | 5,316 | 13.547% | 23 |
| Combined | 80,541 | 1,268 | 79,273 | 1.574% | Not additive: source regions may share blocks |

Source identifiers agree between the slope-failure and landslide layers for every mesh. NIED has 425 slope-failure positives and 13 landslide positives, with three overlapping; NILIM has 813 and 85, with 65 overlapping. Their logical unions reproduce the 1,268 prepared positives.

## Interpretation

NILIM covers about 7.6% of meshes but supplies about 65.7% of positive cells. Its positive fraction is about 23 times the NIED fraction. This is not evidence of an error by either provider: geography, true failure distribution, survey methods and inventory completeness can all contribute. It does mean a pooled external score would not fully describe performance across the two source regions. Source labels remain excluded from model predictors.

GSI documents the NILIM/Sakai component inside Aso and the NIED component outside Aso. The uncertainty about original NIED mapping inputs remains unresolved. The audit does not justify selecting only the easier or more favourable source group for testing. See `source_evidence_review.md` for that source discrepancy.

## Conditional geometric footprint check

Assuming the numeric TIFF header bounds are longitude/latitude, 80,256 complete meshes, including 1,267 positive meshes, lie inside both candidate track rectangles. The other 285 meshes, including one positive, are not fully inside. This is only a bounding-rectangle intersection, not observed valid-pixel coverage, an accepted external cohort or confirmation of the radar datum. It does not satisfy the protocol's positive-class valid-radar coverage gate.

The NIED group includes 1,033 cells whose existing water-percent field exceeds 50%; none occur in NILIM. The source water layer is historical and does not establish current water extent. These counts are descriptive; no cells were removed here.

## Prospective reporting addendum

If all eligibility gates pass, retain pooled evaluation and additionally report sample counts, prevalence and the existing metrics separately for NIED and NILIM source regions. Use the same frozen model and Hokkaido-derived threshold for both. Do not recalibrate, refit or tune to either source. Label this addendum as specified after inspecting inventory composition but before any external model predictions. It adds reporting, not a new selection rule or relaxed eligibility gate. AP must be interpreted with each group's prevalence; source-stratified performance is not a causal estimate of provider quality.

The external inference gate remains **closed**. Raster CRS and missingness, event/label alignment, reference independence and actual valid-data coverage remain outstanding.

![Inventory source regions and positive cells](external_inventory_strata.png)

Reproduce with `python scripts/audit_external_inventory.py`. Numeric outputs and input/script hashes are in `external_inventory_strata.json`. The original processed inventory and frozen protocol have not been modified.
