# Final output contract and XSD compatibility audit

> **Historical measurement and deliverable notice (27 November 2026).** The table below describes an earlier 137,313-row snapshot and its missing-value counts; those figures are not current measurements. The team now treats `data/output/data_fusion/fused_books.csv` (currently 139,147 rows) as the primary final Data Fusion deliverable, unless an explicit instructor requirement says otherwise. XML remains conditional and undecided. Use `data/output/data_fusion/final_output_contract_remediation_plan.md` as the authoritative current structure, provenance, and missingness record. This historical audit is retained for its technical findings; no XML was generated and no XSD decision is implied.

## Executive summary

**The current fused CSV cannot be represented directly and consistently as a valid instance of `target_neu(1).xsd`.** The XSD requires a scalar `<isbn>` for every book, but ISBN is absent from the fused CSV and from all three translated XML files. In addition, the XSD makes every listed child element mandatory, while many corresponding fused values are blank; some of those are numeric/date values or repeated lists that cannot be encoded as valid empty values under this schema. `ratings_count` also exceeds the XSD `xs:short` range and the current fusion output contains fractional counts.

The MapForce mappings and PyDI fusion output are different contracts: the mappings emit source records into a shared XML shape, while the fusion notebook writes a CSV with selected attributes, lists, IDs, and provenance. The XSD is not presently a valid output specification for that fused CSV without further team decisions and changes to the eventual serialization contract.

This is a static audit of repository files and observed values. No fused XML was generated, and no identity-resolution or fusion pipeline was run. The conclusion of incompatibility follows directly from the required XSD fields and observed missing/invalid values; this report does not claim a full-document XSD validator run.

## A. Target schema versus fused output

In XSD, `minOccurs` defaults to 1 and `nillable` defaults to false. Thus every child in the `xs:sequence` is required; repeated `author`, `genre`, and `award` elements also require at least one child. The `book/@id` attribute is required. There are no optional or nillable declarations in the target schema.

| Target element / attribute | XSD type and cardinality | Required? | Fused CSV representation | Historical blank/missing count (137,313-row snapshot) |
|---|---|---:|---|---:|
| `book/@id` | `xs:string`, one attribute | Yes | `id` column (also `_id`, a fusion column) | 0 in `id` |
| `title` | `xs:string`, one | Yes | `title` | 0 |
| `authors/author` | `xs:string`, one or more | Yes | `authors_author` | 4,962 blank cells; nonblank values are Python-list-style CSV text |
| `genres/genre` | `xs:string`, one or more | Yes | `genres_genre` | 25,850 blank cells; nonblank values are Python-list-style CSV text |
| `publication_date` | `xs:date`, one | Yes | `publication_date` | 16,020 |
| `publisher` | `xs:string`, one | Yes | `publisher` | 15,094 |
| `page_count` | `xs:short`, one | Yes | `page_count` | 33,713 |
| `language` | `xs:string`, one | Yes | `language` | 13,779 |
| `format` | `xs:string`, one | Yes | `format` | 53,943 |
| `edition` | `xs:string`, one | Yes | `edition` | 108,801 |
| `rating` | `xs:decimal`, one | Yes | `rating` | 49,160 |
| `ratings_count` | `xs:short`, one | Yes | `ratings_count` | 49,160 |
| `price` | `xs:decimal`, one | Yes | `price` | 67,106 |
| `series` | `xs:string`, one | Yes | `series` | 113,844 |
| `awards/award` | `xs:string`, one or more | Yes | `awards_award` | 126,699 blank cells; nonblank values are Python-list-style CSV text |
| `isbn` | `xs:string`, one | Yes | **No column** | Missing for all rows |

The target attributes are otherwise represented by same-named fused columns or flattened nested names (`authors_author`, `genres_genre`, `awards_award`). The XSD’s list structure is nested repeated XML elements; the CSV stores list values as Python-list-style strings rather than a formally declared list encoding. A CSV reader can parse the outer CSV quoting, but there is no declared interoperable inner-list/null representation in the output contract.

Fused columns that are not XSD fields are `_id`, `_fusion_sources`, `_fusion_source_datasets`, `authors_raw`, `title_raw`, `_fusion_confidence`, and `_fusion_metadata`. `id` corresponds to the required XML attribute; `_id` is additional. These extra fields carry useful lineage but have no place in the current XSD.

Blank CSV values are not automatically valid XML nulls. Empty `xs:string` element content can be schema-valid if the element is emitted, but it does not encode a missing value distinctly. Empty `xs:date`, `xs:short`, and `xs:decimal` content is invalid. Missing repeated list values cannot satisfy the required one-or-more child constraint. The schema has no `minOccurs="0"` or `nillable="true"` fields.

The translated XML already demonstrates this mismatch. `goodreads.xml`, `amazon.xml`, and `dbpedia.xml` have **zero** `<isbn>` elements. Among other missing translated values, Goodreads has 4,623 empty genre lists; Amazon has 2 empty author lists, 40,000 missing `series`, and 40,000 missing `awards`; DBpedia has 5,407 empty author lists, 21,570 empty genre lists, and no `format`, `edition`, `rating`, `ratings_count`, `price`, `series`, or `awards` elements on any of its 59,270 records. Each of those elements is required by the current XSD.

The three `.mfd` target structures also omit target fields: Goodreads and Amazon do not map an ISBN element; DBpedia maps only `id`, title, authors, genres, publication date, publisher, page count, and language. Each mapping points at the target XSD, but its explicit target entries do not populate every required element.

## B. Numeric and date constraints

### Numeric ranges and observed values

`xs:short` is a signed 16-bit integer type with range **−32,768 through 32,767**. Counts over 32,767 cannot be represented, and fractional values cannot be represented as `xs:short` either.

| Field and dataset | Present values | Minimum | Maximum | Outside `xs:short` range | Fractional values |
|---|---:|---:|---:|---:|---:|
| `page_count`, Goodreads XML | 50,131 | 0 | 14,777 | 0 | 0 |
| `page_count`, Amazon XML | 28,197 | 0 | 8,640 | 0 | 0 |
| `page_count`, DBpedia XML | 36,517 | 1 | 16,695 | 0 | 0 |
| `page_count`, fused CSV | 103,600 | 0 | 16,695 | 0 | 0 |
| `ratings_count`, Goodreads XML | 52,478 | 0 | 7,048,471 | 4,895 | 0 |
| `ratings_count`, Amazon XML | 40,000 | 6,506 | 616,040 | 5,109 | 0 |
| `ratings_count`, DBpedia XML | 0 | — | — | — | — |
| `ratings_count`, fused CSV | 88,153 | 0 | 3,775,504 | 8,992 | 2,189 |

Page counts fit the observed `xs:short` numeric range, although the fused CSV contains 428 zero page counts; the XSD permits zero and has no positive minimum. `xs:short` is not sufficient for `ratings_count`: source values already exceed its maximum, and the final fusion strategy uses a median for counts, producing 2,189 fractional values. Widening only the range would not resolve the fractional-count issue. The team must decide how counts are semantically represented and rounded/selected before defining a valid XML type.

### Date precision

The XSD uses `xs:date`, which can carry a day-level date but has no field for source precision or a year-only value. The translated XML currently contains only ISO-shaped values when nonblank. The DBpedia input `data/dbpedia_book_data.xml` has 34,355 `release_date` values consisting of a year only; all 34,355 corresponding translated values in `data/dbpedia.xml` are `YYYY-01-01`. The `Parse_Date_Function.mfd` recognizes a four-digit year and contains the `-01-01` suffix. This placeholder is a translation convention, not evidence that the source publication occurred on January 1. The translated DBpedia file has 34,676 January 1 dates total, so not every such date is necessarily year-imputed.

The fused CSV has 42,695 `publication_date` values ending in `-01-01`. The output does not include a separate precision/source-date field that distinguishes genuine January 1 values from imputed dates. Treating every fused ISO date as exact would overstate some source evidence. Conversely, storing only a year would discard exact dates where sources provide them. The final contract must decide how to retain original precision and provenance.

## C. ISBN and identifiers

| Layer | ISBN/identifier state observed |
|---|---|
| Raw Goodreads CSV | Has one `isbn` column; 52,478 of 52,478 rows have a nonblank value, though nonblank does not guarantee valid ISBN. Stable source `bookId` is a separate column. |
| Raw Amazon CSV | 40,000 rows; 39,915 have nonblank `isbn13`, 39,309 have nonblank `isbn10`, and all 40,000 have an `asin`. |
| Raw DBpedia XML | 59,270 book records; 36,163 have ISBN nodes, with 64,885 ISBN values total (so some records have multiple ISBN values). A source `uri` is also available. |
| Translated XML | No `<isbn>` elements in any of the three files. IDs are present, but they are not ISBN fields. |
| Fused CSV | No `isbn` column. `_fusion_sources`, `_fusion_source_datasets`, `id`, and `_id` identify/trace source records at different stages. |
| Current target XSD | Requires exactly one scalar `<isbn>` string per book; it does not define ISBN type, multiplicity, role, or source. |

The Goodreads and Amazon input components declare ISBN fields, and raw DBpedia contains ISBN values, but none of the three MFD target structures emits ISBN into translated XML. In `data_fusion.ipynb`, ISBN lookup is used to help populate/evaluate external fusion gold-standard candidates (cell 17 and cell 19); ISBN is not in `FUSE_ATTRS` (cell 2) or the final fuser attributes. Thus ISBN is **not** a current fused attribute or entity identifier. It exists in the raw sources and as an evaluation aid, while the XSD declares it as a required output attribute. The role of ISBN in the final output contract remains undecided. It must not be assumed to uniquely identify a work or edition; raw sources can contain multiple, missing, or invalid values.

The XSD `id` is a required string, but it does not specify whether it is a work identifier, edition identifier, or source-record identifier. The fused output has `id`, `_id`, and source-record lineage; their semantics need to be documented if an XML output is submitted.

## D. Work–edition implications

The target XSD is a flat `<books><book>…</book></books>` structure. It has no work entity, edition collection, work-to-edition relationship, or uncertain-link representation. Each record has single values for publication date, publisher, page count, format, edition, and ISBN. It cannot express that one work may have multiple manifestations with separate ISBNs, formats, dates, publishers, and page counts, or that a DBpedia record’s granularity is uncertain.

Reasonable **work-level candidates** include the conceptual work title/alternate titles, creator identities, and possibly series membership or broad subject categories. Their meaning can still vary by source and needs definition. **Edition-level candidates** include ISBN identifiers, format, edition statement, publication date with precision, publisher/imprint, page count, and language/translation. Ratings, rating counts, and prices are platform- and time-specific observations rather than stable work or edition facts. The current fusion uses one selected value per attribute (and lists for some attributes); that selection cannot resolve a wrong identity link or safely collapse valid work/edition variation into one flat record.

This is consistent with the repository’s [entity-granularity decision](../identity_resolution/edition_audit/entity_granularity_decision.md): a work–edition structure is a conceptual recommendation only. It is not implemented by the current XSD, mappings, notebook, or fused CSV. The 100-record edition audit is a deliberately stratified review sample, not a population-wide identity-accuracy estimate, and no external catalog verification was performed.

## E. Output options and required decisions

| Output option | Technical implications | Prerequisites / trade-offs |
|---|---|---|
| **1. CSV only** | Closest to the existing fused artifact and retains its provenance columns. CSV itself does not enforce XSD types, nested lists, requiredness, or null semantics. Current list cells use Python-list-style text and ISBN is absent. | Define column types, list encoding, null/empty conventions, ID/provenance semantics, date precision, count behavior, and whether ISBN belongs in the submitted fused contract. It avoids promising XSD conformance but needs a clear data dictionary and reproducible serialization description. |
| **2. XML conforming to current XSD** | Not directly achievable from the current fused CSV as it stands: required ISBN is missing; required values can be blank; `ratings_count` values overflow `xs:short` or are fractional; and list containers cannot be empty. The current schema is also flat and cannot express work–edition links or uncertain granularity. | The team would first need a defensible rule for every required value, ISBN selection/multiplicity, missing values, type bounds, fractional counts, date precision, and list serialization. Populating placeholders would risk inventing data; suppressing/altering data would change the current output semantics. |
| **3. CSV plus corrected/updated XSD and matching XML** | Can document a typed machine-readable contract while retaining a tabular artifact, but only if both represent the same version and semantics. A corrected XSD could describe the chosen optionality, numeric/date precision, ISBN representation, list cardinality, identifiers, and provenance. | Decide entity granularity and output fields first; define CSV-to-XML transformations and null/list encoding; validate that every serialized record conforms; preserve provenance and date precision. More work and a larger contract, but less ambiguity than treating the present XSD as already compatible. This audit does not prescribe a redesign. |

## Prioritized decisions before submission

1. **Choose the output contract and entity statement.** Decide whether the deliverable is a fused CSV, XML, or both, and state whether its entity is a work, edition, or experimental record group. Do not describe current clusters as verified editions.
2. **Resolve mandatory/optional and missing-value semantics.** Every XSD child is currently mandatory, while the fused output has substantial blanks and no ISBN. Decide which values may be absent and how absence is serialized without inventing values.
3. **Resolve numeric types and count semantics.** `ratings_count` cannot fit `xs:short`; median counts are sometimes fractional. Page counts fit the observed range, but zero values need interpretation.
4. **Preserve date precision and provenance.** Decide how year-only DBpedia values and other partial dates are encoded so an imputed `YYYY-01-01` is not presented as an observed exact date.
5. **Define ISBN and identifier roles.** Decide whether ISBN is omitted, optional, or multi-valued in the output and document its source/role. Clarify the semantics of `id`, `_id`, and `_fusion_sources`.
6. **Set list serialization and lineage requirements.** Define how authors, genres, and awards are encoded in CSV/XML and whether extra fusion/provenance columns must be included in the final contract.
7. **Reconcile the DBpedia dataset count.** The current repository’s `data/dbpedia_book_data.xml` and `data/dbpedia.xml` each contain 59,270 book records, whereas the project’s earlier abstract context states 20,981 DBpedia records. The inspected files do not explain whether 20,981 refers to a filter or different snapshot. Confirm the intended dataset scope before final submission statistics are fixed.

## Evidence references

- XSD element types, sequence, and required `id`: [`schema mapping/target_neu(1).xsd`](../../../schema%20mapping/target_neu(1).xsd:7).
- Goodreads source columns and explicit target structure: [`Goodreads_Mapping.mfd`](../../../schema%20mapping/Goodreads_Mapping.mfd:398) (input fields) and [target entries](../../../schema%20mapping/Goodreads_Mapping.mfd:442).
- Amazon source ISBN/ASIN fields and target entries: [`Amazon_Mapping.mfd`](../../../schema%20mapping/Amazon_Mapping.mfd:190) and [source declarations](../../../schema%20mapping/Amazon_Mapping.mfd:247).
- DBpedia source structure and mapped target subset: [`DBPedia_Mapping.mfd`](../../../schema%20mapping/DBPedia_Mapping.mfd:110) and [target entries](../../../schema%20mapping/DBPedia_Mapping.mfd:169).
- Number UDF behavior: [`Safe_Number_Function.mfd`](../../../schema%20mapping/Safe_Number_Function.mfd:37) accepts digit/decimal syntax; [`Page_Count_UDF.mfd`](../../../schema%20mapping/Page_Count_UDF.mfd:37) parses digits / “pages” to a decimal output, without an `xs:short` range check.
- Date/year handling: [`Parse_Date_Function.mfd`](../../../schema%20mapping/Parse_Date_Function.mfd:37), including the four-digit-year pattern and `-01-01` suffix; DBpedia date mapping is in [`DBPedia_Mapping.mfd`](../../../schema%20mapping/DBPedia_Mapping.mfd:58).
- Fused attributes, ISBN lookup, and export: `data_fusion.ipynb`, cells 2 (`FUSE_ATTRS`), 17 and 19 (evaluation ISBN lookup), and 34 (final strategy and `fused_books.csv` export).
- Current fused result: [`data/output/data_fusion/fused_books.csv`](fused_books.csv); work–edition recommendation and limitations: [`entity_granularity_decision.md`](../identity_resolution/edition_audit/entity_granularity_decision.md).
