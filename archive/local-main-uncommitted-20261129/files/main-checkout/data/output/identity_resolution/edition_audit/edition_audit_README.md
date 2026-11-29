# Edition identity audit review dataset

## Purpose and guardrails

Post-matching human-review aid only. This does not alter correspondences, matching rules, source data, gold standards, notebooks, or fused output. ISBNs are independent validation signals; they were not used to create or change clusters. Different ISBNs do not prove different books or false matches. No cluster is labeled a confirmed false match.

## Files

- edition_audit_candidates.csv: all 1,637 qualifying clusters.
- edition_audit_sample_100.csv: reproducible stratified initial sample of 100 clusters.
- edition_audit_summary.md: aggregate counts and sample coverage.

The review cluster ID is cluster: plus the lexicographically smallest source record ID. It is a derived reporting key, not an ID stored in the project.

## Candidate construction

1. Read only the final post-cleanup correspondence CSVs under data/correspondences; pre-cleanup files were excluded.
2. Reconstruct connected components using transitive closure and exclude singletons.
3. Trace generated record IDs to translated XML records and raw rows by the source row-position convention documented in build_gold_standard.py.
4. Compute normalized titles and first-author surnames using the existing build_gold_standard.py normalization logic.
5. Validate ISBN-13 checksums and convert valid ISBN-10 values to ISBN-13 with the same isbn13s logic as build_gold_standard.py. ISBNs are used only after clusters exist.
6. Include clusters only when all records share one nonempty normalized title and first-author surname and at least one source pair has nonempty, disjoint valid ISBN sets.

The resulting 1,637-row file is a review queue, not a false-match list.

## Columns

- review_cluster_id, source_composition, source_record_ids_json: derived cluster ID, exact present sources, source-to-record-ID map.
- normalized_title_key, first_author_surname_key: shared inclusion key.
- distinct_valid_isbn13_count, dbpedia_present, dbpedia_has_valid_isbn13: ISBN count and DBpedia flags.
- source_pairs_with_disjoint_isbn_sets: pair(s) with valid ISBN sets on both sides and no common normalized ISBN-13.
- publication_years_disagree, formats_disagree, publishers_disagree: whether two or more observed values differ after trimming/case-folding. Missing values are ignored. Goodreads/Amazon year comparison uses translated publication date; DBpedia uses raw year/release_date.
- all_three_sources_have_valid_isbns, all_three_isbn_sets_pairwise_disjoint, exactly_three_distinct_valid_isbn13_values: useful pattern flags.
- Per-source fields retain original and pipeline titles, authors, ISBNs, dates/years, formats and publishers; normalized values; DBpedia URI; and raw-title crosswalk check. Author and ISBN arrays are JSON. Amazon ISBN-10 and ISBN-13 are separate.
- review_decision and reviewer_notes are blank for human review. Blank cells mean missing/unavailable or source absent; no None/nan/unknown/em-dash strings are substituted.

## Risk ranking

Every candidate starts at 2 points for the disjoint-valid-ISBN inclusion signal. Add +2 for three sources; +3 when all three sources have valid ISBN sets and every source pair is disjoint; +2 for differing observed publication years; +2 for differing supplied format strings; +1 for differing supplied publisher strings.
High priority = score >= 7; Medium = 4–6; Low priority / insufficient corroboration = <= 3. Low means few additional corroborating signals, not absent ISBN evidence. Shared title and surname qualify every row and are not scored again. Publisher and format string differences can be harmless variants. No category confirms a false match.

## Sample selection

The 100-row sample uses seed 42 and deliberately combines feature coverage with stratification; it is intended for qualitative review, not prevalence estimates. It reserves 10 clusters with three sources and exactly three distinct, pairwise-disjoint ISBN-13 values; 10 three-source clusters with a source lacking valid ISBN; 10 Goodreads/Amazon clusters with format disagreement; and 15 pair-only clusters with year disagreement. Remaining slots are allocated proportionally across pair-only exact source-composition x risk-category strata using largest remainders, with at least one per nonempty stratum, and selected with the same fixed seed. Reserved groups may overlap on other signals.

Sample exact composition counts:
- Amazon+DBpedia: 17
- Goodreads+Amazon: 24
- Goodreads+Amazon+DBpedia: 20
- Goodreads+DBpedia: 39

Overlapping sample signals: three-source pairwise-disjoint with exactly three ISBNs 10; a present source lacks valid ISBN 10; year disagreement 44; format disagreement 28; publisher disagreement 67.
The sample overrepresents some review patterns by design; do not use it to estimate population error rates.

## Limitations and review protocol

ISBNs can distinguish editions, formats, or markets, but may be missing, incorrect, or multi-valued. DBpedia may describe a work and carry ISBN/date metadata without explicit edition identity. Date/format/publisher differences are review signals only.
Raw-to-translated title equality: Amazon 40,000/40,000, DBpedia 59,270/59,270, Goodreads 52,471/52,478. Seven Goodreads strings differ in formatting/case; spot-check their row-position ISBN associations.

Review each source row and ISBN; consult an independent catalog, publisher, or library source; record same edition, same work / different editions, different works, or uncertain; cite the source and lookup date in reviewer_notes. Do not treat a missing ISBN as a conflict or modify matching rules based on the risk category alone.
