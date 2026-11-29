# Title and publisher normalization audit

> **Historical audit — publisher recommendation superseded (27 November 2026).** This document preserves the findings and recommendations made at the time of the audit. The team has since decided to adopt Minji's aggressive publisher-normalization approach. In particular, the conservative publisher recommendation below is no longer the project decision. The current shared implementation is in `publisher_normalization.py`; this notice does not revise the historical analysis.

**Scope:** read-only inspection of the current checkout, saved experiment artifacts, source/translated XML, mappings, and the 19 November Git history. The files were not edited, and no identity-resolution or fusion pipeline was run. Team-chat statements are treated as claims unless supported by repository evidence. The latest fetched `origin/main` includes a 19 November revert; its resulting tree is the same as the local `29e5625` tree.

## Executive findings

- Title handling exists in two different stages. Identity resolution creates broad title keys/features before blocking and match scoring. Data fusion separately cleans titles at load time before conflict-strategy evaluation and fusion, while preserving a `title_raw` field. Neither operation is MapForce’s current generic target mapping.
- Identity-resolution normalization removes **all parenthetical and square-bracketed spans**, then truncates at any colon or spaced hyphen. A second feature extracts the text after the first colon. These operations affect blocking and match features, and can collapse meaningful subtitle or series distinctions.
- Fusion normalization removes trailing parentheticals of any content, plus colon suffixes only when they begin with a listed genre label (`a/an novel`, `thriller`, `memoir`, `mystery`, `romance`, or `novella`). It loops over these patterns and changes the title value presented to fusion; it does not remove arbitrary colon suffixes. It keeps `title_raw` alongside the cleaned title.
- The identity gold-standard utility uses a title normalizer broadly equivalent to the identity notebook’s `clean_title` for its normalized title/author work key. The separate fusion evaluation set is loaded without that cleaning; accuracy compares the fused title to its truth value using strict lower/trim equality and tolerant token Jaccard. The gold side is therefore not explicitly normalized by the same title function.
- Publisher normalization is comparison-oriented and aggressive about parentheses in both identity resolution and fusion strategy testing. Current fused publisher values remain original source spellings: the saved final strategy chose `prefer_higher_trust`, not normalized-value output. Parentheses in the actual data encode locations, publisher/imprint relationships, and DBpedia type labels, so deleting every parenthetical segment is not a safe general publishing rule.
- The 19 November history briefly added extraction-side DBpedia cleanup and changed mapping files, but the latest remote commit reverted those changes. The latest tree therefore has the older translated titles and current notebook normalization described below. No title-normalization change to the identity-resolution notebook was made in those commits.

## Current title behavior

### Identity resolution

`identity_resolution.ipynb`, cell 4 (JSON lines around 248–281), defines `ascii_lower()` and `clean_title()`. It:

1. applies Unicode decomposition, ASCII conversion, and lowercase;
2. replaces every `(...)` and `[...]` span with whitespace, wherever it appears;
3. removes everything from the first colon **or** spaced ` - ` through the end;
4. removes punctuation, collapses whitespace, and drops a leading `the`, `a`, or `an`.

During loading, the notebook computes `title_clean` from this function and `title_after_colon` by separately cleaning the substring after the first colon. Cell 8 uses `title_clean` and cross-combinations with `title_after_colon` as blocking keys. Feature extraction (cell 10 and later scoring cells) compares `title_clean` and `title_after_colon`. Thus this broad policy affects **candidate generation and match scoring**, not only final presentation. It does not change the source XML or the fused output by itself.

This is not a rule that distinguishes subtitles from series names or explanatory labels. It removes bracketed content without interpreting it and discards any colon suffix in the primary key. The `title_after_colon` feature partly recovers a suffix as a second signal, but does not preserve the semantic type of that suffix.

The identity gold-standard utility, `build_gold_standard.py`, `norm_title()` (around lines 63–76), applies essentially the same broad steps for normalized work keys: removes parenthetical/square-bracketed spans, truncates at colon or spaced hyphen, strips punctuation and leading articles. This makes the generated normalized title key broadly consistent with identity matching’s `title_clean`; it is not an attribute-level truth record for the fusion evaluator.

### Pre-fusion cleaning and fused title values

`data_fusion.ipynb`, cell 4 (JSON lines around 153–168), defines:

- `TRAIL_PAREN = r"\s*\([^()]*\)\s*$"`: a non-nested parenthetical at the very end of the string;
- `TRAIL_GENRE`: a colon suffix beginning with `a/an` and a closed list of genre-like labels (`novel`, `thriller`, `memoir`, `mystery`, `romance`, `novella`), case-insensitive;
- `clean_title()`: repeatedly removes those matches from the end, stopping if no change occurs or removing the suffix would leave an empty string.

Cell 6 applies `clean_title` in `load()` before strategy evaluation and fusion. It first copies the input into `title_raw`; `title` is the cleaned value used by the fusion engines. The saved `fused_books.csv` includes both `title` and `title_raw`. Its observed row `amazon_id_1104` has cleaned `title` “Harry Potter and the Order of the Phoenix” and `title_raw` “Harry Potter and the Order of the Phoenix (Harry Potter, Book 5) (5)”. This shows the change affects the fused value, while retaining the raw evidence in this output.

The saved final strategy in cell 34 chose `voting` for `title` (dev-grid-selected); the cleaned inputs go into that vote. Its saved output shows `prefer_higher_trust` for publisher, with trust order Amazon > Goodreads > DBpedia. This is a source-value selection, not a transformation of the stored publisher string.

### Actual title examples and effects

Examples below are present in the current translated XML:

| Source record | Current title | Identity-resolution effect | Fusion `clean_title` effect |
|---|---|---|---|
| `dbpedia_id_19501` | `Ilium (novel)` | Becomes key text `ilium` | Trailing `(novel)` removed → `Ilium` |
| `amazon_id_2171` | `Crown of Midnight (Throne of Glass)` | Removes the parenthetical series name → `crown of midnight` | Removes it from the fused title → `Crown of Midnight` |
| `amazon_id_31366` | `Dear Wife: A Novel` | Primary title key truncates at colon → `dear wife`; alternate suffix feature is `novel` | Listed genre-style suffix removed → `Dear Wife` |
| `dbpedia_id_46412` | `The Lost Fleet: Dauntless` | Primary key reduces to `lost fleet`; alternate suffix feature is `dauntless` | Arbitrary colon suffix is retained → `The Lost Fleet: Dauntless` |
| `goodreads_id_9` / `amazon_id_9093` | `J.R.R. Tolkien 4-Book Boxed Set: The Hobbit and The Lord of the Rings` | Primary key truncates the entire colon suffix; alternate feature treats the collection subtitle as a second title | Retained in full because the suffix does not match the genre pattern |

The examples demonstrate why “remove everything after a colon” and “remove all parentheses” are not semantically safe rules. Parentheticals can be genre/disambiguation labels, but the current rule cannot tell those from series or product context. A colon suffix can be a subtitle, an installment title, or part of a collection name.

### Fusion evaluation title definition

The fusion evaluation set is loaded in `data_fusion.ipynb`, cell 21, and the saved output reports 59 entities (29 development, 30 test). The expected titles are not passed through `clean_title()` there. `attribute_accuracy()` in cell 4 compares strict title values after only trimming/lowercasing (`strict_equal`) and tolerant values with `tok_jaccard()` over lowercased alphanumeric tokens. The tolerant version removes punctuation but retains title words from parentheses and subtitle text. Therefore, the source-side fused title is normalized, but the evaluation truth is not normalized by the same rule. This is a potential evaluation asymmetry, not proof that the saved labels are wrong.

## Current publisher behavior

### Identity resolution

In `identity_resolution.ipynb`, cell 4, `publisher_clean` is only `ascii_lower(publisher)`. The initial comparator list uses word Jaccard over this value. Cell 20 later defines `normalize_publisher()` and `publisher_norm`: it lowercases/ASCII-normalizes, removes **every** parenthetical span, removes punctuation, expands `pub`/`pubs` and `intl`/`univ`, and removes generic/legal tokens such as `books`, `press`, `publisher`, `inc`, and `ltd`. `publisher_norm` is used in later weighted match scoring, validation, and error analysis. Publisher is not an identity-resolution blocking key; the blocking in cell 8 uses title and author surname keys.

### Fusion comparison, selection, and stored values

`data_fusion.ipynb`, cell 4, `pub_tokens()` strips parenthetical spans, normalizes punctuation, ampersands, apostrophes, periods, and initials, then removes generic words (including `uk`, `usa`, `us`, `press`, and legal forms). `publisher_match()` uses token Jaccard for tolerant comparison. Cell 23’s experimental `publisher_vote()` groups source strings using those normalized tokens and returns the chosen original spelling. However, the saved final strategy in cell 34 selected `prefer_higher_trust` for publisher; the current output retains a source publisher value. Thus normalization affects **identity features and fusion strategy comparison/evaluation**, but does not globally rewrite the publisher strings in the saved fused CSV.

MapForce’s current Goodreads, Amazon, and DBpedia target mappings map title and publisher fields into the target structure. There is no title- or publisher-specific general UDF in those current mappings. `Goodreads_Mapping.mfd` contains a `normalize-space` component, but the mapping does not implement the notebook’s suffix/parentheses policy for title/publisher. Current translated XML consequently retains values such as `Ilium (novel)` and `Doubleday (publisher)`.

### Parenthetical and colon examples in current source data

The current translated data includes publisher strings such as:

- Goodreads `goodreads_id_18`: `Penguin Group (USA)`; `goodreads_id_383`: `Warner Books (NY)`; `goodreads_id_509`: `Houghton Mifflin Co. (Boston/NY)`; `goodreads_id_563`: `Harper & Row (NYC/Evanston)`.
- Goodreads `goodreads_id_112`: `New English Library (Hodder & Stoughton)`; `goodreads_id_1623`: `Owl Books (Henry Holt)`.
- DBpedia `dbpedia_id_42`: `Doubleday (publisher)`; `dbpedia_id_234`: `Flamingo (imprint)`.
- Colon-bearing publisher values include Goodreads `goodreads_id_17`: `Random House: Modern Library`, Goodreads `goodreads_id_4271`: `Entangled: Teen`, and Amazon `amazon_id_958`: `New York: The Penguin Press`.

The data includes parenthetical location/market-like values (`USA`, `NY`, `Boston/NY`, `NYC/Evanston`), parenthetical parent/imprint relationships, and typed labels such as `(publisher)`/`(imprint)`. The repository does not establish which parenthetical segments should be removed as non-name metadata. A blanket deletion could collapse geographic/market variants or erase an imprint/parent relationship. A blanket colon deletion could truncate publisher identities (`Random House: Modern Library`, `Entangled: Teen`) just as it can truncate titles.

## Attribute scope in the current fusion experiment

`data_fusion.ipynb`, cell 2, defines the evaluated and fused attribute sets. The saved final strategy in cell 34 also registers four additional attributes.

| Scope | Attributes | Notes |
|---|---|---|
| Explicit fusion evaluation (`EVAL_ATTRS`) | `title`, `authors_author`, `publisher`, `publication_date`, `page_count` | Fusion evaluation set has truth values for these attributes; `page_count` has a 2% tolerant comparison, date compares by year, publisher uses normalized-token matching. |
| Fused by the main strategy (`FUSE_ATTRS`) | `title`, `publisher`, `publication_date`, `format`, `language`, `authors_author`, `page_count`, `rating`, `ratings_count`, `price` | Title/publisher are evaluated; `format`, `language`, rating/count, and price are fused but not in `EVAL_ATTRS`. |
| Also registered in the final strategy (`OTHER_ATTRS`) | `genres_genre`, `edition`, `series`, `awards_award` | No fusion ground truth in this experiment. The notebook says genres use one trusted list rather than union; edition prefers Amazon; series and awards are Goodreads-only. |
| Source coverage | `series`, `awards_award` | Present only in Goodreads among the three translated files; they are excluded from evaluation. |
| Other excluded-from-evaluation fields | `genres_genre`, `edition`, `format`, `language`, `rating`, `ratings_count`, `price` | Included in output/fusion strategy but not in `EVAL_ATTRS`. |

The current fused CSV includes `title`, `title_raw`, `publisher`, and `_fusion_metadata` among its columns. `_fusion_metadata` records source/value-level fusion details; it does not turn a lossy normalized title into an independently validated canonical title.

## Reverted 19 November title-related history

The fetched remote history includes these relevant intermediate commits, followed by `ae31937` (“Revert all commits after 29e5625”):

- `bb6cdaf` (“remove values in brackets in title, publishe, genre”) edited raw `data/dbpedia_book_data.xml`, stripping trailing parentheticals from selected DBpedia fields.
- `db2221c` updated `dbpedia_books.py` with filters and a `TITLE_SUFFIX` pattern that removes trailing parentheticals from extracted title/publisher/genre values; this generated a 56,811-row raw snapshot.
- `34462f6` changed `Clean_Authors.mfd`, `DBPedia_Mapping.mfd`, and `Goodreads_Mapping.mfd`; `dd3dcea` changed `target_neu(1).xml`; `3ee48de` changed translated `data/dbpedia.xml`.
- No 19 November commit changed `identity_resolution.ipynb`, `data_fusion.ipynb`, `build_gold_standard.py`, or `Amazon_Mapping.mfd`. The final revert restores the earlier raw/translated data and mappings in the latest tree.

Therefore the proposed extraction-side title cleanup is **not present in the latest committed tree**. The existing notebook-side matching and pre-fusion title rules remain in place. The exact content of instructor feedback and team chat is not included in the repository, so this audit cannot establish what was agreed outside the files.

## Recommended minimal policy and decisions for the team

**Minimal policy recommendation:** preserve each source’s original title and publisher. Use a documented, non-destructive comparison normalization for matching: Unicode/case/whitespace/punctuation normalization; remove a parenthetical only when it is in an explicitly reviewed, closed set of annotation labels (for example, a confirmed DBpedia disambiguation type); do not strip arbitrary parentheticals, colon suffixes, or spaced-hyphen suffixes from the canonical comparison key. If a subtitle/series suffix can be separated confidently, retain it as a separate feature and keep both the full title and base-title feature. Do not silently overwrite the fused title. For publishers, preserve all source text and apply conservative punctuation/case normalization; only remove a controlled list of confirmed type labels, not all parentheses or text after colons. Keep location, imprint, and parent-publisher evidence available for review.

This is a recommendation, not an implementation instruction. Before changing code, the team should decide:

1. Is identity matching intended to resolve a work, an edition, or candidate source records? Which title components are identity-bearing at that granularity?
2. Which parenthetical labels are demonstrably editorial noise versus series, product, market, publisher, or imprint evidence? What finite allowlist is acceptable?
3. Should colon text be treated as a subtitle, a series/installment relation, part of a publisher name, or retained as an opaque title string unless a source-specific field identifies it?
4. Should fusion emit the full original source title, a selected cleaned title, or separate title/base-title/subtitle/series fields? How should evaluation truth be normalized symmetrically?
5. Which parenthetical publisher values are locations, corporate relationships, typed annotations, or part of the publisher name? Should publisher normalization remain comparison-only?
6. Should the team refresh the fusion gold-standard title labels or evaluation comparison function to use the same documented title policy as the values being scored?

## Evidence paths and exact references

- Identity title matching and feature/blocking keys: `identity_resolution.ipynb`, cells 3–4, 8, 10, and later weighted scoring cells (notably 21–25); `clean_title()` around JSON line 248 and `title_after_colon` around line 280.
- Identity publisher matching: `identity_resolution.ipynb`, cell 20; `normalize_publisher()` around JSON line 2899 and `publisher_norm` application around line 2915.
- Normalized title used in identity gold-standard keys: `build_gold_standard.py`, `norm_title()` around lines 63–76.
- Fusion title/publisher normalization, tolerant comparison, and original-value preservation: `data_fusion.ipynb`, cell 4; `load()` in cell 6; publisher vote in cell 23; final fusers and saved strategy output in cell 34; test evaluation in cell 35.
- Current fused values/provenance: `data/output/data_fusion/fused_books.csv` (`title`, `title_raw`, `publisher`, `_fusion_metadata`).
- Current translated source examples: `data/goodreads.xml`, `data/amazon.xml`, `data/dbpedia.xml`.
- Current source-to-target mapping: `schema mapping/Goodreads_Mapping.mfd`, `Amazon_Mapping.mfd`, `DBPedia_Mapping.mfd`; current relevant mapping target entries contain `title`/`publisher` fields without a general title/publisher cleanup UDF.
- Intermediate and reverted source cleanup: commits `bb6cdaf`, `db2221c`, `34462f6`, `3ee48de`, and reverting commit `ae31937`; latest remote tree matches `29e5625`.
