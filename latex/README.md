# LaTeX and report files

This directory preserves the original LNCS sample and the team's report contributions. Files are indexed here rather than moved, so existing relative paths, references, and teammate links continue to work.

## Current collaborative report

- `Report/final_report.tex` — current integrated working-draft source on the shared branch.
- `Report/final_report.pdf` — PDF included with that draft; consult `Report/WORKING_DRAFT_STATUS.md` for its page count and known open confirmations.
- `Report/AI_Declaration.tex` / `.pdf` — separate AI-use declaration.
- `Report/Division_of_Labor.tex` / `.pdf` — separate contribution statement.

These are working documents. The status note identifies remaining page-limit and team-confirmation work. Do not interpret their presence as final approval.

## Preserved sources and alternatives

- `Report/samplepaper.tex` is the latest teammate-provided LNCS source contribution, retained unchanged. It is not substituted for `final_report.tex`.
- `Report/final_integration_draft.tex` and `final_integration_draft.bib` are an earlier integrated version; `final_integration_notes.md` records its provenance and review history.
- `Report/final_integration_preserved_contributions.tex` is an archival compilation of preserved report contributions from the local working state; it is not the main report.
- `Report/readme.txt`, `llncs.cls`, `splncs04.bst`, `llncsdoc.pdf`, `fig1.eps`, and `history.txt` are the supplied/retained LNCS package materials.

## Build outputs

Existing PDFs and historical build artifacts are preserved as received. New LaTeX builds should direct auxiliary and PDF outputs to a separate build directory, for example:

```bash
mkdir -p /tmp/books-wdi-latex-build
cd latex/Report
latexmk -pdf -outdir=/tmp/books-wdi-latex-build final_report.tex
```

This avoids overwriting the checked-in report PDF and source directory artifacts. Adjust the output directory only after verifying LaTeX can resolve all source-relative figures and bibliography files.
