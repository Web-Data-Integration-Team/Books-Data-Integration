# Comparison artifact versions

`final_v4/` is the authoritative completed comparison report and artifact set. It includes both development and test metric tables and records the selected fuser in each arm.

The report in `final_v4/` is the immutable as-run version whose checksum is recorded in its comparison manifest. A post-run clarification is available at [`../../../updated_docs_20261127/DATA_FUSION_BEFORE_AFTER_RESULTS_UPDATED.md`](../../../updated_docs_20261127/DATA_FUSION_BEFORE_AFTER_RESULTS_UPDATED.md); it does not change the results.

- the comparison-root CSVs are partial artifacts from an initial comparison-script exception; they are not a completed report.
- `final/`, `final_v2/`, and `final_v3/` are completed earlier comparisons, superseded by `final_v4/`.

The Baseline and Treatment arm outputs were not rerun while creating these comparison versions. Arm output hashes remain in each arm's `run_manifest.json`.
