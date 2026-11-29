# New Data Fusion normalization comparison

This is a new, independently documented experiment. It is not an exact reproduction of the missing historical isolated Data Fusion run.

## Post-run documentation clarification

The checksum-preserved as-run reports remain in the experiment snapshot. Clarified copies that distinguish the run-time publisher helper from the subsequently aligned helper are in [`../../updated_docs_20261127/README.md`](../../updated_docs_20261127/README.md). The experiment manifests and recorded hashes are unchanged.

## Arms

- **Baseline:** legacy title cleanup and publisher voting-key logic recovered from `git show fde6f252b56068ab963f9f9d2c68ca62e73eabdf:data_fusion.ipynb`; publication dates remain in their source form.
- **Treatment:** the `book_normalization.py` title/year helpers and the `publisher_normalization.py` voting-key helper captured when this experiment ran. The as-run publisher helper SHA-256 was `524dbb9861947b8b55ffc39c1f24b9699b71554b3a390c4a757d9d6ffed02349`; the currently aligned helper is `eda9f6acb192dfb83ed6b3e4e654c2e34ce3eb9fe31cc2f37a17199d695b83b8`. These results do not evaluate the newly aligned publisher policy.

The loader, author cleanup, source XML, frozen correspondence files, union-find groups, evaluation values/split, candidate strategy grid, trust rules, fusion engine, and scoring code are shared. The current source's `series` exclusion is applied to both arms. Publisher source strings remain as supplied; only voting keys and the common tolerant evaluator use normalization.

## Frozen strategy and evaluation procedure

Each arm runs the same attribute strategy grid, with trust-aware functions tried under all six source-order permutations. The best development tolerant-accuracy row is selected per evaluated attribute; ties follow candidate position and then original permutation order. Attributes without labeled truth use the current notebook's fixed choices. This means an arm can select a different strategy from the other arm based on development data; test values do not select strategies. The grid, selected strategies, and final strategy are saved per arm.

The 48 supplied evaluation records are split deterministically using the notebook's seed 42 procedure (sort IDs, shuffle, first 24 development, remaining 24 test). Custom strict/tolerant accuracy follows the notebook definitions. PyDI's evaluator is reported separately with its own denominator. Fixed correspondences mean the experiment measures fusion behavior only, not Identity Resolution improvement.

## Frozen inputs and execution

`manifests/frozen_inputs_and_split.json` records hashes, row/record counts, the exact evaluation split and correspondence-component membership, and runtime versions. `manifests/baseline.json` and `manifests/treatment.json` differ only in `normalization_mode` and `output_dir`.

Run from the repository root with the project's local Python 3.12 PyDI environment:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-pydi/bin/python data/output/normalization_before_after/reproduced_20261127/data_fusion/run_fusion_arm.py --config data/output/normalization_before_after/reproduced_20261127/data_fusion/manifests/baseline.json
PYTHONDONTWRITEBYTECODE=1 .venv-pydi/bin/python data/output/normalization_before_after/reproduced_20261127/data_fusion/run_fusion_arm.py --config data/output/normalization_before_after/reproduced_20261127/data_fusion/manifests/treatment.json
PYTHONDONTWRITEBYTECODE=1 .venv-pydi/bin/python data/output/normalization_before_after/reproduced_20261127/data_fusion/compare_results.py
```

The runner refuses changed input/source/config hashes and non-empty arm output directories. It reads the frozen files in place and writes arm artifacts only beneath this experiment root. Existing notebook outputs, labels, and candidate files are not used as destinations or changed.

## Output layout

- `baseline/`: Baseline fused output, development grid, selected strategies, predictions, metrics, errors, logs, structural validation, and run manifest.
- `treatment/`: corresponding Treatment artifacts.
- `comparison/final_v4/`: authoritative development/test metrics, selected-strategy comparison, fused-value differences, test prediction differences, report, and comparison manifest.
- `manifests/`: frozen input/split record and both arm configs.

`comparison/` contains earlier comparison attempts. The root-level CSVs were left by a failed comparison-script attempt; `final/`, `final_v2/`, and `final_v3/` are completed but superseded reports. `final_v4/` is authoritative and adds development/test tables and the selected-strategy comparison. No arm was rerun to create these report versions.

Do not call the historical shared Data Fusion CSVs the output of this new experiment. The 48-item evaluation truth is used as supplied; its external evidence is not re-verified here.
