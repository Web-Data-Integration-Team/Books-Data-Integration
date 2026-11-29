# Data Fusion Normalization Experiment Results

This is a new experiment, not a reproduction of the missing historical isolated run. It holds the source XML, correspondence files, evaluation XML, record grouping, attribute scope, strategy grid, trust settings, and evaluator constant. It compares the legacy normalization implementation from `fde6f25` with the active shared helpers. Correspondences are fixed, so these results measure Data Fusion behavior only; they do not measure Identity Resolution improvement.

## Frozen design

Both arms use the exact 13,076 correspondence pairs and the same 48 evaluation records split deterministically into 24 development and 24 test IDs. Each arm chooses among the same strategy grid using development tolerant accuracy only; tie-breaking follows the notebook's candidate order. Thus selected per-attribute fusion strategies may differ by arm, but no test labels select a strategy. `series` is excluded in both, matching the active notebook. See `manifests/frozen_inputs_and_split.json` and arm configs for hashes and exact IDs.

## Custom strict/tolerant results (held-out test)

The custom evaluator reports correct values / evaluated gold values. Strict and tolerant definitions follow the current Data Fusion source. This is a value-level attribute accuracy, not Identity Resolution precision/recall/F1.

| attribute        |   denominator_baseline |   strict_correct_baseline |   strict_accuracy_baseline |   tolerant_correct_baseline |   tolerant_accuracy_baseline |   strict_errors_baseline |   tolerant_errors_baseline |   denominator_treatment |   strict_correct_treatment |   strict_accuracy_treatment |   tolerant_correct_treatment |   tolerant_accuracy_treatment |   strict_errors_treatment |   tolerant_errors_treatment |
|:-----------------|-----------------------:|--------------------------:|---------------------------:|----------------------------:|-----------------------------:|-------------------------:|---------------------------:|------------------------:|---------------------------:|----------------------------:|-----------------------------:|------------------------------:|--------------------------:|----------------------------:|
| title            |                     24 |                        23 |                   0.958333 |                          23 |                     0.958333 |                        1 |                          1 |                      24 |                         23 |                    0.958333 |                           23 |                      0.958333 |                         1 |                           1 |
| authors_author   |                     24 |                        21 |                   0.875    |                          22 |                     0.916667 |                        3 |                          2 |                      24 |                         21 |                    0.875    |                           22 |                      0.916667 |                         3 |                           2 |
| publisher        |                     24 |                        14 |                   0.583333 |                          18 |                     0.75     |                       10 |                          6 |                      24 |                         14 |                    0.583333 |                           18 |                      0.75     |                        10 |                           6 |
| publication_date |                     24 |                        24 |                   1        |                          24 |                     1        |                        0 |                          0 |                      24 |                         24 |                    1        |                           24 |                      1        |                         0 |                           0 |
| page_count       |                     23 |                        10 |                   0.434783 |                          14 |                     0.608696 |                       13 |                          9 |                      23 |                         10 |                    0.434783 |                           14 |                      0.608696 |                        13 |                           9 |
| OVERALL          |                    119 |                        92 |                   0.773109 |                         101 |                     0.848739 |                       27 |                         18 |                     119 |                         92 |                    0.773109 |                          101 |                      0.848739 |                        27 |                          18 |

## PyDI evaluator (reported separately)

Baseline: overall 0.6526946107784432 (109/167 attribute evaluations; 24 records; macro 0.6524327122153208). Treatment: overall 0.6526946107784432 (109/167 attribute evaluations; 24 records; macro 0.6524327122153208). See per-arm `pydi_metrics_test.json`; this PyDI denominator is kept separate from the custom evaluator table.

## Output differences and structure

Stable provenance groups are identical across arms. The fused outputs contain 139,147 rows in Baseline and 139,147 in Treatment; 139,720 group-attribute values differ. On the custom test prediction table, 24 of 119 entity-attribute predictions differ. See `fused_value_differences.csv` and `test_prediction_comparison.csv` for details. Per-arm `structural_validation.json` checks non-null/unique output IDs and exact-once source-record references.

## Interpretation limits

The 48-item evaluation set is used as supplied; its truth provenance is not independently revalidated here. Fixed correspondences isolate fusion from matching, but inherited identity errors can still affect fused groups. The candidate grid is selected on the small 24-entity development partition, so strategy choices are uncertain. The tolerant evaluator uses shared current comparison helpers for both arms, including publisher comparison, so normalization differences in fused values are assessed under one common scoring rule. The Baseline publisher vote retains the legacy empty-key fallback behavior; the Treatment uses the current shared normalizer and current vote grouping exactly as implemented.

## Reproducibility

See `baseline/run_manifest.json`, `treatment/run_manifest.json`, and `manifests/frozen_inputs_and_split.json` for input, code, config, runtime, split, and output hashes. Arm output directories contain the full fused CSV, strategy grid/selection, predictions, custom metrics, PyDI metrics, error rows, debug log, and structural checks.
