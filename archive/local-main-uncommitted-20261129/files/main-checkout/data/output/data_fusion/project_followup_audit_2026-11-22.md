# Books Data Integration follow-up audit — 2026-11-22

## Scope and safety

This audit records the current local checkout and saved artifacts. Project notebooks and scripts were not run. The only Python used was inline, read-only parsing of saved files. No existing files or outputs were modified, and no commits were made.

Initial local state: branch `main`, HEAD `29e56256736699faffee16d36f04f5d0676a497f`; recorded `origin/main` `ae3193729fe8e3b1b85f1ad37f29400a56ba9da2`; local branch reported nine commits behind. The working tree contained no tracked modifications. Existing untracked audit files and `data/output/identity_resolution/edition_audit/` were present and preserved.

The user-authorized `git fetch origin` was denied by the execution environment because it could not write `.git/FETCH_HEAD`. The elevated retry was rejected by automatic review, which identified an earlier read-only instruction in the conversation as prohibiting Git-state mutation. No remote-tracking ref was updated. Therefore, the remote review below is limited to the last locally recorded `origin/main`; it is **not a verification of GitHub's live state on 22 November**. No integration or branch operation was attempted.

## GitHub changes visible in the locally recorded history

The last locally recorded remote range `29e5625..ae31937` contains nine commits: `59a8daa`, `06df9ac`, `8e10943`, `bb6cdaf`, `db2221c`, `34462f6`, `dd3dcea`, `3ee48de`, and `ae31937`. The existing detailed commit-by-commit audit is `data/output/data_fusion/github_commit_change_review.md`.

At a high level, the intermediate commits changed DBpedia extraction/data, removed parenthetical text, changed Goodreads/DBpedia mappings, and briefly changed translated DBpedia and a fusion-evaluation CSV. The final recorded commit `ae31937` is titled “Revert all commits after 29e5625”; the prior audit reports its tree is identical to `29e5625`. In that recorded baseline, DBpedia remains 59,270 records and the old correspondence/gold-standard/fusion artifacts remain aligned to the old row-number IDs. The live remote might have changed since this fetch; it could not be checked here. Do not integrate from this report alone.

## Gold-standard and review-file reconciliation

### Current generated artifacts

The saved `*_all_with_type.csv` files contain 3,536 generated pairs:

| Pair | Generated pairs | Random match | Corner-case match | Corner-case non-match | Random non-match (same author) |
|---|---:|---:|---:|---:|---:|
| Goodreads–Amazon | 1,190 | 300 | 65 | 375 | 450 |
| Goodreads–DBpedia | 1,208 | 245 | 142 | 371 | 450 |
| Amazon–DBpedia | 1,138 | 258 | 59 | 371 | 450 |
| **Total** | **3,536** | **803** | **266** | **1,117** | **1,350** |

The code that constructs these classes is `build_gold_standard.py`, especially lines 4–19 and 146–200. Positive classes are generated from shared normalized ISBN-13 values; one hard-negative class uses same normalized title/first-author surname and no shared ISBN. The saved `*_train.csv` and `*_test.csv` files are splits of those generated labels, not wholly hand-authored pair lists.

### Recorded manual decisions and exclusions

`gold_standard/manual_check_results.csv` contains 1,428 unique pair decisions: 1,181 marked `y` and 247 marked `n` in `correct (y/n)`. The column indicates whether the generated `label` was considered correct; it is not itself the corrected match label. In those rows, the generated label is `True` for 873 y decisions and 239 n decisions; it is `False` for 308 y decisions and 8 n decisions.

Cross-checking those pairs against the current three `*_all_with_type.csv` files gives:

- **959** review rows overlap current generated pairs, and all 959 are marked `y`.
- **469** review rows are not in the current generated pair files: 222 are marked `y`, 247 are marked `n`.
- All **247** manual `n` decisions are in `excluded_pairs.csv`; two additional excluded pairs have no corresponding row in `manual_check_results.csv`, giving 249 exclusions total.
- Current `*_check.csv` files have 3,536 rows total: 959 are marked `y` and 2,577 are blank. None are marked `n`.
- The notebook’s “539 pairs checked by hand” statement (`identity_resolution.ipynb`, cell 5) is not supported by these saved counts and is not reconciled by the files.

This resolves the arithmetic but not the history or human-review provenance of the 469 manual-only pairs. The files do not record which generation created them or assign them to current train/validation/test splits. The 247 rejected generated labels are excluded rather than represented as explicit corrected negatives in the current gold-standard CSVs. Two exclusions have written reasons but no matching manual-result row.

The source code and saved classes therefore support describing the current gold standard as **algorithmically sampled from ISBN-derived rules, with partial review evidence**, not as fully manually verified. The current artifacts contain 2,577 generated pairs without a recorded y/n review outcome.

## Goodreads duplicate-payload investigation

The current raw Goodreads CSV has 52,478 rows but only 52,424 distinct `bookId` strings: 54 IDs occur twice. `bookId` is therefore not unique in this source snapshot. The translated XML assigns separate sequential IDs to rows and does not preserve `bookId` as a field.

The 50 duplicate payload pairs previously identified in `data/goodreads.xml` were cross-checked to their raw CSV rows using the MapForce sequential row convention, with title comparison as a cross-check. All 100 raw titles align with their translated titles. For each of those 50 pairs:

- the two raw rows have the same `bookId`;
- every raw CSV field is identical across the pair;
- the two translated XML records are identical across every mapped child field, apart from their generated record IDs;
- the raw ISBN string is identical within the pair.

These 50 pairs are confirmed repeated source rows in the current CSV, not evidence of two distinct editions. This does not independently establish a real-world edition identity; duplicated ISBN fields can themselves be erroneous, and the source record is repeated verbatim.

Four other repeated `bookId` pairs are not exact full-row duplicates: each differs only in the `price` field. Their repeated titles, authors, publisher, dates, formats, page counts, language, and ISBN values agree; the prices differ. The differences are consistent with duplicate/changed price observations and do not establish distinct editions. Keep all rows unless a separately documented data-cleaning decision is approved.

The correspondence check found that 14 of the 100 records in the 50 exact-duplicate pairs appear as endpoints in the saved correspondence graph; four duplicate pairs have both members linked, six have one linked member, and 40 have neither linked. None of the 50 duplicate pairs are in the same connected component in either the saved pre-cleanup or post-cleanup correspondence graph. No removed cleanup edge is incident to these 100 exact-duplicate records. Thus these pairs did not trigger the saved same-source cluster cleanup. Other source-duplicate effects remain possible.

## One-to-one matching and cleanup

`identity_resolution.ipynb`, cells 34–35, uses greedy one-to-one matching within source pairs. `cluster_cleanup.py`, function `enforce_one_per_source()` (lines 35–63), sorts cross-pair edges by score and rejects an edge that would put two records from one source into one connected component. It is a deterministic shape constraint, not proof that source records are unique or the links are correct.

The notebook cites low within-source shared-ISBN rates as evidence that the datasets are nearly duplicate-free. The direct Goodreads duplicate findings above show the ISBN-rate argument is insufficient to establish a duplicate-free source. They do not prove all the duplicate records should be matched together. No reproducible algorithm bug was identified, so the matching/cleanup algorithm is left unchanged pending team review.

## Fusion evaluation verification

`data_fusion.ipynb`, cells 17–21, 24–26, 33–36, and 39, agrees with the saved evaluation files:

- 90 candidate rows are present across the two filled evaluation batches; the XML builder retains 59 with at least four non-null truth attributes.
- `fusion_evaluation_set.xml` has 59 unique IDs; each record has four or five evaluated attributes. The data is divided into 29 development and 30 test entities.
- The test partition has 149 non-null attribute values.
- The cell 35 baseline/final table compares both strategies on the same 30 test entities and 149 values using the same local `attribute_accuracy()` implementation and tolerances. Baseline is 0.597 strict / 0.718 tolerant; final is 0.691 strict / 0.765 tolerant.
- The separate PyDI baseline evaluation in cell 26 is on the development partition (100/142 values; 0.704). It must not be compared directly with the cell 35 final test score.
- The cell 35 final PyDI evaluator reports 114/149 = 0.7651 on test. This agrees with the custom tolerant comparison’s 0.765 after rounding. The strict score is from the custom comparison.

The current code and saved outputs are arithmetically consistent, but this audit did not rerun them. The set is small and purposively chosen from conflicting matched groups. `fusion_eval_filled*.csv` has no per-value external catalog citations or lookup dates, so the repository cannot prove external verification for every truth value or representativeness of the sample.

## Validation-set size and safe expansion

Saved validation sizes are 209 (Goodreads–Amazon), 212 (Goodreads–DBpedia), and 199 (Amazon–DBpedia), from `identity_resolution.ipynb`, cell 6. The supplied course summary asks for over 300 pairs or at least 1% per split, but original course materials were not available for independent confirmation.

The 469 manual-only decisions are not a safe automatic expansion set. The 247 `n` rows indicate the builder’s label was rejected and are excluded; they need a corrected target label, not blind re-inclusion. The other 222 `y` rows are not assigned to a current split or generation and their history is undocumented. Twenty-four of the 469 manual-only pairs share at least one endpoint with a current test pair in the same dataset-pair task. The remaining 445 avoid those test endpoints, but have not been reconciled to the current sampling procedure or label provenance. No examples were moved and no files were changed.

## Pending implementation and rerun

The current local notebook still removes trailing parenthetical title text in `data_fusion.ipynb`, cells 4 and 6, before fusion. It registers `series` in `OTHER_ATTRS` in cell 34. The agreed local change would be to pass the trimmed original title to the title fuser while retaining a separate matching-only normalization where needed, and to drop `series` from the in-memory fusion inputs before fusion. Raw source datasets and MapForce translation mappings should remain unchanged; series removal is for the fused output, not source data.

These code edits and reruns were **not performed** because the request requires review of current GitHub changes first, but the authorized fetch could not be completed under the environment’s Git-metadata restriction and the elevated fetch was rejected by automatic review. Do not overwrite the current fused output or run a potentially stale notebook against the local baseline until the live remote state can be checked. No reports, abstracts, notebook, mappings, source data, labels, or outputs were modified by this audit.

## Evidence files

- Git range and prior detailed history: `data/output/data_fusion/github_commit_change_review.md`; local `git log` and recorded refs.
- Gold-standard generator and row alignment: `build_gold_standard.py`; `identity_resolution.ipynb`, cells 5–6 and 34–45.
- Gold-standard records: `gold_standard/*_all_with_type.csv`, `*_check.csv`, `*_train.csv`, `*_test.csv`, `manual_check_results.csv`, and `excluded_pairs.csv`.
- Goodreads rows and translation: `data/books_1.Best_Books_Ever.csv`, `data/goodreads.xml`, `schema mapping/Goodreads_Mapping.mfd`.
- Matching cleanup: `cluster_cleanup.py`; `data/correspondences/before_cluster_cleanup/*.csv`; `data/correspondences/*.csv`.
- Fusion evaluation and selected strategy: `data_fusion.ipynb`, cells 17–21, 24–26, 33–36, and 39; `gold_standard/fusion/fusion_eval_filled*.csv`, `fusion_eval_filled_all.csv`, `fusion_evaluation_set.xml`; `data/output/data_fusion/fused_books.csv`.
