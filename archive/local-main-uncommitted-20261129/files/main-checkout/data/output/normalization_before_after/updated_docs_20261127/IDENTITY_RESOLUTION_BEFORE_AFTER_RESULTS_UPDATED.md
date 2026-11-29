# Identity Resolution before/after results — new experiment

> This is not a reproduction of historical V2. See `experiment_plan.md` and `run_manifest.json`.

## Development results

| arm       | pair              |   positive_labels |   candidate_pairs |   candidate_recall |   reduction_ratio |   TP |   FP |   FN |   TN |   precision |   recall |       F1 |   predicted_one_to_one_correspondences |
|:----------|:------------------|------------------:|------------------:|-------------------:|------------------:|-----:|-----:|-----:|-----:|------------:|---------:|---------:|---------------------------------------:|
| baseline  | goodreads_dbpedia |                44 |           1074609 |           0.977273 |          0.999655 |   34 |   10 |   10 |  124 |    0.772727 | 0.772727 | 0.772727 |                                   7367 |
| baseline  | amazon_dbpedia    |                51 |           1217067 |           0.960784 |          0.999487 |   24 |    5 |   27 |  113 |    0.827586 | 0.470588 | 0.6      |                                   2333 |
| treatment | goodreads_dbpedia |                44 |           1071227 |           0.954545 |          0.999656 |   30 |   15 |   14 |  119 |    0.666667 | 0.681818 | 0.674157 |                                   7978 |
| treatment | amazon_dbpedia    |                51 |           1212964 |           0.960784 |          0.999488 |   25 |    5 |   26 |  113 |    0.833333 | 0.490196 | 0.617284 |                                   2484 |

## Held-out test results

| arm       | pair              |   positive_labels |   candidate_pairs |   candidate_recall |   reduction_ratio |   TP |   FP |   FN |   TN |   precision |   recall |       F1 |   predicted_one_to_one_correspondences |
|:----------|:------------------|------------------:|------------------:|-------------------:|------------------:|-----:|-----:|-----:|-----:|------------:|---------:|---------:|---------------------------------------:|
| baseline  | goodreads_dbpedia |                68 |           1074609 |           0.970588 |          0.999655 |   44 |    6 |   24 |  109 |    0.88     | 0.647059 | 0.745763 |                                   7367 |
| treatment | goodreads_dbpedia |                68 |           1071227 |           0.970588 |          0.999656 |   46 |    7 |   22 |  108 |    0.867925 | 0.676471 | 0.760331 |                                   7978 |
| baseline  | amazon_dbpedia    |                50 |           1217067 |           1        |          0.999487 |   33 |    5 |   17 |  123 |    0.868421 | 0.66     | 0.75     |                                   2333 |
| treatment | amazon_dbpedia    |                50 |           1212964 |           0.96     |          0.999488 |   33 |    5 |   17 |  123 |    0.868421 | 0.66     | 0.75     |                                   2484 |

## Paired test comparison

Treatment minus Baseline F1: Goodreads–DBpedia **+0.0146**; Amazon–DBpedia **+0.0000**.
Changed predictions among labeled test pairs: **11**. See `comparison/changed_test_predictions.csv`.

Representative changed predictions:

| Pair | ID 1 | ID 2 | Label | Baseline | Treatment | Source titles |
|---|---|---|---|---:|---:|---|
| goodreads_dbpedia | goodreads_id_11872 | dbpedia_id_41228 | True | False | True | The Daybreakers / The Daybreakers (novel) |
| goodreads_dbpedia | goodreads_id_296 | dbpedia_id_52153 | True | True | False | The Thirteenth Tale / The Thirteenth Tale |
| goodreads_dbpedia | goodreads_id_30046 | dbpedia_id_4695 | False | True | False | Asking For It / Asking For It (novel) |
| goodreads_dbpedia | goodreads_id_30774 | dbpedia_id_49100 | True | False | True | Valentine Princess / The Princess Diaries, Volume VII and 3/4: Valentine Princess |
| goodreads_dbpedia | goodreads_id_34741 | dbpedia_id_24470 | False | False | True | Make Love! the Bruce Campbell Way / Make Love! The Bruce Campbell Way |
| goodreads_dbpedia | goodreads_id_37541 | dbpedia_id_36500 | True | False | True | Subtle Is the Lord: The Science and the Life of Albert Einstein / Subtle is the Lord |
| goodreads_dbpedia | goodreads_id_41315 | dbpedia_id_4128 | True | True | False | Anime: from Akira to Princess Mononoke, Experiencing Contemporary Japanese Animation / Anime from Akira to Princess Mononoke |
| goodreads_dbpedia | goodreads_id_46027 | dbpedia_id_56509 | True | False | True | Ventus / Ventus (novel) |
| goodreads_dbpedia | goodreads_id_5058 | dbpedia_id_18781 | False | False | True | How to Be a Woman / How to Be a Woman |
| amazon_dbpedia | amazon_id_19097 | dbpedia_id_59192 | True | False | True | Zoo / Zoo (Patterson novel) |
| amazon_dbpedia | amazon_id_39589 | dbpedia_id_1433 | True | True | False | A Mother's Reckoning: Living in the Aftermath of Tragedy / A Mother's Reckoning |

Representative sampled errors (full details in the per-arm error CSVs):

| Arm | Pair | Error | IDs | Candidate generated | Titles |
|---|---|---|---|---:|---|
| baseline | goodreads_dbpedia | FN | goodreads_id_37388 / dbpedia_id_27801 | False | لا سكاكين في مطابخ هذه المدينة / No Knives in the Kitchens of This City |
| baseline | goodreads_dbpedia | FN | goodreads_id_9830 / dbpedia_id_18274 | True | Hitler / Hitler (Kershaw books)  Hitler: A Biography  1 |
| baseline | goodreads_dbpedia | FN | goodreads_id_27632 / dbpedia_id_23881 | True | Lost and Found / Lost and Found (novel) |
| baseline | amazon_dbpedia | FN | amazon_id_23093 / dbpedia_id_52246 | True | The Time Traveler's Wife / The Time Traveler's Wife |
| baseline | amazon_dbpedia | FN | amazon_id_26635 / dbpedia_id_47921 | True | The Night Tiger: A Novel / The Night Tiger |
| baseline | amazon_dbpedia | FN | amazon_id_20375 / dbpedia_id_59121 | True | Zen and the Art of Motorcycle Maintenance: An Inquiry into Values / Zen and the Art of Motorcycle Maintenance |
| treatment | goodreads_dbpedia | FP | goodreads_id_34741 / dbpedia_id_24470 | True | Make Love! the Bruce Campbell Way / Make Love! The Bruce Campbell Way |
| treatment | goodreads_dbpedia | FN | goodreads_id_37388 / dbpedia_id_27801 | False | لا سكاكين في مطابخ هذه المدينة / No Knives in the Kitchens of This City |
| treatment | goodreads_dbpedia | FN | goodreads_id_9830 / dbpedia_id_18274 | True | Hitler / Hitler (Kershaw books)  Hitler: A Biography  1 |
| treatment | amazon_dbpedia | FN | amazon_id_39589 / dbpedia_id_1433 | False | A Mother's Reckoning: Living in the Aftermath of Tragedy / A Mother's Reckoning |
| treatment | amazon_dbpedia | FN | amazon_id_23093 / dbpedia_id_52246 | True | The Time Traveler's Wife / The Time Traveler's Wife |
| treatment | amazon_dbpedia | FN | amazon_id_26635 / dbpedia_id_47921 | True | The Night Tiger: A Novel / The Night Tiger |

## Frozen design and split

- Baseline: exact legacy-style normalization in commit `f7d9a688f7566190c1c8b18e52d3dfd4659814d0` (the extracted title and publisher functions were AST-compared with notebook cells 4 and 20). It removes bracketed/parenthetical title text and colon/hyphen suffixes, uses the legacy DBpedia title pattern, takes the first four publication-date characters as the year, and applies the inline publisher stop-word policy.
- Treatment: `book_normalization.py` title/year functions and the `publisher_normalization.py` version captured when the experiment ran. Its as-run publisher helper SHA-256 is `524dbb9861947b8b55ffc39c1f24b9699b71554b3a390c4a757d9d6ffed02349`; the currently aligned helper SHA-256 is `eda9f6acb192dfb83ed6b3e4e654c2e34ce3eb9fe31cc2f37a17199d695b83b8`. The reported results do not evaluate the newly aligned publisher policy. The title/year helper does not include later Amazon-specific catalog-tag/byline cleanup.
- Current notebook source snapshot: commit `fde6f252b56068ab963f9f9d2c68ca62e73eabdf`; the original notebook was not run or edited.
- Exact model in both arms: `RandomForestClassifier(n_estimators=100, max_depth=None, class_weight=None, random_state=42)`; fixed threshold `0.5`. No model or threshold search was performed.
- The 16 features below are used in this order in both arms. `publisher_clean` remains an independent, shared feature; this is the current notebook feature set, not the missing V2 15-feature setup.

- `StringComparator(title_clean, jaro_winkler, tokenization=char, list_strategy=None)`
- `StringComparator(title_clean, levenshtein, tokenization=char, list_strategy=None)`
- `StringComparator(title, jaccard, tokenization=word, list_strategy=None)`
- `StringComparator(title_after_colon, jaro_winkler, tokenization=char, list_strategy=None)`
- `StringComparator(first_author, jaro_winkler, tokenization=char, list_strategy=None)`
- `StringComparator(authors_author, jaccard, tokenization=word, list_strategy=best_match)`
- `StringComparator(publisher_clean, jaccard, tokenization=word, list_strategy=None)`
- `StringComparator(publisher_norm, jaccard, tokenization=word, list_strategy=None)`
- `NumericComparator(year, absolute_difference, list_strategy=None)`
- `NumericComparator(page_count, relative_difference, list_strategy=None)`
- `StringComparator(format_clean, jaro_winkler, tokenization=char, list_strategy=None)`
- `StringComparator(language_clean, jaro_winkler, tokenization=char, list_strategy=None)`
- `BothPresent(year)`
- `BothPresent(page_count)`
- `BothPresent(publisher)`
- `BothPresent(format)`

The new split pooled the existing pair CSV rows, assigned whole connected components of record IDs by fixed-seed `GroupShuffleSplit`, and kept all IDs within a component in one split. The split manifest lists every pair ID and assignment. ID sets are disjoint across splits within each pair.

| Pair | Train pairs | Development pairs | Test pairs |
|---|---:|---:|---:|
| amazon_dbpedia | 791 | 169 | 178 |
| goodreads_dbpedia | 847 | 178 | 183 |

`build_gold_standard.py` documents weakly supervised positives from shared valid ISBNs, rule-selected negative categories, and manual exclusion of known wrong positives (lines 4–18, 148–205, 213–267). The labels do not have per-row external catalog citations or lookup dates. Treat these as the project's sampled reference labels, not independently verified population truth.
The pooled train/test pair-and-label triples exactly match `gold_standard/goodreads_dbpedia_all_with_type.csv` (1,208 pairs) and `gold_standard/amazon_dbpedia_all_with_type.csv` (1,138 pairs). A join to `gold_standard/manual_check_results.csv` found matching manual-review rows marked `correct (y/n)=y` for 72 of 183 Goodreads–DBpedia held-out pairs and 58 of 178 Amazon–DBpedia held-out pairs; the remaining 111 and 120 pairs have no matching review row. The manual-check file records no external catalog URL or lookup date, so these checks are not independent external verification. SHA-256 for these provenance evidence files: `manual_check_results.csv` `dbb2ee1f2809895ff88a52e9d49a41f6be4a75e4d03c91478e74b57ca6a2696c`; `goodreads_dbpedia_all_with_type.csv` `863712ef88684cdb68931ef2d04a2f8443a06058f02802adc070e62c0a0375a4`; `amazon_dbpedia_all_with_type.csv` `f355dc471634dd2bfc180aa1370e39abb2547b82549bdcf8883075be1848ecbf`.

## Reproducibility and integrity

Runtime: `3.12.16 | packaged by Anaconda, Inc. | (main, Oct 26 2026, 20:15:26) [Clang 20.1.8 ]`; interpreter `/Users/snezihoglu/Downloads/Books-Data-Integration/.venv-pydi/bin/python`; `uma-pydi 0.2.1`, NumPy `2.1.3`, pandas `2.3.3`, scikit-learn `1.9.1`, SciPy `1.16.3`, joblib `1.6.0`.

Input, notebook, and helper hashes frozen in `frozen_config.json`:

| File | SHA-256 |
|---|---|
| `data/amazon.xml` | `3d5fc49001e29e24206f21b9c411fb58c593f14fc33729eb2ebbf942c10339cf` |
| `data/dbpedia.xml` | `7b9b9f96185d647133af9b82896cb77373214cd4838a8acae95f8368eefe7c96` |
| `data/goodreads.xml` | `fdda1499efd27f84ffff5c433f103023dd1e8816a99986331e58a6dc971a8ea4` |
| `data/output/normalization_before_after/reproduced_20261127/identity_resolution/baseline_normalization.py` | `93ddae4f4521ee5d61a3886f692f5c683dab7415b95e13b53e5f5b78078de168` |
| `data/output/normalization_before_after/reproduced_20261127/identity_resolution/experiment_plan.md` | `1c5f93cb03deda0754c8ce8a9d7a07b95d9d53ad974c4d86b4af8185d32519ab` |
| `data/output/normalization_before_after/reproduced_20261127/identity_resolution/run_identity_resolution.py` | `d5bb446b94cdfcbca28d0af0f6e47d285655f347d71ebda8a7e795a32f1756be` |
| `gold_standard/amazon_dbpedia_test.csv` | `a0fc57bdf5d996da89bafc985d9609dc81fd926d9a2d71657c91a9f3340d84e2` |
| `gold_standard/amazon_dbpedia_train.csv` | `10d5c35d9a3d5b76dfbe30f75b43e97faa5ca59694e5f9d7a6fb0452c5585bfc` |
| `gold_standard/goodreads_dbpedia_test.csv` | `6653d7dd162ff24453f24fd23b95b52e47ea08a1e1af4cf6b8477036320297d4` |
| `gold_standard/goodreads_dbpedia_train.csv` | `c860e6fdaecb622ef31f0d1562bdc819091abf9bc6e2b74ce2a91d7a609cd77a` |
| `book_normalization.py` | `88e50a29325500ab0ffc074447fc8a172fe7263c0d25f279c45af6e6a25891d3` |
| `data/output/normalization_before_after/reproduced_20261127/identity_resolution/baseline_normalization.py` | `93ddae4f4521ee5d61a3886f692f5c683dab7415b95e13b53e5f5b78078de168` |
| `data/output/normalization_before_after/reproduced_20261127/identity_resolution/experiment_plan.md` | `1c5f93cb03deda0754c8ce8a9d7a07b95d9d53ad974c4d86b4af8185d32519ab` |
| `data/output/normalization_before_after/reproduced_20261127/identity_resolution/run_identity_resolution.py` | `d5bb446b94cdfcbca28d0af0f6e47d285655f347d71ebda8a7e795a32f1756be` |
| `identity_resolution.ipynb` | `bfbec8cfa29f74528832ab7623c2b2babd9f6a0d9e3bccfc5c525eaf037df310` |
| `publisher_normalization.py` | `524dbb9861947b8b55ffc39c1f24b9699b71554b3a390c4a757d9d6ffed02349` |

The run manifest records all **35** output artifact hashes (excluding the manifest and its checksum sidecar). An independent post-run check matched every recorded artifact hash, the manifest sidecar, and all frozen inputs/source hashes. Manifest SHA-256: `0bcc4d75a3b8e717576141798856c641a917b7c9d5d8a5867641f6418e67a940`. The model lock was written before the new held-out label values were read.

The preflight had previously read only aggregate TRUE/FALSE totals from the old train/test CSV files before the configuration was frozen. No per-pair held-out labels or evaluation scores were used to choose features, models, or thresholds. This exposure is disclosed; it means the experiment was not fully label-blind from the outset.

## Output locations

- Baseline models, candidate scores, all one-to-one predictions, and split metrics: `baseline/`
- Treatment equivalents: `treatment/`
- Split assignments: `split_manifest.csv`
- Frozen configuration and pre-test model lock: `frozen_config.json`, `model_and_test_lock.json`
- Paired metrics and changed test predictions: `comparison/test_metrics.csv`, `comparison/development_metrics.csv`, `comparison/changed_test_predictions.csv`
- Per-arm sampled test error details: `baseline/*_test_errors.csv`, `treatment/*_test_errors.csv`
- Complete run manifest and checksum: `run_manifest.json`, `run_manifest.sha256`
- Execution log: `run.log`

## Metric interpretation

The dataset-wide predicted correspondence counts (for example, 7,367 Baseline Goodreads–DBpedia pairs) are outputs over the full candidate graph; they are not the evaluation denominator. Test precision/recall/F1 and TP/FP/FN/TN use the pair-specific sampled test labels shown in the tables. The evaluator counts false positives only when a predicted pair is explicitly labeled FALSE. Predictions outside the labeled sample are not counted as errors and must not be read as confirmed matches. Candidate recall measures labeled positive pairs retained by blocking; reduction ratio measures candidate pairs avoided from the full Cartesian product.

The PyDI Jaccard comparator is unchanged; it can score two empty normalized publisher strings as a positive similarity. This can affect the publisher feature and is a limitation, not a normalization fix. The small test samples, weakly supervised labels, one split, and absent per-label citations limit the strength of conclusions. No population-wide accuracy claim is supported.

## Interpretation limits

The runs share the same component-disjoint split, 16 features, Random Forest parameters, 0.5 threshold, candidate-generation procedure, and greedy one-to-one procedure. The arms recompute their own candidates, so candidate recall and reduction ratio can differ. Metrics are pairwise metrics on the sampled labels, not population-wide accuracy. PyDI evaluator counts are limited to explicit labeled pairs; consult the run manifest for the full caveats.
