# Books Data Integration

University of Mannheim Web Data Integration group project (HWS 2026). The project integrates book metadata from Goodreads, an Amazon Books subset, and DBpedia through three phases: schema mapping and translation, Identity Resolution (IR), and Data Fusion (DF).

## Project status

This repository contains the team's current collaborative report draft and saved technical experiments. The report is not yet the final submission: see [`latex/Report/WORKING_DRAFT_STATUS.md`](latex/Report/WORKING_DRAFT_STATUS.md) for the known page-limit, contribution, and declaration confirmations. The latest teammate version of [`samplepaper.tex`](latex/Report/samplepaper.tex) is retained unchanged as a source contribution; it is not the integrated report entry point.

## Data and pipeline

The checked-in translated snapshots contain 52,478 Goodreads records, 40,000 selected Amazon records, and 59,270 DBpedia resources. Source and translated files are under [`data/`](data/). The Amazon upstream metadata file (~14 GB) is not included; see [`data/submission_subset/README.md`](data/submission_subset/README.md) for data provenance, licensing caveats, hashes, counts, and the frozen 13,076-pair correspondence snapshot used in the November 27 DF experiment.

The project workflow is:

1. **Schema Mapping and Translation:** MapForce mappings and helper UDFs are in [`schema mapping/`](schema%20mapping/), with the current target schema at [`schema mapping/target_neu(1).xsd`](schema%20mapping/target_neu%281%29.xsd). The translated XML snapshots are already in `data/`.
2. **Identity Resolution:** [`identity_resolution.ipynb`](identity_resolution.ipynb) contains the current IR workflow. Its saved root correspondence files are in [`data/correspondences/`](data/correspondences/) and its labels/evaluation material are in [`gold_standard/`](gold_standard/).
3. **Data Fusion:** [`data_fusion.ipynb`](data_fusion.ipynb) contains the DF workflow. The current root fused CSV is [`data/output/data_fusion/fused_books.csv`](data/output/data_fusion/fused_books.csv). The target XSD and the flat fused CSV do not currently form a validated XML output contract; consult the report's limitations before treating the CSV as XSD-conformant.

The current documented data counts and outputs belong to different snapshots. In particular, the current root correspondences contain 13,340 pairs, while the November 27 DF experiment used the separate 13,076-pair copies in `data/submission_subset/frozen_correspondences/`. Likewise, the current root fused CSV has 138,922 rows; the November 27 experiment reports 139,147 groups from its frozen inputs. Do not mix these figures.

## Repository guide

- `data/` — source, selected subsets, translated XML, current correspondences, and outputs.
- `data/submission_subset/` — machine-readable data manifest, hashes, and exact frozen DF correspondences.
- `gold_standard/` — project evaluation labels and truth files.
- `schema mapping/` — MapForce source mappings, UDFs, and target XSD.
- `identity_resolution.ipynb`, `data_fusion.ipynb` — primary project notebooks.
- `book_normalization.py`, `publisher_normalization.py`, `publisher_voting.py` — shared normalization and voting helpers.
- `tests/` — focused unit tests.
- `data/output/normalization_before_after/reproduced_20261127/` — independently documented November 27 IR and DF experiment configurations, scripts, manifests, results, and reports. The DF experiment holds correspondences fixed and therefore evaluates fusion behavior, not IR improvement. Its publisher-helper version is recorded in the run documentation and predates the subsequently aligned aggressive policy.
- `latex/Report/` — integrated report draft, separate AI Declaration and Division of Labor, Springer LNCS class files, original `samplepaper.tex`, and preserved earlier drafts. See [`latex/README.md`](latex/README.md) for navigation.
- `archive/local-main-uncommitted-20261129/` — hash-manifested preservation copy of files from the separate Downloads checkout that differ from this GitHub baseline. It is an archive, not an active source tree; see its README before restoring anything.

## Environment and tests

The pinned project environment is Python 3.12 with PyDI 0.2.1. Create/use a dedicated environment; do not install into the system or base Conda Python. From the repository root:

```bash
python3.12 -m venv .venv-pydi
. .venv-pydi/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

`requirements.txt` pins the runtime dependencies and `requirements-dev.txt` adds pytest. On macOS, use `source .venv-pydi/bin/activate` in zsh. Existing notebook kernels may need to be selected explicitly as `Books WDI PyDI (Python 3.12)` after registering the environment with Jupyter.

### Running notebooks

The notebooks contain cells that write correspondences, evaluation files, or fusion outputs. Review their paths and execution order before running. Do not rerun them against the shared checkout when you need to preserve saved team outputs; use an isolated copy/output directory and the frozen inputs/manifests documented for the relevant experiment. The November 27 experiment runners provide the controlled, hash-checked procedure for those saved comparisons; they are distinct from a full rerun of the interactive notebooks.

## Report and declarations

- Current integrated working draft: [`latex/Report/final_report.tex`](latex/Report/final_report.tex) and its compiled PDF [`latex/Report/final_report.pdf`](latex/Report/final_report.pdf).
- AI Declaration: [`latex/Report/AI_Declaration.tex`](latex/Report/AI_Declaration.tex) and [`latex/Report/AI_Declaration.pdf`](latex/Report/AI_Declaration.pdf).
- Division of Labor: [`latex/Report/Division_of_Labor.tex`](latex/Report/Division_of_Labor.tex) and [`latex/Report/Division_of_Labor.pdf`](latex/Report/Division_of_Labor.pdf).
- Earlier integrated report draft and associated notes remain at `latex/Report/final_integration_draft.tex`, `.bib`, and `final_integration_notes.md`.

The course's 12-page total limit and remaining team confirmations are documented in `WORKING_DRAFT_STATUS.md`; these files are shared drafts, not a declaration that all submission requirements are resolved.

## Known limitations

- DBpedia resources are not established to represent editions uniformly; edition/work identity remains uncertain.
- Evaluation truth does not have complete independent source citations and lookup dates for every value.
- The current flat fused CSV has missing values, list-valued fields, and provenance fields that the checked-in XSD does not represent consistently. Required ISBN/series treatment, list serialization, numeric ranges, and date precision need explicit output-contract decisions. No validated final XML is claimed.
- The source files and experiment manifests represent multiple snapshots; use the recorded hashes and paths rather than assuming root files match every historical run.
- The upstream Amazon metadata source is absent and redistribution permission is not established. Refer to the data-subset README and dataset terms before sharing data outside the project repository.

## Integrity checks

Verify the submission subset's recorded file hashes from the repository root with:

```bash
shasum -a 256 -c data/submission_subset/SHA256SUMS.txt
```

The experiment manifests record their own input, source, configuration, runtime, and output hashes. Do not modify a completed experiment artifact in place; create a new versioned output directory for any rerun.
