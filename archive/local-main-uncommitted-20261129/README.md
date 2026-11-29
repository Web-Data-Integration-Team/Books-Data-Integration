# Preserved local checkout differences — 2026-11-29

This archive preserves 121 files captured from the separate local Downloads checkout at `fde6f252b56068ab963f9f9d2c68ca62e73eabdf` and from the active report worktree, where their contents differed from the synchronized GitHub baseline used for this consolidation. It is deliberately not an active source tree and none of these files replace current files automatically.

## Contents and verification

- `ARCHIVE_MANIFEST.tsv` lists each captured source path, original byte length and SHA-256, archived path, archived byte length/hash, and provenance.
- `files/main-checkout/` preserves local-only or differing files at their original repository-relative paths.
- `files/current-worktree/` preserves the untracked `final_integration_preserved_contributions.tex` from the report worktree.
- Large source files were gzip-compressed to keep every Git object below the hosting provider's per-file size limit. For `.gz` entries, the manifest's `source_sha256` is the checksum of the decompressed original bytes; `archived_sha256` checks the gzip container itself.
- `EXCLUDED_GENERATED_FILES.tsv` inventories LaTeX build outputs intentionally not duplicated here. They remain in the originating working tree and were also covered by the external preservation backup.

From this directory, validate the archive by decompressing each `.gz` file in a temporary location and comparing the resulting size and SHA-256 with the corresponding `source_bytes` and `source_sha256` columns. Uncompressed entries can be checked directly. Do not restore over the active tree: compare first, then copy selected files to a separate review directory.

The Downloads checkout and its existing Git stashes were not modified by this archive operation. A separate external backup of its full file tree and Git metadata was also retained under `/private/tmp/Books-Data-Integration-consolidation-backup-20261129`.

## Important interpretation

This archive contains local audit documents, earlier notebook and output snapshots, and experiment artifacts that differ from the current GitHub branch. It preserves evidence of those differences; it does not mean every snapshot should be merged into the current project or reported as a current result. Use each file's provenance and experiment manifest. Compressed fused outputs, debug logs, score tables, and model snapshots are preserved as archival bytes, not installed as current project outputs.
