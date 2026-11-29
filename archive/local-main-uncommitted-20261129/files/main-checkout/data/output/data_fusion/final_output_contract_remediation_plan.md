# Final Data Fusion deliverable and output contract

This document records the selected primary output and remaining contract questions. It does not alter the evaluation set, labels, source data, XSD, or experiment results.

## Primary deliverable: fused CSV

Treat [`data/output/data_fusion/fused_books.csv`](fused_books.csv) as the primary final Data Fusion dataset, unless the instructor explicitly requires a different final serialization. The checked `course_reference_data_fusion_project_requirements.md` references mapping the three sources to a unified target schema and submitting code plus a data subset; it does not explicitly state that the final fused dataset itself must be XML. Because this is a course-reference summary, it is not a substitute for checking any more specific instructor instruction.

The inspected CSV contains **139,147 records and 22 columns**. Its `id` column has a non-null, unique value for every row. The columns are:

| Role | Columns |
|---|---|
| Fused attributes | `title`, `authors_author`, `genres_genre`, `publication_date`, `publisher`, `page_count`, `language`, `format`, `edition`, `rating`, `ratings_count`, `price`, `series`, `awards_award` |
| Record identifiers | `id`, `_id` |
| Retained raw values | `title_raw`, `authors_raw` |
| Fusion provenance and diagnostics | `_fusion_sources`, `_fusion_source_datasets`, `_fusion_confidence`, `_fusion_metadata` |

The saved CSV currently contains a `series` column (23,469 nonempty values), while the current notebook source excludes `series` from fusion. Treat this as an output-snapshot/source-version difference to disclose; do not infer that the current source pipeline fused `series` from this CSV alone. The provenance columns identify source membership and fusion details, but do not make every value externally verified.

CSV is the primary deliverable decision; XML remains an open, conditional requirement. No XML has been generated, and no XSD change is proposed here.

## Evaluation candidate/label traceability

The current `gold_standard/fusion/fusion_eval_candidates_2.csv` contains 30 unique `eval_id` values. The corresponding `fusion_eval_filled_2.csv` contains 28 unique IDs. Their intersection is empty. The 30 candidate-only IDs are:

```text
amazon_id_11953, amazon_id_12673, amazon_id_13118, amazon_id_1417, amazon_id_1743,
amazon_id_18316, amazon_id_23579, amazon_id_2561, amazon_id_26113, amazon_id_27190,
amazon_id_27435, amazon_id_27551, amazon_id_34639, amazon_id_34725, amazon_id_35255,
amazon_id_36152, amazon_id_38307, dbpedia_id_15381, dbpedia_id_20882, dbpedia_id_2117,
dbpedia_id_29189, dbpedia_id_29222, dbpedia_id_29559, dbpedia_id_3445, dbpedia_id_38226,
dbpedia_id_38277, dbpedia_id_41017, dbpedia_id_45338, dbpedia_id_53654, dbpedia_id_8987
```

The 28 label-only IDs are:

```text
amazon_id_1766, amazon_id_19576, amazon_id_22677, amazon_id_28794, amazon_id_30944,
amazon_id_31645, amazon_id_32719, amazon_id_3589, amazon_id_4065, amazon_id_408,
amazon_id_7012, amazon_id_7026, amazon_id_8391, dbpedia_id_14486, dbpedia_id_15564,
dbpedia_id_18680, dbpedia_id_19007, dbpedia_id_2714, dbpedia_id_27788, dbpedia_id_29362,
dbpedia_id_31382, dbpedia_id_34128, dbpedia_id_34457, dbpedia_id_3499, dbpedia_id_42774,
dbpedia_id_47159, dbpedia_id_55405, dbpedia_id_57895
```

All 28 label IDs occur in the current 48-record `fusion_evaluation_set.xml`; thus the XML still contains those records. The corresponding candidate rows cannot be established from the current batch-two file by stable ID. Do not map by title or substitute labels. Treat the truth-source trail for these 28 records as unresolved until the team locates the original candidate rows or another auditable labeling record.

The current 48-record set is also not the historical 59-record set: comparison with the 59-record version at commit `727b1ed` shows 11 removed IDs and 12 retained entities with at least one changed truth value. This note does not choose between historical and current truth values. The completed experiment used the current 48-record XML as frozen; it must remain unchanged.

## Current XSD versus fused CSV

The contract in `schema mapping/target_neu(1).xsd` requires a `books` root, an ordered sequence of `book` records, a required `book/@id`, and required children for title, author list, genre list, publication date, publisher, page count, language, format, edition, rating, ratings count, price, series, awards, and ISBN. The XSD does not declare these fields optional or nillable.

The tracked `data/output/data_fusion/fused_books.csv` has 139,147 rows. Its `id` column is non-null and unique and could supply `book/@id`, subject to confirmation that this is the intended entity-ID policy. The other field mappings need a defined serializer:

| XSD field | CSV source | Current issue |
|---|---|---|
| `title` | `title` | Present; `title_raw` is additional source data. |
| `authors/author` | `authors_author` | 5,145 rows missing; present values are Python-list text, not XML child elements. |
| `genres/genre` | `genres_genre` | 26,687 rows missing/empty; some values are Python-list text, others plain scalar text. |
| `publication_date` | `publication_date` | Existing tracked output has valid full ISO dates for nonmissing values, but 16,155 are missing. Treatment output stores year-only values, which do not satisfy `xs:date`. |
| `publisher` | `publisher` | 15,659 missing. |
| `page_count` | `page_count` | 34,327 missing. Present values are in the `xs:short` numeric range and numerically integral, but all are serialized with a decimal suffix (for example `374.0`), which is not `xs:short` integer lexical form. |
| `language` | `language` | 14,584 missing. |
| `format` | `format` | 55,414 missing. |
| `edition` | `edition` | 110,587 missing. |
| `rating` | `rating` | 50,702 missing; decimal type is appropriate for present decimal values. |
| `ratings_count` | `ratings_count` | 50,702 missing; 9,042 present values exceed `xs:short` range and 2,034 are fractional. All present values use non-integer lexical formatting. |
| `price` | `price` | 68,598 missing; decimal type can represent present values. |
| `series` | `series` in old CSV | 115,678 missing. The current Data Fusion scope excludes `series`; the new experiment output omits it. This conflicts with its required XSD element. |
| `awards/award` | `awards_award` | 128,533 rows missing/empty; present values include list-literal and plain-text forms. |
| `isbn` | no column | Absent from all 139,147 fused rows; no value may be invented. |

The CSV also has internal/provenance columns (`_id`, `_fusion_sources`, `_fusion_source_datasets`, `_fusion_confidence`, `_fusion_metadata`, `authors_raw`, and `title_raw`) with no matching elements in the current XSD. A serialization that omits them is not fully lossless. Preserve them in a defined XML extension or linked provenance sidecar if the submission requires provenance.

## Lossless serialization proposal (not implemented)

1. Map the approved entity ID to `book/@id` and use the XSD sequence order exactly.
2. Serialize authors, genres, and awards as repeated child elements. Define a parser for both Python-list text and plain scalar values; interpret a plain nonempty scalar as one item only after confirming this rule. Do not turn missing values into invented list entries.
3. Revise the XSD to allow explicit missing values (`minOccurs="0"` and/or `nillable`, with a documented missing-value convention) or retain missing values in a lossless companion format. Empty strings do not make absent dates/numbers valid.
4. Resolve the required ISBN field: provide source-supported ISBNs with their provenance, or revise the target contract to remove/optionalize ISBN. The current fused dataset cannot populate it.
5. Resolve `series`: either include it in the agreed fusion output with missing-value handling, or remove/optionalize it in the XSD to match the current exclusion decision.
6. Preserve year precision. Use an XSD type such as `xs:gYear` or an explicit value-plus-precision representation; never convert a year to January 1 without source evidence.
7. Choose numeric types and lexical formatting. `ratings_count` requires a wider type than `xs:short`; fractional values also require a policy (e.g. preserve as decimal or revise its aggregation) before serialization. Emit integral page counts in integer lexical form only when the value is exactly integral.
8. Represent raw values and attribute-level provenance in an agreed XSD extension or linked sidecar rather than dropping the CSV provenance columns silently.

No fused XML was generated or validated here. The CSV is **not currently demonstrated to conform** to the XSD. The decisions above require team approval before schema or serializer implementation.

## Publisher voting fix and experiment provenance

`publisher_vote` must exclude any non-null source value whose `normalize_publisher` result is empty. If all values are missing or normalize to an empty key, return no publisher value and zero confidence. Use only eligible nonempty keys in the voting denominator. Return the original spelling selected from the source records; normalization must not replace stored values or source provenance.

The implementation change to `data_fusion.ipynb` means its current source hash differs from the hash recorded by the completed Data Fusion experiment configurations. Updating the kernel metadata in `identity_resolution.ipynb` also changes its source hash from the Identity Resolution frozen configuration. The completed results, manifests, input hashes, and output hashes remain preserved as historical records of the earlier source snapshots. The existing experiment configs are intentionally not changed; any preflight that checks those notebook hashes should reject a rerun against the edited notebooks.
