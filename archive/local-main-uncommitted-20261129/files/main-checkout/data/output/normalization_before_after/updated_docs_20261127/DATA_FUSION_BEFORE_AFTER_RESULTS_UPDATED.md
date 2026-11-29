# Data Fusion Normalization Experiment Results

This is a new experiment, not a reproduction of the missing historical isolated run. It holds the source XML, correspondence files, evaluation XML, record grouping, attribute scope, strategy grid, trust settings, and evaluator constant. It compares the legacy normalization implementation from `fde6f25` with the active shared helpers. Correspondences are fixed, so these results measure Data Fusion behavior only; they do not measure Identity Resolution improvement.

## Normalization definitions and scope

**Baseline** recovers the inline logic from `data_fusion.ipynb` at commit `fde6f25`: `clean_title` repeatedly removes a trailing parenthetical and only the selected `: a/an novel|thriller|memoir|mystery|romance|novella...` suffix; publication dates remain source-form values. Publisher voting uses the legacy `pub_tokens`: accent folding, parenthetical removal, punctuation/apostrophe removal, `&` to `and`, initials joined, and a stop list that includes terms such as `Books`, `Press`, `Group`, `Sons`, `UK`, and `USA` (with the pre-existing fallback to original tokens if all words are removed).

**Treatment** uses the shared `normalize_main_title` (including DBpedia `SECONDARY` extraction and the selected trailing cleanup), `normalize_publication_year` (recognized dates reduced to a four-digit year), and the `normalize_publisher` version captured when the experiment ran for publisher-vote keys. The as-run publisher helper SHA-256 was `524dbb9861947b8b55ffc39c1f24b9699b71554b3a390c4a757d9d6ffed02349`; the currently aligned helper is `eda9f6acb192dfb83ed6b3e4e654c2e34ce3eb9fe31cc2f37a17199d695b83b8`. These results do not evaluate the newly aligned publisher policy. Original publisher strings are retained as values; normalization affects keys/comparison. The common evaluation comparator is identical in both arms and used the run-time year and publisher comparison helpers.

The old committed notebook also registered `series` as a fixed fuser, while the active working-copy notebook intentionally excludes it. To keep the requested attribute scope identical and honor the current project decision, this experiment excludes `series` in both arms. Therefore the Baseline is an exact recovery of the old normalization rules, not a reproduction of every other historical notebook behavior.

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

## Development results (used for strategy selection)

Development labels were used only to choose strategy candidates. These values are not held-out test results.

| attribute        |   denominator_baseline |   strict_correct_baseline |   strict_accuracy_baseline |   tolerant_correct_baseline |   tolerant_accuracy_baseline |   strict_errors_baseline |   tolerant_errors_baseline |   denominator_treatment |   strict_correct_treatment |   strict_accuracy_treatment |   tolerant_correct_treatment |   tolerant_accuracy_treatment |   strict_errors_treatment |   tolerant_errors_treatment |
|:-----------------|-----------------------:|--------------------------:|---------------------------:|----------------------------:|-----------------------------:|-------------------------:|---------------------------:|------------------------:|---------------------------:|----------------------------:|-----------------------------:|------------------------------:|--------------------------:|----------------------------:|
| title            |                     24 |                        21 |                   0.875    |                          21 |                     0.875    |                        3 |                          3 |                      24 |                         21 |                    0.875    |                           21 |                      0.875    |                         3 |                           3 |
| authors_author   |                     24 |                        23 |                   0.958333 |                          23 |                     0.958333 |                        1 |                          1 |                      24 |                         23 |                    0.958333 |                           23 |                      0.958333 |                         1 |                           1 |
| publisher        |                     24 |                        14 |                   0.583333 |                          19 |                     0.791667 |                       10 |                          5 |                      24 |                         14 |                    0.583333 |                           19 |                      0.791667 |                        10 |                           5 |
| publication_date |                     24 |                        23 |                   0.958333 |                          23 |                     0.958333 |                        1 |                          1 |                      24 |                         23 |                    0.958333 |                           23 |                      0.958333 |                         1 |                           1 |
| page_count       |                     23 |                        13 |                   0.565217 |                          18 |                     0.782609 |                       10 |                          5 |                      23 |                         13 |                    0.565217 |                           18 |                      0.782609 |                        10 |                           5 |
| OVERALL          |                    119 |                        94 |                   0.789916 |                         104 |                     0.87395  |                       25 |                         15 |                     119 |                         94 |                    0.789916 |                          104 |                      0.87395  |                        25 |                          15 |

## Selected final fusion strategies

The two arms selected the following strategies using their development grids. This table names the normalization arm separately from its selected fuser:

| attribute        | baseline_function   | baseline_trust_order         | treatment_function   | treatment_trust_order        | same_selected_strategy   |
|:-----------------|:--------------------|:-----------------------------|:---------------------|:-----------------------------|:-------------------------|
| title            | shortest_string     | -                            | shortest_string      | -                            | True                     |
| publisher        | prefer_higher_trust | amazon > goodreads > dbpedia | prefer_higher_trust  | amazon > goodreads > dbpedia | True                     |
| publication_date | voting              | -                            | voting               | -                            | True                     |
| format           | prefer_higher_trust | amazon > goodreads > dbpedia | prefer_higher_trust  | amazon > goodreads > dbpedia | True                     |
| language         | prefer_higher_trust | amazon > goodreads > dbpedia | prefer_higher_trust  | amazon > goodreads > dbpedia | True                     |
| authors_author   | prefer_higher_trust | goodreads > amazon > dbpedia | prefer_higher_trust  | goodreads > amazon > dbpedia | True                     |
| page_count       | minimum             | -                            | minimum              | -                            | True                     |
| rating           | median              | -                            | median               | -                            | True                     |
| ratings_count    | median              | -                            | median               | -                            | True                     |
| price            | prefer_higher_trust | amazon > goodreads > dbpedia | prefer_higher_trust  | amazon > goodreads > dbpedia | True                     |
| genres_genre     | prefer_higher_trust | goodreads > amazon > dbpedia | prefer_higher_trust  | goodreads > amazon > dbpedia | True                     |
| edition          | prefer_higher_trust | amazon > goodreads > dbpedia | prefer_higher_trust  | amazon > goodreads > dbpedia | True                     |
| awards_award     | prefer_higher_trust | goodreads > amazon > dbpedia | prefer_higher_trust  | goodreads > amazon > dbpedia | True                     |

## PyDI evaluator (reported separately)

Baseline: overall 0.6526946107784432 (109/167 attribute evaluations; 24 records; macro 0.6524327122153208). Treatment: overall 0.6526946107784432 (109/167 attribute evaluations; 24 records; macro 0.6524327122153208). See per-arm `pydi_metrics_test.json`; this PyDI denominator is kept separate from the custom evaluator table.

## Output differences and structure

Stable provenance groups are identical across arms. The fused outputs contain 139,147 rows in Baseline and 139,147 in Treatment; 124,533 substantive/raw attribute values differ: {'publication_date': 122992, 'title': 1541}. Internal fusion confidence/metadata changes are reported separately in `comparison_summary.json`: {'_fusion_metadata': 11091, '_fusion_confidence': 4096}. In the 119 custom test entity-attribute predictions, 24 literal predictions differ; inspect the prediction comparison because representation-only year changes can still score identically. See `fused_value_differences.csv` and `test_prediction_comparison.csv`. Per-arm `structural_validation.json` checks non-null/unique output IDs and exact-once source-record references.

Changed values in the five scored fields (title, publisher, publication date, page count, authors): `title` 1,541, `publisher` 0, `publication_date` 122,992, `page_count` 0, `authors_author` 0. The differences are concentrated in normalized title outputs and year-only publication-date outputs; the final selected publisher strategy was source-trust preference, so publisher token grouping did not affect the final fused publisher values.

Representative fused-value changes (raw source strings and provenance remain available in the arm CSVs):

| Attribute | Source record IDs in group | Baseline fused value | Treatment fused value |
|---|---|---|---|
| title | amazon_id_8580 \| dbpedia_id_41850 \| goodreads_id_82 | The Color Purple | The Dreamers |
| title | dbpedia_id_30916 \| goodreads_id_184 | Bridge to Terabithia | Preacher's Boy |
| title | amazon_id_4160 \| dbpedia_id_40614 \| goodreads_id_371 | The Eye of the World | The Conan Chronicles |
| title | dbpedia_id_42999 \| goodreads_id_733 | Something Wicked This Way Comes | The Fog Horn and Other Stories |
| publication_date | amazon_id_947 \| goodreads_id_1 | 2008-09-14 | 2008.0 |
| publication_date | amazon_id_1104 \| goodreads_id_2 | 2004-09-28 | 2004.0 |
| publication_date | amazon_id_352 \| goodreads_id_3 | 2006-05-23 | 2006.0 |
| publication_date | amazon_id_3046 \| goodreads_id_4 | 1995-11-21 | 1995.0 |

## Interpretation limits

The 48-item evaluation set is used as supplied; its truth provenance is not independently revalidated here. Fixed correspondences isolate fusion from matching, but inherited identity errors can still affect fused groups. The candidate grid is selected on the small 24-entity development partition, so strategy choices are uncertain. The tolerant evaluator uses shared current comparison helpers for both arms, including publisher comparison, so normalization differences in fused values are assessed under one common scoring rule. The Baseline publisher vote retains the legacy empty-key fallback behavior; the Treatment uses the current shared normalizer and current vote grouping exactly as implemented. `publisher_vote` was in the development grid but was not selected in either arm, so publisher token grouping did not determine the final fused publisher values. All 24 publication-date test outputs differ in representation (full source date versus year-only) while both correctly match the year-level truth; this is a normalization effect, not a score gain. Changed fused title examples are observations from fixed clusters, not independently verified title judgments; some are visibly concerning and merit identity/title review before making a quality claim.

## Reproducibility

See `baseline/run_manifest.json`, `treatment/run_manifest.json`, and `manifests/frozen_inputs_and_split.json` for input, code, config, runtime, split, and output hashes. Arm output directories contain the full fused CSV, strategy grid/selection, predictions, custom metrics, PyDI metrics, error rows, debug log, and structural checks.
