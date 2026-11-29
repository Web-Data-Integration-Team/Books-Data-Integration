# GitHub update review — 23 November 2026

## Executive summary

The fetched `origin/main` is `2b1f86b2ca7074ab53c0ca1a08d863b3456ea835`; local `main` remains at `29e56256736699faffee16d36f04f5d0676a497f`, 16 commits behind and with no local commits ahead. The fetch updated only Git's remote-tracking information. No remote commit has been integrated.

The remote history has two relevant phases. The nine commits ending in `ae31937` were reviewed in detail in [`github_commit_change_review.md`](github_commit_change_review.md); `ae31937` reverted those changes so the resulting tree matched local `29e5625`. Seven subsequent commits now change DBpedia inputs and row-number IDs, translated XML mappings, identity-resolution code/correspondences/metrics, and the fusion notebook. These new changes survive in the fetched remote tree. They do **not** update the saved fused dataset or fusion evaluation files. Existing local experiment artifacts should therefore remain paired with the local 59,270-row DBpedia baseline unless the team explicitly adopts the remote snapshot and regenerates/revalidates dependent artifacts.

The team's already-approved local fusion decisions were applied only to `data_fusion.ipynb`: `series` is excluded from the in-memory fusion inputs and strategy, and original title text (including parenthetical text) is retained as the fused title. The identity-resolution notebook, raw/translated source files, mappings, schemas, labels, and saved outputs were not changed. The fusion notebook could not be executed because `PyDI` is not installed in the available Python environment; no replacement outputs were generated.

## Git state and safeguards

| Item | Verified state |
|---|---|
| Local branch / HEAD | `main` / `29e56256736699faffee16d36f04f5d0676a497f` |
| Fetched remote | `origin/main` / `2b1f86b2ca7074ab53c0ca1a08d863b3456ea835` |
| Divergence | Local is 16 commits behind; no local commits ahead |
| Integration | None: no pull, merge, rebase, checkout, reset, cherry-pick, or force operation |
| Pre-existing untracked audit files | Preserved; see final `git status --short` |

## Commit-by-commit review

The first nine commits and their reverted intermediate states are documented in [`github_commit_change_review.md`](github_commit_change_review.md). The last commit of that group, `ae31937` (“Revert all commits after 29e5625”), restored its tree to the local baseline. The seven later commits are:

| Commit | Change and purpose visible in the diff | Effect in latest remote tree |
|---|---|---|
| `d19041a` (22 Nov 13:51) | `data_fusion.ipynb`, cell 4: added a DBpedia title pattern for doubled-space infobox strings ending in a numeric suffix; keeps the first title segment, then applies its existing trailing-parenthetical/genre cleanup. | Survives. It addresses malformed concatenated DBpedia title text, but also continues stripping trailing parentheticals from the value used for fusion. |
| `561b494` (22 Nov 17:37) | `identity_resolution.ipynb`, cells 4 and 10: adds DBpedia title truncation for the same pattern and a `normalize_publisher()` helper; uses normalized publisher similarity. Regenerates pair correspondences and saved identity-resolution metrics/model outputs; adds `*_rule.csv` correspondence files and a cleaned-cluster size distribution. | Survives in source and saved artifacts. Existing gold-standard files were not changed in this commit range. |
| `db6ca4e` (22 Nov 17:58) | `identity_resolution.ipynb`, cell 10: adds `publisher_clean` back alongside `publisher_norm` as a comparator. The notebook was substantially re-executed/re-saved. | Both publisher features are present in the latest remote notebook. |
| `4050c5b` (22 Nov 19:51) | Adds top-level `amazon.xml` (749,971 lines); updates `data/amazon.xml`. Commit message says ISBN and empty-list handling. | Survives. The translated Amazon record count and sequential IDs remain 40,000. |
| `fe44afb` (22 Nov 19:55) | Reworks Amazon, DBpedia, and Goodreads MapForce mappings; adds `schema mapping/Clean_ISBN_UDF.mfd`. The mapping diffs add ISBN output and alter empty-list handling. | Survives. No target XSD file is changed in this commit range, so the new mapping field is not accompanied by a changed target schema here. |
| `b20166b` (22 Nov 20:09) | Replaces much of the Goodreads MapForce mapping with the corrected mapping. | Survives; Goodreads mapping continues to produce sequential generated IDs. |
| `2b1f86b` (23 Nov 00:44) | Updates translated `data/amazon.xml`, `data/dbpedia.xml`, and `data/goodreads.xml`; commit message says ISBN was added to all three. | Survives. New XML contains ISBN values and changed DBpedia record membership/order. |

The last seven commits collectively modify/add: `amazon.xml`; three translated XML files; three cleaned pairwise correspondence CSVs; three added rule correspondence CSVs; identity-resolution saved blocking/cluster/model/test metrics; both identity and fusion notebooks; the three MapForce mappings; and `Clean_ISBN_UDF.mfd`. They do not modify the target XSD, identity gold-standard CSVs, fusion gold-standard files, `data/output/data_fusion/fused_books.csv`, or the saved fusion evaluation results.

## DBpedia IDs and artifact compatibility

### Verified dataset comparison

The local `data/dbpedia.xml` contains 59,270 records with sequential IDs `dbpedia_id_1` through `dbpedia_id_59270`. The fetched `origin/main:data/dbpedia.xml` contains 56,811 records with sequential IDs `dbpedia_id_1` through `dbpedia_id_56811`. In both versions the translated ID is generated from record order; the URI is not retained as the target record ID.

Comparing the local file with the remote blob in memory (without checking out remote files) shows:

- The first positional record difference is at row 9.
- Only 18 of the first 56,811 same-numbered IDs have identical core mapped payloads across the two snapshots.
- There are 33,611 common core payload occurrences when records are compared without relying on their row IDs, demonstrating substantial reordering/filtering as well as additions to the ISBN field.
- Thus `dbpedia_id_N` cannot be treated as a stable DBpedia entity identifier across these snapshots. Matching by row number would frequently attach a saved edge or label to another title/resource.

The fetched remote correspondence CSVs and identity-resolution metrics were regenerated alongside the changed XML/matching features. The local correspondences and local identity outputs still belong to the old 59,270-row tree. Conversely, the remote diff does not change `gold_standard/*dbpedia*.csv`, fusion evaluation files, or the fused output, so those files have not been shown to be re-keyed or revalidated for the 56,811-row snapshot. Remote saved metrics should be checked against the unchanged gold-standard endpoints before being reported as a valid evaluation of the changed XML.

### Compatibility table

| Artifact in local checkout | Compatibility with local baseline | Compatibility with fetched remote DBpedia snapshot |
|---|---|---|
| Local `data/dbpedia.xml` and local identity correspondences | Compatible as the existing experiment snapshot | Not compatible by numeric ID without a URI crosswalk and revalidation |
| Local identity gold standards / manual reviews | Bound to their saved endpoint IDs and historical snapshot | Not demonstrated compatible; remote files were not regenerated in the fetched range |
| Fetched remote correspondences and saved identity metrics | Not for the local baseline; they were regenerated for changed identity code/source snapshot | Intended for the new experiment, but gold-standard linkage still needs auditing |
| Local `data/output/data_fusion/fused_books.csv` (137,313 rows) | Preserves the old local experiment | Not a result for remote XML/correspondences; no updated fused output is in the remote diff |
| Fusion evaluation files/results | Existing local experiment only | Not shown to be regenerated or re-keyed for the new DBpedia IDs |
| Edition-audit CSVs/reports | Based on local saved identity artifacts | Must not be applied to remote row IDs as if they were stable |

The prior `151,748` input and `137,313` fused-row counts still describe the **local/old experiment** (`52,478 + 40,000 + 59,270 = 151,748`). Substituting the remote 56,811-row DBpedia file would give 149,289 source rows before matching; there is no verified corresponding fused-row count in the remote tree.

## Mapping and schema notes

The latest mapping files use MapForce 2027 and include ISBN mapping/UDF changes. DBpedia mapping now includes an ISBN target field and continues to generate `dbpedia_id_` plus an auto-number. Amazon and Goodreads mappings were also revised, including list handling. The diff does not change `schema mapping/target_neu(1).xsd`; compatibility of the new mapped XML with the repository's target XSD is therefore not established by these commits. The new top-level `amazon.xml` is separate from the translated `data/amazon.xml` path used by the local fusion notebook; its role should be confirmed before using it as a project input.

## Relationship to local authorized changes

Only [`data_fusion.ipynb`](../../data_fusion.ipynb) has been modified locally for the agreed series/title decisions. Its loader keeps `title_raw`, uses the trimmed original title as the fusion value, and drops `series` from each in-memory input frame; the final strategy no longer registers a `series` fuser. Cached downstream notebook outputs were cleared so old displays do not falsely appear to reflect the revised source. No raw source fields were deleted. Identity-resolution normalization remains unchanged.

Execution was attempted only as an environment availability check: importing `PyDI` fails with `ModuleNotFoundError`, and no project dependencies file/vendor package was found by the repository file search. The fusion notebook and outputs were not run or regenerated. Consequently, the source-level changes are present, but post-change record counts, output schema, retained parenthetical titles, and absence of `series` from a newly fused CSV remain unverified until the project runs in an environment with its PyDI dependency.

## Recommended next steps (no remote integration performed)

1. Keep the current local run and fetched remote run as separate experiment snapshots. Do not join either run's row-number DBpedia IDs to the other's XML.
2. Before adopting remote files, agree on the DBpedia source snapshot and add a persistent URI-to-record identifier in the translation. Rebuild or crosswalk correspondences, and audit identity gold standards and manual labels against stable entities.
3. Validate the revised MapForce output against the intended target schema; the checked-in XSD was not updated in this range.
4. Resolve whether to adopt the remote publisher features and DBpedia title fix. The DBpedia fusion-title fix is useful for the 1,666 doubled-space/numeric-suffix titles observed in the local DBpedia XML, but its current implementation also strips trailing parentheticals. A safe adoption should keep the redundant-tail cleanup while preserving meaningful parentheticals.
5. Run fusion in a project environment with PyDI, writing a separate comparison output first. Only then compare source counts, fused groups, title retention, `series` exclusion, provenance, and evaluation behavior.

## Evidence paths

- Commit graph and tree diff: local Git `29e5625..origin/main`; latest commit `2b1f86b`.
- Earlier nine-commit investigation: [`github_commit_change_review.md`](github_commit_change_review.md).
- Notebook changes: `identity_resolution.ipynb` cells 4 and 10; `data_fusion.ipynb` cell 4 (fetched remote) and cells 4, 6, 33, 34 (local authorized edit).
- Translation IDs and fields: `schema mapping/DBPedia_Mapping.mfd`, `schema mapping/Amazon_Mapping.mfd`, `schema mapping/Goodreads_Mapping.mfd`, `schema mapping/Clean_ISBN_UDF.mfd`.
- Snapshot files: `data/dbpedia.xml`, `data/amazon.xml`, `data/goodreads.xml`; remote versions inspected from `origin/main` Git blobs without checkout.
- Saved experiment artifacts: `data/correspondences/*.csv`, `data/output/identity_resolution/`, `gold_standard/`, `data/output/data_fusion/fused_books.csv`.
- Current source edits and execution state: `data_fusion.ipynb`; PyDI availability checked in the active Python environment.
