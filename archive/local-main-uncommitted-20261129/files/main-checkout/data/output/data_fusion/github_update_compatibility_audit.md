# GitHub update and experimental-artifact compatibility audit

**Audit scope:** read-only comparison of local `main`, fetched `origin/main`, the 19 November 2026 remote commit sequence, its intermediate DBpedia snapshot, and existing experiment artifacts. No branch update, merge, rebase, project-file overwrite, or pipeline rerun was performed.

## Executive conclusion

At audit time, local `main` was `29e56256736699faffee16d36f04f5d0676a497f`, dated 18 November 2026. Fetching `origin/main` exposed nine commits dated 19 November; local `main` is now **9 commits behind** the fetched remote ref. The newest remote commit, `ae3193729fe8e3b1b85f1ad37f29400a56ba9da2` (“Revert all commits after 29e5625”, 19 November 19:35 +01:00), restores the exact tree at local `29e5625`. `git diff 29e5625..origin/main` is empty. Thus the reported changes were present in intermediate commits, but **they are not in the latest remote tree**. Local source files still contain the 59,270-record DBpedia snapshot, and current experiment artifacts are still aligned to that snapshot.

In an intermediate update, raw and translated DBpedia were reduced from 59,270 to **56,811**. The reduction was not a removal of duplicate XML records: the old and intermediate raw files both have unique URIs and zero exact duplicate full records. The intermediate extractor added filters for secondary `__` resources and redirect resources. The retained intermediate URI set is exactly a subset of the old URI set; 2,459 distinct URIs were removed. The raw source list is ordered, and the mapping assigns sequential `dbpedia_id_N` identifiers. In the intermediate translated file, only the first **19** numeric IDs still identify the same URI as before; **56,792** IDs within the new range identify different URIs, and **2,459** old IDs (`56812`–`59270`) are absent. Existing correspondences/gold labels therefore cannot safely be joined to that intermediate XML by ID.

The current remote tree has reverted that intermediate snapshot, so the old baseline remains the correct one for the current checked-in fusion artifact: 151,748 inputs and 137,313 fused rows. Those are experiment counts, not verified counts of distinct real-world books. The reported same-source analysis numbers (968 pairs; 7, 282, 679 categories) were not found documented in the checked-in repository/history inspected here. They remain unverified team claims.

## 1. Local and remote Git state

| Item | Verified value |
|---|---|
| Local branch | `main` |
| Local HEAD before fetch | `29e56256736699faffee16d36f04f5d0676a497f`, 2026-11-18 15:44:42 +01:00 |
| Fetched `origin/main` | `ae3193729fe8e3b1b85f1ad37f29400a56ba9da2`, 2026-11-19 19:35:34 +01:00 |
| Tracking status | Local `main` is 9 commits behind `origin/main`; no ahead commits |
| Final tree comparison | `git diff 29e5625..origin/main` is empty; same tree content |
| Working tree | No tracked modifications; pre-existing untracked audit reports remain (see final status) |

The fetched remote sequence, newest first:

| Commit | Timestamp (+01:00) | Subject | Relevant paths changed in that commit |
|---|---|---|---|
| `ae31937` | Nov 19 19:35 | Revert all commits after 29e5625 | Reverts DBpedia raw/translated data, extractor, fusion evaluation CSV, abstract, mappings, target XML, helper; removes 1,137 cache JSON files |
| `3ee48de` | Nov 19 17:32 | upload corrected dbpedia xml file | `data/dbpedia.xml` |
| `dd3dcea` | Nov 19 17:30 | upload target xml | `schema mapping/target_neu(1).xml` |
| `34462f6` | Nov 19 17:29 | upload corrected mappings (removed bracket entries) | `schema mapping/Clean_Authors.mfd`, `DBPedia_Mapping.mfd`, `Goodreads_Mapping.mfd` |
| `db2221c` | Nov 19 17:07 | upload correct dbpedia data | `data/dbpedia_book_data.xml`, `dbpedia_books.py` |
| `bb6cdaf` | Nov 19 16:48 | remove values in brackets in title, publishe, genre | `data/dbpedia_book_data.xml` |
| `8e10943` | Nov 19 16:32 | upload updated sparql code | `dbpedia_books.py` |
| `06df9ac` | Nov 19 14:33 | Merge branch 'main'… | merge commit; no independent file change listed |
| `59a8daa` | Nov 19 14:27 | update dbpedia entries | DBpedia raw XML, `dbpedia_books.py`, `gold_standard/fusion/fusion_eval_filled.csv`, `hii.py`, `latex/Abstract/wdi-abstract.tex`, plus 1,137 `data/.dbpedia_cache/*.json` files |

The final revert touches the intermediate files, but its resulting tree is identical to `29e5625`. `Amazon_Mapping.mfd`, `identity_resolution.ipynb`, `data_fusion.ipynb`, the identity-resolution gold-standard CSVs, and the correspondence CSVs have no net change in the sequence. The mapping update touched three `.mfd` files, not two; the target document changed was `target_neu(1).xml`, not the XSD.

## 2. DBpedia snapshot and ID findings

### Counts and entity overlap

Read-only parsing of Git tree snapshots found:

| Snapshot | Raw `data/dbpedia_book_data.xml` | Translated `data/dbpedia.xml` | Raw URI check |
|---|---:|---:|---|
| Local baseline / latest remote tree (`29e5625` / `ae31937`) | 59,270 | 59,270 | 59,270 nonmissing unique URIs |
| Intermediate update (`db2221c` raw / `3ee48de` translated) | 56,811 | 56,811 | 56,811 nonmissing unique URIs |

The intermediate raw URI set contains no additions relative to the baseline and omits 2,459 baseline URIs. All retained URIs preserve their original relative ordering. Of the 2,459 removed URIs, 1,669 contain `__`; the remaining 790 cannot be assigned to a particular filter from the XML alone. The intermediate `dbpedia_books.py` adds both a `__` URI filter and `FILTER NOT EXISTS` for redirects. This supports a filtered-resource explanation, not a claim that duplicate XML rows were deduplicated. Both snapshots contain zero exact duplicate full records.

The repeated-title count changed after bracket cleanup: the baseline raw snapshot has 13 repeated-title extra rows; the intermediate has 1,735. This is compatible with distinct records becoming textually equal after trailing parenthetical descriptors were stripped; it is not evidence those records are duplicates.

### How DBpedia IDs are generated

`schema mapping/DBPedia_Mapping.mfd` uses an `auto-number` component, concatenated with the constant `dbpedia_id_`, to populate the target `book/@id`. These are **row-order IDs**, not stable DBpedia entity identifiers. The raw source has stable URI values, but the translated target XML does not carry those URIs. In both snapshots, translated IDs are dense `dbpedia_id_1` through `dbpedia_id_N`; in the intermediate translation, all 56,811 row titles match the corresponding raw titles by position. That validates the observed serialization order for those snapshots but does not make the numeric ID stable across a changed row set.

The reduced data is a subsequence of the old URI order. A removed row occurs at old position 20 (`"Mr. Rowl"`); consequently IDs 1–19 retain their old URI identity, IDs 20–56,811 now refer to a different URI than before, and old IDs 56,812–59,270 do not exist in the reduced file. This is the demonstrated meaning shift, not merely a theoretical risk.

## 3. Code, mappings, and reported same-source analysis

- **Mapping edits in the intermediate history:** `DBPedia_Mapping.mfd` changed and still uses auto-number plus `dbpedia_id_`; the changed mapping therefore did not convert IDs into stable URI-based identifiers. `Goodreads_Mapping.mfd` and `Clean_Authors.mfd` also changed. `Amazon_Mapping.mfd` did not. The output template `target_neu(1).xml` changed; `target_neu(1).xsd` did not.
- **Extraction/title cleanup:** the intermediate `dbpedia_books.py` adds filters for `__` resources and redirects, priority selection for list properties, and strips trailing parenthetical qualifiers from titles, publishers, and genres. The intermediate raw XML consequently has title/publisher/genre value changes in addition to dropped records.
- **Matching title normalization:** `identity_resolution.ipynb`, `build_gold_standard.py`, correspondence-generation logic, and `data_fusion.ipynb` were not modified in the 19 November sequence. Thus no tracked change to the identity matching title-normalization algorithm was found. The **input DBpedia title strings did change** in the intermediate data, which can change blocking/features even if the matching code is unchanged.
- **Reported same-source categories:** the exact figures 968 pairs, 7 same-ISBN pairs, 282 different-edition pairs, and 679 different-book pairs were not found in project reports, saved outputs, or the inspected Git commits. They sum arithmetically to 968, but that does not verify the analysis or its definitions. The current identity notebook has a separate saved cleanup discussion reporting 665 of 12,233 clusters with same-source collisions before cleanup; that is a different statistic and must not be substituted for the reported pair analysis. Intermediate `hii.py` only reads a machine-specific Goodreads CSV and prints its row count; it does not implement or document the claimed classification.

## 4. Artifact compatibility

“Current tree” below means the **latest fetched `origin/main`**, whose files have reverted to the old snapshot. “Intermediate reduced snapshot” means `3ee48de` / `db2221c`, useful for auditing what the team temporarily uploaded.

| Artifact | Current-tree compatibility | Compatibility with intermediate 56,811-row XML | Evidence / consequence |
|---|---|---|---|
| `data/correspondences/*.csv` and `before_cluster_cleanup/*.csv` | Compatible with the current 59,270 baseline | **Requires regeneration or explicit stable-URI rekeying** | Edges use `dbpedia_id_N`. In current post-cleanup Amazon–DBpedia edges, 3,392 of 3,558 distinct DBpedia IDs are shifted and 162 are absent; Goodreads–DBpedia: 7,305 of 7,639 shifted and 330 absent. Pre-cleanup files show the same issue. |
| `gold_standard/*dbpedia*.csv`, `manual_check_results.csv` | Compatible with the current baseline | **Requires regeneration/rekeying and label revalidation** | These files reference old row IDs. Across the Amazon–DBpedia all/check set, 922 of 963 distinct DBpedia IDs shift and 39 are absent; Goodreads–DBpedia: 1,135 of 1,180 shift and 45 are absent. |
| `gold_standard/fusion/*` including `fusion_evaluation_set.xml` | Compatible with current baseline | **Requires regeneration/rekeying and review** | Evaluation IDs include old DBpedia row IDs. The transient commit `59a8daa` also changed `fusion_eval_filled.csv`, but the final revert restored the baseline version. |
| `identity_resolution.ipynb` source code | Reusable as code with either input snapshot | **Saved results require regeneration** | Notebook code loads `data/*.xml`; stored correspondences and reported experiment results are tied to the old row IDs/input contents. Matching code was not changed remotely. |
| `data/output/identity_resolution/*` (tracked results) | Compatible with current baseline | **Requires regeneration for the reduced snapshot** | Saved comparisons/results and row IDs were produced from the old XML. |
| Local `data/output/identity_resolution/edition_audit/*` reports and CSVs | Compatible with the local/current old baseline | **Old-snapshot review material only; re-audit needed** | These are pre-existing untracked local audit files, not part of fetched `origin/main`. They include old IDs and source evidence. They have been preserved. |
| `data_fusion.ipynb` source code | Reusable as code after supplying matching inputs/correspondences | **Saved outputs require regeneration** | Notebook code itself has no net change. It consumes data XML and correspondences; old edges cannot be fed against shifted IDs. |
| `data/output/data_fusion/fused_books.csv` | Compatible with current baseline | **Not compatible; rerun fusion after rebuilding links** | It contains old DBpedia IDs. Of its 59,270 distinct DBpedia IDs, 56,792 now shift and 2,459 are absent in the reduced ID space. |
| `data/output/data_fusion/final_output_contract_audit.md` and local `dataset_count_reconciliation.md` | Findings refer to current old fused output/snapshot | **Numeric and schema findings need re-audit** | Counts, missingness, types, and IDs are based on the old 59,270 / 137,313 experiment. |

The local edition-audit directory and prior audit reports remain untracked and untouched; their conclusions must be read as audits of the old experiment only. Do not discard them or silently relabel their IDs.

## 5. Baseline validity and next experiment

For the **current latest remote tree**, the baseline remains valid as an account of the existing saved experiment:

- Goodreads 52,478 + Amazon 40,000 + DBpedia 59,270 = **151,748 input records**.
- `fused_books.csv` contains **137,313 rows**; its provenance accounts for 14,435 excess source memberships.
- The exact tree at `origin/main` matches the local `29e5625` tree, so these numbers remain associated with the latest remote snapshot after the revert.

They are not counts of manually verified real-world books. If the team chooses to resume the intermediate filtered 56,811-record DBpedia snapshot as a new experiment, the input sum would be 52,478 + 40,000 + 56,811 = **149,289**, but the fused-row count cannot be inferred from the old result. Recommended sequence:

1. Preserve the current baseline and label its source commit/snapshot.
2. Choose and document the desired DBpedia extraction/filtering and title-cleaning policy; verify that “duplicate removal” is an accurate description of the filter.
3. Add a stable DBpedia URI to translated records or produce a verified URI-to-generated-ID crosswalk before joining anything by ID.
4. Regenerate DBpedia translated XML using the chosen mapping; verify counts, URI coverage, record ordering, and value changes.
5. Regenerate identity correspondences and post-cleanup clusters against the new source, then relabel/rebuild gold standards using stable source IDs and re-evaluate.
6. Rerun fusion and its evaluation only after correspondence/gold-standard compatibility is established; regenerate all count, conflict, and schema audits from that new output.
7. Document the same-source analysis method and outputs, with the exact pair/cluster definitions and evidence, before citing the 968/7/282/679 figures.

## Evidence references

- Git state and history: local `29e5625`; fetched `origin/main` at `ae31937`; commits dated 2026-11-19 listed above.
- Baseline and intermediate raw XML: `data/dbpedia_book_data.xml` at `29e5625`, `db2221c`, and `ae31937`.
- Baseline and intermediate translated XML: `data/dbpedia.xml` at `29e5625`, `3ee48de`, and `ae31937`.
- ID creation: `schema mapping/DBPedia_Mapping.mfd`, `auto-number` component, `dbpedia_id_` constant and concat path; generated IDs appear as target `book/@id`.
- Intermediate filters and title cleanup: `dbpedia_books.py` at `db2221c` / `59a8daa`, compared with current `29e5625`.
- Intermediate mapping changes: commits `34462f6` and `dd3dcea`; final revert `ae31937`.
- Matching title cleaning and inputs: `identity_resolution.ipynb` (cell 2 setup and title cleaning cells), `build_gold_standard.py`; unchanged in the 19 November commit sequence.
- Correspondences: `data/correspondences/*.csv`; gold standards: `gold_standard/*dbpedia*.csv`, `gold_standard/fusion/*`.
- Fusion inputs/outputs and accounting: `data_fusion.ipynb`, cells 2, 6, 39; `data/output/data_fusion/fused_books.csv`.
- Saved identity outputs: `data/output/identity_resolution/`; local edition audit: `data/output/identity_resolution/edition_audit/`.
