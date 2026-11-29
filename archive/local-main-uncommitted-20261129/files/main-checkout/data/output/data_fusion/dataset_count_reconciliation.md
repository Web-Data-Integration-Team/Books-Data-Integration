# Dataset count reconciliation and final-output audit check

## Executive conclusion

The two DBpedia counts describe **different repository snapshots**, not different counts in the current pipeline. **20,981** is the record count of the raw DBpedia XML present immediately before commit `25fa5ea`; that commit replaced it with a regenerated, broader extraction containing **59,270** records. The current raw input and translated XML each contain 59,270 records. The current fusion notebook loads `data/dbpedia.xml`, so **59,270 is the DBpedia count used by the saved identity-resolution and fusion experiment artifacts**. The saved outputs in `overlook_datasets.ipynb` that still say 20,981 are stale outputs from the prior snapshot.

Current source totals are 52,478 Goodreads + 40,000 Amazon + 59,270 DBpedia = **151,748 input records**. The saved fused CSV has **137,313 rows**. Its provenance column accounts for all 151,748 input record IDs exactly once: 12,700 fused rows contain multiple source records and account for 14,435 excess memberships, giving 151,748 − 14,435 = 137,313. These are experiment input/output counts, not verified counts of distinct real-world books.

The current `ratings_count` findings in `final_output_contract_audit.md` are supported by the saved source and fused artifacts: 88,153 present fused values, range 0–3,775,504, 8,992 above `xs:short` maximum, and 2,189 fractional values. Its conclusion that the current fused output cannot directly satisfy the current XSD is also supported. One claim in that audit is now resolved: its statement that the reason for the 20,981/59,270 discrepancy could not be determined should be updated. Separately, the current abstract still asserts that DBpedia records are treated as first editions; that is not supported by the count evidence and conflicts with the edition-granularity audit's uncertainty finding.

## Reconciled counts

| Count | Definition and stage | Evidence | Finding |
|---:|---|---|---|
| 20,981 | Number of `<book>` elements in the **previous raw DBpedia snapshot** immediately before `25fa5ea` | Historical `data/dbpedia_book_data.xml` at `25fa5ea^`, counted read-only; also the saved output of `overlook_datasets.ipynb`, cell 10 | Verified historical snapshot count. It is not a current fusion input count. |
| 20,981 | DBpedia records shown by the saved dataset-overview notebook output | `overlook_datasets.ipynb`, cell 10 source reads `data/dbpedia_book_data.xml`; its saved output says `20981` and its source comment hard-codes `# 20981, 8` | Stale notebook output/source annotation. Running the cell against today’s XML would read 59,270; the notebook was not rerun here. |
| 59,270 | Current raw DBpedia `<book>` records / resources extracted as `dbo:Book` | `data/dbpedia_book_data.xml`; current `dbpedia_books.py`, lines 167–201, enumerates distinct `dbo:Book` URIs, and lines 2–8 describe the full extraction replacing the truncated query | Verified current raw snapshot count. |
| 59,270 | Current translated DBpedia records | `data/dbpedia.xml`; each record has a distinct generated `id` | Verified translated count; matches current raw count. |
| 59,270 | Root-level translated copy | `dbpedia.xml` | Same SHA-256 as `data/dbpedia.xml`; it is a byte-identical copy, not an additional dataset. |
| 52,478 | Goodreads records used by current experiment | `data/goodreads.xml`; `data_fusion.ipynb`, cells 2 and 6 | Verified. |
| 40,000 | Amazon records used by current experiment | `data/amazon.xml`; `data_fusion.ipynb`, cells 2 and 6 | Verified. |
| 151,748 | Sum of Goodreads, Amazon, and current DBpedia input records | `data_fusion.ipynb`, cell 39 saved output and current input files | Verified arithmetic: 52,478 + 40,000 + 59,270. |
| 14,435 | Input memberships in excess of one per fused output row | `data_fusion.ipynb`, cell 39 computes `sum(len(_fusion_sources) - 1)`; independently recomputed from `fused_books.csv` | Verified. This is merged-away membership count, not a count of confirmed duplicate books. |
| 137,313 | Rows in the saved fused CSV | `data/output/data_fusion/fused_books.csv`; `data_fusion.ipynb`, cell 39 | Verified output row count; 151,748 − 14,435 = 137,313. |

## Why 20,981 and 59,270 differ

The strongest direct evidence is the Git snapshot transition. Counting `<book>` elements in `data/dbpedia_book_data.xml` at parent commit `25fa5ea^` yields exactly 20,981. Commit `25fa5ea` is titled “Regenerate DBpedia (all 59,270 books, dbp: properties) and Amazon…” and changes that raw XML substantially (the Git diff reports more than one million added/removed lines). The current file has 59,270 records.

The current `dbpedia_books.py` explains the extraction change in its module docstring (lines 4–20): the earlier query required `dbo:isbn`, had a per-letter `LIMIT 2000`, and used one large grouped query; the endpoint could silently truncate it, producing 20,981 of roughly 59,000 resources, with varying counts. The current code instead counts distinct `dbo:Book` resources (line 168), retrieves URI-partitioned pages (lines 171–178), and checks the retrieved URI count against the endpoint count (lines 197–201). Its output is therefore intended to cover the broader current `dbo:Book` extraction rather than the old ISBN-filtered/truncated result.

**Conclusion:** this is a historical snapshot/extraction completeness change. The repository evidence does not indicate that 20,981 is a separate current filtering stage or an alternative definition used by the current experiment. The predecessor XML proves that the number existed as a saved snapshot; the code comment attributes it to the old truncated query. The extraction itself was not rerun for this audit, and the live DBpedia endpoint was not queried, so this report does not independently establish today’s endpoint total.

## Current input, translation, and duplicate checks

Read-only XML checks found:

- `data/dbpedia_book_data.xml`: 59,270 records, 59,270 nonmissing and unique `<uri>` values, and **0 exact duplicate full records**.
- `data/dbpedia.xml`: 59,270 records, 59,270 unique generated `id` values, and **0 exact duplicate full records**.
- `dbpedia.xml`: byte-identical to `data/dbpedia.xml` (same SHA-256), so these two translated files are copies of one result.
- The raw and translated DBpedia files each have 59,257 distinct title strings; 13 title values repeat. Repeated titles alone do not establish duplicate records because the raw URIs are unique and the full records differ.
- Current fusion code loads `data/{name}.xml` through PyDI (`data_fusion.ipynb`, cells 2 and 6); `identity_resolution.ipynb` uses the same `data` directory. The DBpedia source in both experiments is therefore `data/dbpedia.xml`, not the historical 20,981-record snapshot.

Raw/translated count equality establishes that no records were lost by count during the current translation. It does not, by itself, prove every field was translated without change. `schema mapping/DBPedia_Mapping.mfd` defines the DBpedia mapping and generated `dbpedia_id_` IDs; the identity/crosswalk reports examine selected raw-to-translated alignment. No full URI-preserving equality comparison is possible from the translated records, which have generated IDs rather than the raw URI field.

For the fused row accounting, each of the 137,313 `fused_books.csv` rows has a `_fusion_sources` list. Across those lists there are 151,748 source references, 151,748 unique references, and no repeated reference. The distribution is 124,613 one-source rows, 10,965 two-source rows, and 1,735 three-source rows. Thus 12,700 rows contain multiple records, with excess memberships `10,965 + 2 × 1,735 = 14,435`. This reconciles the output count exactly, but identity correctness remains a separate question.

## Check of claims in `final_output_contract_audit.md`

The following numeric findings were recomputed from the current `data/output/data_fusion/fused_books.csv` and agree with the audit (field values treated as missing when blank):

| Claim | Recomputed result | Assessment |
|---|---:|---|
| Fused output size | 137,313 rows | Supported. |
| Fused `ratings_count` present / missing | 88,153 / 49,160 | Supported; missing is 35.82% of all fused rows. |
| Fused `ratings_count` minimum / maximum | 0 / 3,775,504 | Supported. |
| Fused `ratings_count` over `xs:short` max 32,767 | 8,992 values | Supported; denominator is the 88,153 present values. |
| Fused `ratings_count` fractional | 2,189 values | Supported; denominator is the 88,153 present values. Since XSD `xs:short` is integral, these are incompatible even when within range. |
| Fused `page_count` present / missing | 103,600 / 33,713 | Supported. |
| Fused `page_count` min / max; over `xs:short` | 0 / 16,695; 0 out of range | Supported. |
| Fused CSV has ISBN column | No | Supported; the current XSD requires an ISBN element, so the CSV cannot directly represent that contract. |
| XSD compatibility | Not directly compatible | Supported: required XSD fields can be absent in the CSV; ISBN is absent; list values use Python-list-style strings; and `ratings_count` has over-range and fractional values. No full XSD validation was run. |

The current audit’s source-level `ratings_count` figures also agree with its table: Goodreads has 52,478 present values (min 0, max 7,048,471; 4,895 over 32,767); Amazon has 40,000 (min 6,506, max 616,040; 5,109 over 32,767); DBpedia has none. Their source over-range counts are not additive with the fused count because fusion selects/combines values and can create fractional medians. The XSD incompatibility is broader than `ratings_count`: required values are missing, and no ISBN column exists.

The date observation in the audit is also consistent with the current files: 34,355 raw DBpedia `release_date` strings consist only of a year, and the translated mapping/UDF can emit `YYYY-01-01`. That suffix is a translation placeholder and must not be described as an observed January 1 date. See `final_output_contract_audit.md`, “Date precision,” and `schema mapping/Parse_Date_Function.mfd`.

## Project-document claims and recommended corrections

1. **Retain 59,270 as the current experiment’s DBpedia input count.** It is supported by the raw file, translated file, identity/fusion saved counts, and the abstract’s current dataset table and text (`latex/wdi-abstract.tex`, lines 27, 59, 104, 206, 359; same content appears in `latex/Abstract/wdi-abstract.tex`).
2. **Label 20,981 as an earlier incomplete snapshot, not as a competing current count.** The old `overlook_datasets.ipynb` cell 10 output and source comment must be rerun/refreshed or clearly labeled historical before anyone quotes those saved statistics. Do not use its old missingness statistics with the 59,270-record current XML.
3. **Update the count caveat in `final_output_contract_audit.md`, item 7.** It says the files inspected do not explain the discrepancy. The historical parent snapshot and extraction script now explain it as an earlier truncated result replaced by the full extraction. The old 20,981 cell output is a stale notebook artifact.
4. **Review the abstract’s DBpedia edition assertion separately from the count correction.** At `latex/wdi-abstract.tex`, lines 45–47, it says each DBpedia record is treated as a first edition. The source XML exposes a DBpedia resource URI, dates, and possibly ISBNs but the repository’s edition audit documents nonuniform/uncertain resource granularity; the count reconciliation does not establish that these resources are first editions. Rephrase the report claim as an experimental assumption or preserve the uncertainty described in `data/output/identity_resolution/edition_audit/entity_granularity_decision.md`.
5. **Keep the numeric/XSD findings, with explicit denominators and semantics.** The `ratings_count` values support the stated range, missingness, overflow, and fractional findings. Clarify that the 8,992 and 2,189 denominators are present fused values (88,153); preserve missing data as missing and do not round counts or invent ISBNs during serialization without a documented decision.

These are recommendations only. No existing report, notebook, XML, CSV, mapping, or source file was changed.

## Evidence paths and references

- Current extraction logic and historical-truncation note: `dbpedia_books.py`, lines 1–24 and 167–201.
- Historical 20,981 source snapshot: `data/dbpedia_book_data.xml` at parent commit `25fa5ea^`; regenerated in commit `25fa5ea`.
- Current raw/translated DBpedia data: `data/dbpedia_book_data.xml`, `data/dbpedia.xml`; translated duplicate `dbpedia.xml`.
- Dataset overview with stale output: `overlook_datasets.ipynb`, cell 10.
- Current identity-resolution data directory: `identity_resolution.ipynb`, cell 2; source record printouts are saved in notebook outputs.
- Fusion file loading and per-source counts: `data_fusion.ipynb`, cells 2 and 6; row accounting and saved output: cell 39.
- Raw overlap input selection: `overlap_estimate.py`, `DBPEDIA` constant and `load_dbpedia()`; gold-standard raw-to-translated lookup: `build_gold_standard.py`.
- DBpedia mapping and generated identifiers: `schema mapping/DBPedia_Mapping.mfd`.
- Numeric, missingness, XSD, ISBN, and date audit claims: `data/output/data_fusion/final_output_contract_audit.md`, sections A–C and item 7.
- Abstract dataset count and first-edition assertion: `latex/wdi-abstract.tex`, lines 27, 45–47, 59, 104, 206, 359; mirrored in `latex/Abstract/wdi-abstract.tex`.
- Granularity limitation: `data/output/identity_resolution/edition_audit/entity_granularity_decision.md`.
