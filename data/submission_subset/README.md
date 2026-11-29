# Submission data and reproducibility snapshot

This directory documents the data subset and frozen inputs needed to inspect and reproduce the project runs. It does not duplicate the main source datasets: those remain at the paths listed in `manifest.json`. The only data files copied here are the three historical correspondence CSVs required to distinguish the November 27 Data Fusion experiment from the newer root correspondence snapshot.

## Dataset scope and selection

- **Goodreads:** the complete project source file (`data/books_1.Best_Books_Ever.csv`, 52,478 records) and translated snapshot (`data/goodreads.xml`, 52,478 books). The source is the Best Books Ever dataset, DOI [10.5281/zenodo.4265096](https://doi.org/10.5281/zenodo.4265096).
- **Amazon:** the project subset (`data/amazon_books_subset.csv`, 40,000 records) and translated XML (`data/amazon.xml`, 40,000 books). `amazon_subset.py` documents how the 40,000-record top-rated selection is made from Amazon Reviews 2023 metadata: require title, author, and an ISBN, then order by `ratings_count` descending with ASIN as tie-break. ASIN is the source product identifier; `amazon_id` is a project-generated row ID. The separate `data/amazon_books_random.csv` is an alternate random sample, not the input used for this translated snapshot. The upstream ~14 GB `meta_Books.jsonl` source is not included or present in the project. The dataset authors state that they cannot assign a license; this package makes no representation that the Amazon data is cleared for redistribution.
- **DBpedia:** the project extraction (`data/dbpedia_book_data.xml`, 59,270 resources) and translated snapshot (`data/dbpedia.xml`, 59,270 books). The raw file includes DBpedia URIs; translated numeric IDs are snapshot-local and must be used with the matching XML snapshot. `dbpedia_books.py` documents the extraction procedure. Re-querying the live endpoint is not guaranteed to reproduce the same snapshot.

The relevant source identifiers are Goodreads `bookId`, Amazon ASIN (alongside generated `amazon_id`), and DBpedia URI (alongside translated `dbpedia_id`). The translated XML and source snapshots are the canonical inputs for exact reruns; do not regenerate them from live sources for a comparison run.

## Frozen Identity Resolution and Data Fusion inputs

`frozen_correspondences/` contains the exact three CSV blobs used by the November 27 Data Fusion experiment. Their SHA-256 values were checked against that run's frozen-input manifest before copying from Git commit `fde6f252b56068ab963f9f9d2c68ca62e73eabdf`:

- Goodreads–Amazon: 3,763 pairs
- Goodreads–DBpedia: 7,085 pairs
- Amazon–DBpedia: 2,228 pairs
- **Total: 13,076 pairs**

These are deliberately separate from the current root files in `data/correspondences/`, which contain 13,340 pairs. The experiment's 48-entity truth file is `gold_standard/fusion/fusion_evaluation_set.xml`. Its development/test assignments and the source/run hashes are recorded in the experiment manifests under `data/output/normalization_before_after/reproduced_20261127/`.

The root `data/output/data_fusion/fused_books.csv` currently contains **138,922 records**. The November 27 experiment manifest describes 139,147 connected groups for its 13,076-pair frozen snapshot; this is a different run input, not the row count of the current root CSV. The current report draft has an outdated root-output count and must be corrected before final submission.

## Reproduction

1. Use the source/translated snapshots and pinned configuration hashes listed in `manifest.json` and the experiment-specific manifests.
2. For the November 27 Data Fusion experiment, use the CSVs under `frozen_correspondences/`, not the newer root correspondence files. The historical runner configs point at the root paths and will reject the current 13,340-pair files by hash. Reproduce in a disposable copy with these frozen CSVs installed at the expected relative paths; do not overwrite the main checkout's correspondences.
3. For the Identity Resolution experiment, use the saved label CSVs and split manifest in the listed experiment directory. Test labels are project reference labels and are not all accompanied by independent catalogue URLs and lookup dates.
4. `amazon_subset.py` is the existing subset-generation script. Regeneration requires the upstream raw metadata source and its dependencies; the raw ~14 GB input is not bundled. Use the committed 40,000-record subset for exact project reproduction.

## Integrity checks

From the repository root, verify the listed files with:

```bash
shasum -a 256 -c data/submission_subset/SHA256SUMS.txt
```

Machine-readable byte sizes, row/record counts, and hashes are in `manifest.json`. The source and output files referenced there are already in their project locations; this folder adds metadata and the frozen correspondence copies only.
