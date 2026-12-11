# Graph signal and boundary diagnostic

This exploratory analysis uses the original training and validation partitions only. The GCN and MLP predictions were saved in the primary experiment; neither model was fitted again. The diagnostic does not establish a causal explanation for the GCN's performance.

## Graph integrity and local clustering

The training graph has 4,295 nodes, 7,874 undirected edges and 24 connected components. Validation has 825 nodes, 1,488 undirected edges and six components. Neither partition has isolated nodes. Edges are reciprocal, have no duplicates or self edges in the stored graph, and do not cross partitions. Model self loops remain part of the convolution operator.

Training edges connect equally labelled cells in 87.9% of cases. Permuting labels within the original 5 km blocks 1,000 times produces a mean of 78.6% and a descriptive 95% band of 78.0–79.2%. This accounts for block prevalence but not all spatial dependence; it is not a calibrated significance test. The result shows local label clustering beyond this simple baseline, not that graph aggregation must improve prediction.

## Validation boundary analysis

A boundary node has at least one immediate neighbour with the opposite inventory label. An interior node has neighbours and all share its label. These labels are used only for post-hoc diagnostics and are never inputs to the model or a deployable boundary detector.

| Validation group | Cells | Positive fraction | MLP AP | GCN AP | MLP Brier | GCN Brier |
|---|---:|---:|---:|---:|---:|---:|
| Mixed-label neighbours | 365 | 0.504 | 0.736 | 0.638 | 0.221 | 0.239 |
| Same-label neighbours | 460 | 0.267 | 0.969 | 0.970 | 0.127 | 0.141 |

Brier scores concern uncalibrated predictions; smaller is better. Compare models within each group. Do not interpret the difference between groups as a pure boundary effect: class prevalence, geography, feature distributions and inventory completeness also differ. The two-hop GCN can aggregate beyond immediate neighbours, so the slice is an approximate structural diagnostic rather than its complete receptive field.

The largest AP disadvantage appears at mixed-label neighbourhoods. This is consistent with local averaging being problematic at abrupt transitions, but does not establish oversmoothing, a physical failure mechanism or causality. The GCN also has a higher Brier score in both groups. Similar interior AP therefore does not imply equally calibrated predictions.

![Development-only graph diagnostic](graph_signal_diagnostic.png)

## Verification and reproducibility

Run `python scripts/diagnose_graph_signal.py`, then `python scripts/plot_graph_diagnostic.py`. Assertions check edge reciprocity/uniqueness, partition separation, complete slice counts, saved validation AP against the original lock, and unchanged primary artifacts. Input/config/script hashes are stored in `graph_signal_diagnostic.json`. No external-event inference or test scoring occurs.

Do not choose a new graph or architecture using the consumed original test set. A future edge-design comparison needs a separately documented development experiment and fresh independent evaluation.
