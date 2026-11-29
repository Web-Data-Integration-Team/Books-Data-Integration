# Goodreads title / ISBN crosswalk exceptions

## Findings

The seven exceptions are the only raw-title / translated-title mismatches found by comparing the Goodreads CSV and translated XML in sequence. Sequence identifies which records need inspection; it is **not** the basis for the crosswalk conclusions below.

For each XML record, a full scan of the 52,478-row raw CSV found exactly one row with both the same normalized first author and page count, without using title, ISBN, or row number. The unique row supplies the stable `bookId`; each `bookId` is unique in the CSV, and its `coverImg` URL contains the corresponding numeric Goodreads identifier (for `38338.9_11`, the URL contains `38338`). Thus each local XML-to-CSV association is independently supported by metadata and the stable source identifier.

The raw CSV has one `isbn` column, not separate ISBN-10 and ISBN-13 columns. The translated XML contains neither `bookId` nor an ISBN element: its `goodreads_id_N` is a generated record ID. The six 13-digit numeric ISBN values below pass the checksum logic in `build_gold_standard.py:isbn13s` and normalize unchanged. `B01343E4DI` does not produce a valid normalized ISBN under that helper.

| XML record ID | Stable CSV `bookId` | Raw CSV title → XML title | Raw author → XML author(s) | Raw `isbn` → normalized ISBN-13 | Independent crosswalk assessment | Edition-audit membership / ISBN disposition |
|---|---|---|---|---|---|---|
| `goodreads_id_2042` | `25111004-november-9` | `November 9` → `Nov-09` | `Colleen Hoover (Goodreads Author)` → same | `9781501110344` → `9781501110344` | **Verified locally.** Unique first-author + page-count match; title is abbreviated/reformatted, not just case. Exact cause of title change is unexplained. | Not in candidates or sample. Treat ISBN as **cautious local source evidence** because the title transformation remains unexplained. |
| `goodreads_id_12736` | `17332551-true` | `True` → `TRUE` | `Erin McCarthy (Goodreads Author)` → same | `9781101623152` → `9781101623152` | **Verified locally.** Unique first-author + page-count match; case-only title change. | Not in candidates or sample. ISBN is **usable as locally crosswalked evidence**. |
| `goodreads_id_15813` | `14802438-true` | `True` → `TRUE` | `Hilary Duff` → same | `9781442408579` → `9781442408579` | **Verified locally.** Unique first-author + page-count match; case-only title change. | Not in candidates or sample. ISBN is **usable as locally crosswalked evidence**. |
| `goodreads_id_17312` | `17987085-true` | `True` → `TRUE` | `Laurann Dohner` → same | `9781419939754` → `9781419939754` | **Verified locally.** Unique first-author + page-count match; case-only title change. | Not in candidates or sample. ISBN is **usable as locally crosswalked evidence**. |
| `goodreads_id_17951` | `38338.9_11` | `9-11` → `09-Nov` | Raw begins `Noam Chomsky` and lists contributors; XML begins with the same author and retains the contributor list | `9781583224892` → `9781583224892` | **Verified locally.** Unique first-author + page-count match; title is reordered/date-like, not merely punctuation or capitalization. Exact cause remains unexplained. | Not in candidates or sample. Treat ISBN as **cautious local source evidence** because the title transformation remains unexplained. |
| `goodreads_id_23044` | `15836516-3` | `3:59` → `03:59` | `Gretchen McNeil (Goodreads Author)` → same | `9780062118813` → `9780062118813` | **Verified locally.** Unique first-author + page-count match; leading-zero title formatting change. | Not in candidates or sample. ISBN is **usable as locally crosswalked evidence**. |
| `goodreads_id_29988` | `26044593-true` | `True` → `TRUE` | `Laney McMann (Goodreads Author)` → same | `B01343E4DI` → no valid ISBN-13 | **Verified locally.** Unique first-author + page-count match; case-only title change. | Not in candidates or sample. **Exclude as ISBN evidence**; the raw value is not a valid ISBN under the project helper. |

Here, “locally crosswalked evidence” means the raw CSV’s ISBN is linked to the uniquely identified CSV row and its stable `bookId`; it is not independent verification of the ISBN against a publisher or catalog.

## Mapping and normalization logic

`schema mapping/Goodreads_Mapping.mfd` reads the CSV with header names, maps the `title` field to XML, and builds the XML `id` from an auto-number component plus the `goodreads_id_` prefix. The mapping does not carry the source `bookId` or ISBN into the translated XML. Its configured CSV path is machine-specific. Therefore `goodreads_id_N` is a sequence-generated identifier, not a stable Goodreads identifier, and the mapping definition alone cannot prove that a specific XML record has a particular source `bookId`.

`build_gold_standard.py:raw_isbns` associates `goodreads_id_N` with CSV row `N` and checks title equality in aggregate, aborting only if less than 99% of the XML titles align. This permits the seven exceptions through that aggregate guard. For the seven records here, the independent unique metadata match described above resolves the local crosswalk despite the title differences. This does not establish why the translated title strings changed.

The `isbn13s` helper validates ISBN-13 checksums, converts valid ISBN-10 values to ISBN-13, and ignores invalid placeholders. The six values here are already ISBN-13 values and normalize unchanged; Goodreads supplies no separate ISBN-10 field for these records. `B01343E4DI` yields an empty normalized set.

## Edition-audit membership and conclusion

None of the seven `goodreads_id_N` records appears as a Goodreads member in `edition_audit_candidates.csv` or `edition_audit_sample_100.csv`. They therefore do not affect the existing candidate or sample rows. Their title exceptions remain relevant to the general reliability of a positional ISBN crosswalk, but the independent local metadata checks support all seven CSV/XML row associations. Six ISBN values can be used as locally crosswalked ISBN evidence (with extra caution for the two unexplained title transformations); the seventh must be excluded as invalid. No external catalog or publisher verification was performed.

## Files inspected

- `data/books_1.Best_Books_Ever.csv`
- `data/goodreads.xml`
- `data/output/identity_resolution/edition_audit/edition_audit_candidates.csv`
- `data/output/identity_resolution/edition_audit/edition_audit_sample_100.csv`
- `build_gold_standard.py` (`isbn13s`, `raw_isbns`, and `xml_titles`)
- `schema mapping/Goodreads_Mapping.mfd`
