# Geographic stability of development results

Exploratory development-only diagnostic after primary evaluation; not fresh validation.

Saved seed predictions were averaged for five fixed models across 825 validation cells in six blocks. Each block was scored separately and removed once from pooled scoring. No models were retrained and no test predictions were scored.

| Comparison | Pooled validation AP difference | Range after excluding one block | Positive / negative contrasts |
|---|---:|---:|---:|
| gcn__terrain_insar minus mlp__terrain_insar | -0.0606 | [-0.1947, -0.0429] | 0 / 6 |
| random_forest__terrain_insar minus random_forest__terrain_availability | +0.1035 | [+0.0812, +0.1218] | 6 / 0 |
| random_forest__terrain_insar minus random_forest__terrain | +0.3546 | [+0.2995, +0.4099] | 6 / 0 |

## Block composition

| Block | Cells | Positive cells | Prevalence |
|---|---:|---:|---:|
| 114_946 | 240 | 79 | 0.329 |
| 115_950 | 39 | 0 | 0.000 |
| 116_949 | 78 | 0 | 0.000 |
| 117_947 | 239 | 192 | 0.803 |
| 117_948 | 129 | 20 | 0.155 |
| 118_943 | 100 | 16 | 0.160 |

## Interpretation limits

Previously used validation data; descriptive influence analysis, not independent replication or confidence intervals. AP depends on prevalence. Brier scores are uncalibrated.

A contrast changing sign indicates geographic sensitivity, not proof that either model is universally better. Consistently positive differences across these six overlapping subsets do not constitute six independent replications. Single-class block AP and ROC-AUC are undefined here and stored as null. Full numeric results and source hashes are in validation_influence.json.

Primary model selection, thresholds and held-out results remain unchanged.
