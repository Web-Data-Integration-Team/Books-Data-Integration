# GitHub commit change review: 19 November 2026

**Scope:** read-only review of the nine commits reachable from the fetched `origin/main` but not from local `main`, their file diffs, and the effective final tree. No project file, notebook, output, correspondence, mapping, or branch was changed. The only file added by this audit is this report.

## Executive summary

Local `main` is `29e56256736699faffee16d36f04f5d0676a497f`; fetched `origin/main` is `ae3193729fe8e3b1b85f1ad37f29400a56ba9da2`. The nine intervening commits are dated 19 November 2026. The latest commit, `ae31937`, explicitly reverts the prior changes and restores the tree of `29e5625`; the net `git diff 29e5625..origin/main` is empty.

The most consequential temporary state reduced raw DBpedia from 59,270 to 56,811 records, then later reduced translated DBpedia XML to the same count. IDs in the translation remained generated row numbers (`dbpedia_id_N`), so the reduced file reused IDs for different URIs. Correspondences and identity-resolution gold standards were not regenerated. A changed fusion-evaluation CSV also retained an old ID and had a visibly corrupted title. The data-fusion notebook and fused CSV were not updated by the DBpedia commits. These are material risks if anyone used the intermediate files, but the latest remote tree has restored the old source and mappings.

The team’s “duplicate removal” description is not supported as literal duplicate-row deletion: the old and intermediate raw XML each have unique URIs and zero exact duplicate full records. The updated extractor filters secondary/redirect resources; the new URI set is a subset of the old set with 2,459 URIs removed. The XSD was never changed. The mapping changes touched three `.mfd` files, and a new example target XML was added temporarily; `Amazon_Mapping.mfd` was not changed.

## 1. Existing title/publisher audit in practical terms

The existing `title_publisher_normalization_audit.md` is at the exact requested path and was read directly. In practical terms:

- **Before fusion:** the fusion notebook removes a parenthetical suffix at the end of a title, regardless of its meaning. It also removes a colon suffix only when it begins with a listed genre phrase, such as “: A Novel.” For example, `Crown of Midnight (Throne of Glass)` becomes `Crown of Midnight`, while `The Lost Fleet: Dauntless` stays intact. The notebook keeps the input title in `title_raw`, but votes/fuses using the cleaned `title` value.
- **Identity resolution is broader:** its title helper removes parenthetical and square-bracketed text anywhere, then truncates everything after the first colon or spaced hyphen. It also creates a separate “after colon” feature. These normalized values affect candidate blocking and match scoring, so the broad truncation can make unrelated installments or subtitles look more alike.
- **Evaluation truth is not normalized the same way:** the fusion gold values are loaded without the fusion `clean_title()` function. Strict scoring only trims and lowercases; tolerant scoring compares alphanumeric token sets, which still include words from parentheticals/subtitles. This asymmetry can affect title scores but does not show that any label is wrong.
- **Publisher cleanup is comparison-oriented:** identity resolution and fusion comparisons remove parentheticals and generic/legal terms. Real data uses parentheses for market/location (`Penguin Group (USA)`, `Warner Books (NY)`), parent/imprint information (`Owl Books (Henry Holt)`), and DBpedia type labels (`Doubleday (publisher)`). A blanket deletion can erase useful distinctions. The saved final publisher fuser selects a source value by trust, so it does not rewrite all publisher strings.
- **Recommended without approval:** preserve source title/publisher strings; use non-destructive case, Unicode, whitespace, and punctuation normalization for comparisons; remove only reviewed, explicit annotation labels; retain colon and parenthetical evidence unless a source-specific rule reliably identifies its role.
- **Requires a team decision:** whether the identity is a work or edition; which title suffixes are annotations versus identity-bearing content; whether to expose separate base title/subtitle/series fields; and how to normalize evaluation truth symmetrically. Publisher parentheses also need an allowlist decision.

## 2. Git state and commit inventory

| State | Value |
|---|---|
| Local branch / HEAD | `main` / `29e56256736699faffee16d36f04f5d0676a497f` |
| Fetched remote branch | `origin/main` / `ae3193729fe8e3b1b85f1ad37f29400a56ba9da2` |
| Ahead/behind | Local is 9 commits behind; no local commits ahead |
| Final tree comparison | No file differences between `29e5625` and `origin/main` |
| Existing working-tree items | Untracked audit reports and `edition_audit/`; preserved |

The commit order below is chronological. “Files changed” describes that commit’s direct file delta; the revert’s final effect is described separately. The 1,137 cache JSON paths are grouped rather than listed individually.

| Commit and time (+01:00) | Direct changes and purpose indicated by diff/message |
|---|---|
| `59a8daa` — Nov 19 14:27, “update dbpedia entries” | Modified `data/dbpedia_book_data.xml` and `dbpedia_books.py`; added 1,137 `data/.dbpedia_cache/*.json` files; modified `gold_standard/fusion/fusion_eval_filled.csv` and `latex/Abstract/wdi-abstract.tex`; added `hii.py`. The extractor added filters for `__` resources and redirects, retrieval caching, and data-cleaning logic. Raw DBpedia now had 56,811 records, but translated `data/dbpedia.xml` still had 59,270. The abstract briefly described 59,270 “after correcting 56,811 records,” which conflated the dataset size/correction. The fusion evaluation CSV changed one DBpedia title from `Sin (José novel)` to the apparent typo `Sin (José novPel)`. `hii.py` reads a machine-specific `C:\Users\safas\Downloads\archive(3)\books_1.Best_Books_Ever.csv` and prints its row count; it is not a project pipeline. |
| `06df9ac` — Nov 19 14:33, merge | Merge parents are `59a8daa` and `29e5625` (local baseline). It combines the two histories; it has no independent code change beyond the merged parent trees. At this snapshot the raw/translated DBpedia count mismatch remained. It did not alter correspondences or produce new fusion results. |
| `8e10943` — Nov 19 16:32, “upload updated sparql code” | Modified only `dbpedia_books.py`. It broadened trailing-bracket removal from selected title suffixes to any trailing parenthetical on titles, publishers, and genres; added genre-list cleanup/deduplication. This changes extracted field values and may make previously distinct values equal. |
| `bb6cdaf` — Nov 19 16:48, “remove values in brackets in title, publishe, genre” | Modified only raw `data/dbpedia_book_data.xml`. It strips trailing parenthetical text from selected title/publisher/genre values and removes visible malformed partial ISBN entries (for example, isolated `978`/`0` values). Record count remained 56,811. |
| `db2221c` — Nov 19 17:07, “upload correct dbpedia data” | Modified `data/dbpedia_book_data.xml` and `dbpedia_books.py`; raw count stayed 56,811. The script further changed author cleanup: strips author parentheticals, splits joined names, and drops values equal to cleaned book titles. The URI-based extraction filters and cleanup remain. |
| `34462f6` — Nov 19 17:29, “upload corrected mappings (removed bracket entries)” | Added `schema mapping/Clean_Authors.mfd`; modified `Goodreads_Mapping.mfd` and `DBPedia_Mapping.mfd`. Goodreads mapping began using `Clean_Authors`. DBpedia mapping’s auto-number/constant components were rearranged, but the target still emits sequential `dbpedia_id_` identifiers and the target fields remain the same. `Amazon_Mapping.mfd` was untouched. |
| `dd3dcea` — Nov 19 17:30, “upload target xml” | Added `schema mapping/target_neu(1).xml`, an example target XML with two `<book>` elements. **No target XSD was changed.** |
| `3ee48de` — Nov 19 17:32, “upload corrected dbpedia xml file” | Modified `data/dbpedia.xml`; translated count became 56,811 to match the raw XML. Its IDs are again dense sequential `dbpedia_id_1`…`dbpedia_id_56811`, not stable DBpedia URIs. This changes the entity represented by most existing numeric IDs. |
| `ae31937` — Nov 19 19:35, “Revert all commits after 29e5625” | Reverted the intermediate source/mapping changes and restored the exact `29e5625` tree. It modified raw/translated DBpedia, the extractor, fusion evaluation CSV, abstract, and mappings; deleted `hii.py`, `Clean_Authors.mfd`, and `target_neu(1).xml`; removed the 1,137 cache files. |

### Effective file inventory after the revert

The latest `origin/main` has no net changes relative to local `29e5625`. In particular:

- `data/dbpedia_book_data.xml`, `data/dbpedia.xml`, and `dbpedia_books.py` are back to the 59,270-record baseline.
- `DBPedia_Mapping.mfd` and `Goodreads_Mapping.mfd` are restored; `Clean_Authors.mfd` is absent as before. `Amazon_Mapping.mfd` never changed.
- `schema mapping/target_neu(1).xml` is absent; the XSD is unchanged throughout.
- `gold_standard/fusion/fusion_eval_filled.csv` is restored, including `Sin (José novel)`.
- `identity_resolution.ipynb`, `data_fusion.ipynb`, correspondence files, identity-resolution gold-standard files, and `data/output/data_fusion/fused_books.csv` have no net changes from the local baseline.
- Existing local untracked audit reports are not part of the GitHub revert and were left untouched.

## 3. DBpedia IDs, alignment, and experiment risk

### What changed in the intermediate files

| Snapshot | Raw DBpedia | Translated DBpedia | Interpretation |
|---|---:|---:|---|
| Local baseline / latest remote | 59,270 | 59,270 | Existing experiment input |
| After `59a8daa`, before `3ee48de` | 56,811 | 59,270 | Raw and translated files did not describe the same record set |
| After `3ee48de`, before revert | 56,811 | 56,811 | Counts align, but IDs shift because they are sequential row IDs |

`DBPedia_Mapping.mfd` creates the target ID by concatenating `dbpedia_id_` with MapForce `auto-number`. It does not put the raw DBpedia URI into the translated target. In the reduced snapshot, the 56,811 raw URIs are a subset of the 59,270 old URIs, with 2,459 old URIs absent. The first removed record occurs at old row 20. Thus only IDs 1–19 retain the same URI identity; IDs 20–56,811 now refer to different URIs than before, and old IDs 56,812–59,270 are absent. The new translated titles align row-for-row with the reduced raw file, but row alignment does not make these numeric IDs stable across snapshots.

This is not evidence of duplicate full-record rows being deduplicated. The old and reduced raw files have unique URIs and zero exact duplicate full records. The new extractor explicitly filters URI names containing `__` and redirect resources. Of the omitted old URIs, 1,669 contain `__`; the remaining omissions cannot be attributed individually from the saved XML alone. The repository supports “filtered resource set” more directly than “duplicate-row removal.”

### Consequences for downstream files

- **Identity correspondences:** `data/correspondences/*.csv` and pre-cleanup edge CSVs were not regenerated in the 19 November sequence. They use the old `dbpedia_id_N` meanings. If joined to the intermediate translated XML, most DBpedia endpoints would resolve to another URI, and 2,459 old IDs would not exist.
- **Identity gold standards:** the pairwise `gold_standard/*dbpedia*.csv` and `manual_check_results.csv` were not regenerated or rekeyed. They likewise retain old row IDs. The labels remain applicable to the old snapshot only unless a verified URI crosswalk is applied and labels are reviewed.
- **Fusion gold standard:** `gold_standard/fusion/fusion_eval_filled.csv` changed briefly but was not brought into alignment with the new ID space. A concrete example is `dbpedia_id_34703`: in the old translation it is `Sin (José novel)` and the row is paired with Goodreads `Dusk`; in the 56,811-row translation the same ID is `Stories of Your Life and Others`. The fusion-evaluation CSV temporarily kept the old `dbpedia_id_34703`/Goodreads membership while introducing the typo `Sin (José novPel)`. That version was reverted. It must not be used with the reduced translation.
- **Data-fusion implementation and output:** `data_fusion.ipynb` and `data/output/data_fusion/fused_books.csv` have no net change relative to the local baseline. The saved fused output was not regenerated for the 56,811-record source. The code could be reused only after loading the chosen source snapshot and rebuilding compatible correspondences/evaluation IDs.
- **Counts:** 151,748 input records and 137,313 fused rows describe the old 59,270-record DBpedia experiment. The latest remote tree restores that experiment. The intermediate reduced snapshot would have 149,289 source rows before matching (`52,478 + 40,000 + 56,811`), but no valid new fused-row count can be inferred from the old output.

## 4. Changes that survive versus changes reverted

| Topic | Latest remote state | Intermediate effect / risk |
|---|---|---|
| DBpedia raw and translated XML | Restored 59,270 / 59,270 | Temporarily 56,811 raw while translation stayed old; later both 56,811, with shifted IDs |
| Extraction filters and title/publisher/genre cleaning | Old extractor restored | Temporary URI filtering and broad trailing-parenthesis cleanup changed membership/values |
| Goodreads mapping / author cleaning | Baseline mapping restored; new UDF absent | Temporary Clean_Authors author transformation |
| DBpedia mapping | Baseline mapping restored | Component changes retained generated row IDs; did not add stable URI identity |
| Amazon mapping | Unchanged throughout | No impact found |
| XSD | Unchanged throughout | New sample XML was added, not a schema definition change |
| Correspondences and identity gold standards | Old baseline artifacts | Not regenerated for reduced/shifted IDs; unsafe with intermediate XML |
| Fusion gold standard | Baseline CSV restored | One brief malformed title edit; ID/member references stayed old |
| Fusion notebook and fused output | Baseline | Not regenerated for reduced DBpedia snapshot |
| Cache, helper, example target XML | Not present, as baseline | 1,137 cache files, machine-specific `hii.py`, `Clean_Authors.mfd`, and 2-book target XML were added then removed |

## 5. Recommended next steps

1. Treat the latest remote/local-baseline files and their 151,748 / 137,313 results as the current experiment, and label them with the source commit/snapshot.
2. Before adopting the 56,811-record snapshot, agree whether the extractor should exclude `__` and redirect resources and describe that as filtering unless duplicate entities are independently established.
3. If adopting it, include the DBpedia URI in translated records or create and validate a stable URI-to-ID crosswalk. Do not join old numeric IDs directly to the reduced XML.
4. Rebuild correspondence edges and revalidate identity gold standards against the chosen snapshot; preserve old versions as historical artifacts.
5. Rebuild the fusion evaluation set and fused output only after the identity links and gold IDs have been reconciled. Review the `dbpedia_id_34703` example and other old-ID cases in any candidate evaluation file.
6. Review the MapForce author-cleaning behavior and any extraction-side parenthetical removal against source examples before adopting it. Keep the XSD question separate: it did not change in this commit series.

## Evidence references

- Current and historical commit graph: `git log HEAD..origin/main`; commit IDs/timestamps are in sections 2 and 4.
- Raw/translations by tree: `data/dbpedia_book_data.xml` and `data/dbpedia.xml` at commits `29e5625`, `59a8daa`, `3ee48de`, and `ae31937`.
- Extraction and filters: `dbpedia_books.py` at `59a8daa`, `8e10943`, `db2221c`, and restored `ae31937`.
- Generated IDs and target mappings: `schema mapping/DBPedia_Mapping.mfd` at `29e5625` / `34462f6`; `Goodreads_Mapping.mfd`; added `Clean_Authors.mfd`; unchanged `Amazon_Mapping.mfd`.
- Temporarily changed target sample, not schema: `schema mapping/target_neu(1).xml` at `dd3dcea`; no commit changes `target_neu(1).xsd`.
- Gold-standard edit and ID example: `gold_standard/fusion/fusion_eval_filled.csv` at `29e5625`, `59a8daa`, and `ae31937`.
- Fusion implementation/output and unchanged correspondences: `data_fusion.ipynb`, `data/output/data_fusion/fused_books.csv`, `data/correspondences/`, and `gold_standard/`.
- Machine-specific helper and reverted abstract wording: `hii.py` and `latex/Abstract/wdi-abstract.tex` at `59a8daa`, restored/deleted by `ae31937`.
- Net tree check: `git diff 29e5625..origin/main` is empty.
