# Entity-granularity decision

## Decision

The current evidence does not justify claiming that every fused cluster is a verified book edition. Identity resolution creates candidate links from bibliographic similarities; the edition audit finds cases where linked records have distinct valid ISBNs and differences in date, format, publisher, or page count. Those differences warrant review but do not, individually, establish a false match or prove that the records are different editions. DBpedia's entity granularity is also uncertain.

For the final conceptual data model, use a **work–edition structure**: represent the intellectual work separately from one or more editions/manifestations linked to it. This is a modeling recommendation, not a description of the current implementation. The current identity-resolution and PyDI fusion results remain experimental outputs; this brief does not change or validate their clusters.

## Evidence from the 100-record sample

The sample was selected for feature coverage and stratification, not to estimate population error rates. Its source composition is 17 Amazon–DBpedia, 24 Goodreads–Amazon, 20 three-source, and 39 Goodreads–DBpedia clusters. Overlapping signals include 10 three-source clusters with three pairwise-disjoint valid ISBNs, 44 with observed year disagreement, 28 with format disagreement, and 67 with publisher-string disagreement. These are sample counts only; the sample is not statistically representative.

Distinct valid ISBNs are independent post-match review evidence. They can correspond to different editions, formats, or markets, but ISBN data can also be incomplete or incorrect. Different ISBNs do not prove different works or a false match; matching ISBNs would not by themselves prove identical editions either. Publication-date differences can reflect separate editions, differing date meanings, or source errors. Format and page-count differences are compatible with distinct manifestations, but labels and counts can vary by source. Publisher strings can name an imprint, parent company, or variant spelling.

Representative observations from the first-20 review illustrate the uncertainty:

- **“Assassin’s Quest” (cluster `cluster:amazon_id_13699`)** has matching title/author signals across Goodreads, Amazon, and DBpedia, but source dates of 2002, 1998, and 1997, different valid ISBNs for Amazon and DBpedia, an invalid Goodreads ISBN, and different formats/page counts. This is compatible with a shared work represented by multiple editions; the records and date meanings were not externally verified.
- **“Fool’s Assassin” (`cluster:amazon_id_15273`)** has matching title/author signals; Goodreads and DBpedia dates are in 2014 while Amazon's is 2015, the valid ISBNs differ, and Kindle and mass-market formats are reported. This suggests edition variation may be involved, but does not establish the exact relationships.
- **“The Ballad of Songbirds and Snakes” (`cluster:amazon_id_1544`)** has aligned title, author, and date fields, but distinct valid ISBNs and differing formats/page counts; Goodreads' raw identifier is not a valid ISBN. That pattern is compatible with multiple manifestations of one work.
- **“Because of Winn-Dixie” (`cluster:amazon_id_18873`)** has matching title, author, and page counts, but source dates range from Goodreads' ambiguous `08/06/01` to Amazon's 2009 date and DBpedia's month-precision `March 2000`; valid ISBNs differ. The local data cannot resolve what each date represents.

The broader audit queue contains 1,637 candidate clusters selected by shared normalized title and first-author surname plus at least one pair of disjoint valid ISBN sets. It is a review queue, not a set of confirmed errors. The 100-record sample does not establish population-wide identity accuracy.

## Implications for the current pipeline

Preserve the existing identity-resolution correspondences, Data Fusion notebook, and fused outputs as experimental results. Keep ISBN out of the matching features; use it only as independent post-match validation evidence, as in the audit. Do not treat audit risk categories as match decisions.

The fusion notebook declares an edition-level entity and applies PyDI fusers that select one value per fused attribute. That produces a single selected value, with source/provenance metadata, but cannot correct an incorrect identity link. Nor can a single value faithfully express legitimate work-to-edition variation. The target XSD defines single fields such as publication date, publisher, page count, format, and ISBN. The current `fused_books.csv` includes one column per fused attribute and provenance metadata, but no `isbn` column. A syntactically single-valued record therefore is not, by itself, evidence of a conflict-free real-world entity.

## Recommended conceptual data model

- **Work-level attributes:** work identity and shared bibliographic description, such as preferred work title and associated creators. Preserve alternate titles and contributor roles where available rather than flattening them into one string.
- **Edition/manifestation-level attributes:** ISBN identifiers (with identifier type and source), format, edition statement, publication date with its original precision, publisher/imprint, page count, language/translation, and links to the associated work.
- **Source-record provenance:** retain each source record ID, original value, source, and transformation/selection history. Distinguish source observations from normalized or fused values.
- **Uncertain links:** allow candidate, accepted, rejected, and unresolved links with evidence and provenance. Do not force a DBpedia resource into an edition or work role without supporting evidence.
- **Platform- and time-specific values:** model rating, rating count, and price with source/platform and observation time. These values are not stable work or edition attributes and should not be collapsed across sources without an explicit interpretation.

## Limitations and next steps

No external publisher, library, or catalog verification was performed for the reviewed clusters. DBpedia granularity cannot be assumed uniformly from the presence of an ISBN or date. The audit's 100 records are a deliberately stratified review sample, not a statistically representative accuracy estimate.

Future work should verify priority candidates against independent catalog or publisher records, recording the exact source and lookup date. That verification has not yet been completed. Afterward, the team can document which source links are supported at work level, edition level, or remain unresolved, and evaluate the conceptual model without rewriting the current experimental baseline prematurely.

## Sources inspected

- [Edition audit README](edition_audit_README.md), [summary](edition_audit_summary.md), [candidate table](edition_audit_candidates.csv), and [100-record sample](edition_audit_sample_100.csv).
- [Target schema](../../../../schema%20mapping/target_neu(1).xsd) and the `FUSE_ATTRS` / final strategy definitions in `data_fusion.ipynb`.
- Translated source records and final correspondence CSVs were consulted for the cited examples.
