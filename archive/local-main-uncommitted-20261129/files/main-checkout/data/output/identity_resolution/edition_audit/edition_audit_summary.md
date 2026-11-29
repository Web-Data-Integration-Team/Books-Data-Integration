# Edition identity audit summary

Derived from final post-cleanup correspondence CSVs. ISBNs were not used to make or alter matches. Signals are not confirmed false matches.

## Totals

- Multi-record connected clusters: 12,700.
- Candidate clusters: 1,637.
- Unique candidate cluster IDs: 1,637.
- Sample clusters: 100; seed 42.

## Exact source composition

| Composition | Count | Share of candidates |
|---|---:|---:|
| Amazon+DBpedia | 415 | 25.4% |
| Goodreads+Amazon | 285 | 17.4% |
| Goodreads+Amazon+DBpedia | 200 | 12.2% |
| Goodreads+DBpedia | 737 | 45.0% |

## Risk category

| Category | Count | Share of candidates |
|---|---:|---:|
| High priority for manual review | 107 | 6.5% |
| Medium priority for manual review | 651 | 39.8% |
| Low priority / insufficient corroboration | 879 | 53.7% |

## ISBN patterns

| Signal | Count | Denominator | Share |
|---|---:|---:|---:|
| DBpedia present | 1,352 | 1,637 | 82.6% |
| DBpedia has valid ISBN-13 | 1,344 | 1,637 | 82.1% |
| All three sources have valid ISBNs | 170 | 1,637 | 10.4% |
| Three source ISBN sets pairwise disjoint | 23 | 1,637 | 1.4% |
| Exactly three distinct ISBN-13 values | 25 | 1,637 | 1.5% |
| Exactly 1 distinct ISBN-13 value(s) | 0 | 1,637 | 0.0% |
| Exactly 2 distinct ISBN-13 value(s) | 1,596 | 1,637 | 97.5% |
| Exactly 3 distinct ISBN-13 value(s) | 39 | 1,637 | 2.4% |
| Four or more distinct ISBN-13 values | 2 | 1,637 | 0.1% |

## Date, format and publisher flags

| Signal | Count | Denominator | Share |
|---|---:|---:|---:|
| Observed publication years differ | 545 | 1,637 | 33.3% |
| Observed format strings differ | 166 | 1,637 | 10.1% |
| Observed publisher strings differ | 1,085 | 1,637 | 66.3% |

## Sample composition and coverage

| Exact composition | Count |
|---|---:|
| Amazon+DBpedia | 17 |
| Goodreads+Amazon | 24 |
| Goodreads+Amazon+DBpedia | 20 |
| Goodreads+DBpedia | 39 |

| Sample feature (overlapping) | Count | Denominator |
|---|---:|---:|
| Three-source, pairwise-disjoint, exactly 3 ISBNs | 10 | 100 sample clusters |
| At least one present source lacks a valid ISBN | 10 | 100 sample clusters |
| Year disagreement | 44 | 100 sample clusters |
| Format disagreement | 28 | 100 sample clusters |
| Publisher disagreement | 67 | 100 sample clusters |

Sample was selected with seed 42 using 10 three-source/all-disjoint/exactly-three-ISBN cases, 10 three-source cases with a missing source ISBN, 10 format-disagreement cases, 15 pair-only year-disagreement cases, then proportional composition-by-risk stratified fill for the remaining 55 slots.

## Integrity checks

- Candidate count exactly 1,637: **True**.
- Candidate IDs unique: **True**.
- Sample IDs unique: **True**.
- Every source record ID exists in translated XML and maps to a raw row by the source auto-ID convention: **True**.
- ISBN validation and conversion follow build_gold_standard.py: **True**.
- Missing values are blank cells; no sentinel strings were introduced: **True**.
- Raw/translated title equality: Goodreads 52,471/52,478; Amazon 40,000/40,000; DBpedia 59,270/59,270. Seven Goodreads title strings vary by formatting/case and warrant spot-checking.
- Existing project files were not changed.

See edition_audit_README.md for method, score rules, sampling and review protocol.
