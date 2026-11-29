#!/usr/bin/env python3
"""Verify and compare completed Baseline/Treatment Data Fusion arms."""
from __future__ import annotations

import ast
import hashlib
import json
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_arm(name):
    folder = HERE / name
    manifest_path = folder / "run_manifest.json"
    if not manifest_path.is_file(): raise SystemExit(f"Missing {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("status") != "completed": raise SystemExit(f"Arm is not complete: {name}")
    expected = manifest["outputs_sha256"]
    actual = {p.name for p in folder.iterdir() if p.is_file() and p.name != "run_manifest.json"}
    if actual != set(expected): raise SystemExit(f"Artifact inventory mismatch for {name}: {actual ^ set(expected)}")
    for rel, digest in expected.items():
        if sha(folder / rel) != digest: raise SystemExit(f"Artifact hash mismatch: {name}/{rel}")
    return manifest


def parse_cell(value):
    if pd.isna(value): return None
    s = str(value)
    if s.startswith(("[", "(", "{")):
        try: return ast.literal_eval(s)
        except (ValueError, SyntaxError): pass
    return s


def stable_key(row):
    sources = parse_cell(row["_fusion_sources"])
    if not isinstance(sources, (list, tuple, set)):
        raise SystemExit("Fused output lacks parseable _fusion_sources provenance")
    return tuple(sorted(str(x) for x in sources))


def main():
    base = verify_arm("baseline")
    treat = verify_arm("treatment")
    if base["input_hashes"] != treat["input_hashes"]: raise SystemExit("Arms used different inputs")
    if base["dev_ids"] != treat["dev_ids"] or base["test_ids"] != treat["test_ids"]:
        raise SystemExit("Arms used different evaluation split IDs")
    if base["correspondence_rows"] != treat["correspondence_rows"]: raise SystemExit("Correspondence counts differ")
    bdir, tdir, cdir = HERE / "baseline", HERE / "treatment", HERE / "comparison" / "final_v4"
    cdir.mkdir(parents=True, exist_ok=False)
    b, t = pd.read_csv(bdir / "fused_books.csv", low_memory=False), pd.read_csv(tdir / "fused_books.csv", low_memory=False)
    b["stable_group"] = b.apply(stable_key, axis=1); t["stable_group"] = t.apply(stable_key, axis=1)
    if b.stable_group.duplicated().any() or t.stable_group.duplicated().any():
        raise SystemExit("Fused group provenance is not unique in an arm")
    bm, tm = b.set_index("stable_group", drop=False), t.set_index("stable_group", drop=False)
    if set(bm.index) != set(tm.index): raise SystemExit("Fusion group memberships differ between arms")
    diagnostic_cols = {"_id", "_fusion_sources", "_fusion_source_datasets", "_fusion_confidence", "_fusion_metadata", "id", "stable_group"}
    attr_cols = [c for c in b.columns if c in t.columns and c not in diagnostic_cols]
    diagnostic_differences = Counter()
    differences = []
    for key in bm.index:
        for attr in attr_cols:
            bv, tv = parse_cell(bm.at[key, attr]), parse_cell(tm.at[key, attr])
            if bv != tv:
                differences.append({"source_record_ids": " | ".join(key), "baseline_id": bm.at[key, "id"],
                                   "treatment_id": tm.at[key, "id"], "attribute": attr,
                                   "baseline_value": bv, "treatment_value": tv})
        for attr in ("_fusion_confidence", "_fusion_metadata"):
            if attr in bm.columns and attr in tm.columns and parse_cell(bm.at[key, attr]) != parse_cell(tm.at[key, attr]):
                diagnostic_differences[attr] += 1
    diff_df = pd.DataFrame(differences, columns=["source_record_ids", "baseline_id", "treatment_id", "attribute", "baseline_value", "treatment_value"])
    diff_df.to_csv(cdir / "fused_value_differences.csv", index=False)
    bp, tp = pd.read_csv(bdir / "predictions_test.csv"), pd.read_csv(tdir / "predictions_test.csv")
    join = bp.merge(tp, on=["eval_id", "attribute"], suffixes=("_baseline", "_treatment"), validate="one_to_one")
    if len(join) != len(bp) or len(join) != len(tp): raise SystemExit("Test prediction inventories differ")
    join["prediction_changed"] = join["predicted_baseline"].map(parse_cell) != join["predicted_treatment"].map(parse_cell)
    join.to_csv(cdir / "test_prediction_comparison.csv", index=False)
    bmets = pd.read_csv(bdir / "custom_metrics_test.csv")
    tmets = pd.read_csv(tdir / "custom_metrics_test.csv")
    metrics = bmets.merge(tmets, on="attribute", suffixes=("_baseline", "_treatment"), validate="one_to_one")
    metrics.to_csv(cdir / "custom_metrics_comparison.csv", index=False)
    bdev, tdev = pd.read_csv(bdir / "custom_metrics_development.csv"), pd.read_csv(tdir / "custom_metrics_development.csv")
    dev_metrics = bdev.merge(tdev, on="attribute", suffixes=("_baseline", "_treatment"), validate="one_to_one")
    dev_metrics.to_csv(cdir / "custom_metrics_development_comparison.csv", index=False)
    bstrategy, tstrategy = base["final_strategy"], treat["final_strategy"]
    if len(bstrategy) != len(tstrategy): raise SystemExit("Final strategy attribute inventories differ")
    strategy_rows = []
    for x, y in zip(bstrategy, tstrategy):
        if x["attribute"] != y["attribute"]: raise SystemExit("Final strategy attribute order differs")
        strategy_rows.append({"attribute": x["attribute"], "baseline_function": x["function"],
                              "baseline_trust_order": x["trust_order"], "treatment_function": y["function"],
                              "treatment_trust_order": y["trust_order"],
                              "same_selected_strategy": x["function"] == y["function"] and x["trust_order"] == y["trust_order"]})
    strategies = pd.DataFrame(strategy_rows)
    strategies.to_csv(cdir / "selected_strategy_comparison.csv", index=False)
    pyb = json.loads((bdir / "pydi_metrics_test.json").read_text())
    pyt = json.loads((tdir / "pydi_metrics_test.json").read_text())
    summary = {
        "experiment": "new Data Fusion normalization comparison; fixed correspondence groups; not historical reproduction",
        "same_input_hashes": base["input_hashes"] == treat["input_hashes"],
        "same_evaluation_split": base["dev_ids"] == treat["dev_ids"] and base["test_ids"] == treat["test_ids"],
        "same_fusion_group_keys": True, "fused_rows_baseline": len(b), "fused_rows_treatment": len(t),
        "fused_attribute_value_changes": len(diff_df), "test_prediction_rows": len(join),
        "test_predictions_changed": int(join.prediction_changed.sum()),
        "fused_value_changes_by_attribute": dict(Counter(diff_df.attribute)) if len(diff_df) else {},
        "internal_fusion_metadata_changes_by_field": dict(diagnostic_differences),
        "baseline_custom_metrics": pd.read_csv(bdir / "custom_metrics_test.csv").to_dict(orient="records"),
        "treatment_custom_metrics": pd.read_csv(tdir / "custom_metrics_test.csv").to_dict(orient="records"),
        "baseline_pydi_metrics": pyb, "treatment_pydi_metrics": pyt,
        "baseline_selected_strategies": base["selected_development_strategies"],
        "treatment_selected_strategies": treat["selected_development_strategies"],
        "baseline_final_strategy": base["final_strategy"], "treatment_final_strategy": treat["final_strategy"],
        "final_strategy_identical": bool(strategies.same_selected_strategy.all()),
        "baseline_manifest_sha256": sha(bdir / "run_manifest.json"),
        "treatment_manifest_sha256": sha(tdir / "run_manifest.json"),
        "comparison_script_sha256": sha(Path(__file__)),
    }
    changed_attrs = Counter(diff_df.attribute) if len(diff_df) else Counter()
    tracked_attrs = ["title", "publisher", "publication_date", "page_count", "authors_author"]
    title_examples = diff_df[diff_df.attribute == "title"].head(4)
    date_examples = diff_df[diff_df.attribute == "publication_date"].head(4)
    def md_cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")
    example_lines = ["| Attribute | Source record IDs in group | Baseline fused value | Treatment fused value |",
                     "|---|---|---|---|"]
    for _, row in title_examples.iterrows():
        example_lines.append(f"| title | {md_cell(row.source_record_ids)} | {md_cell(row.baseline_value)} | {md_cell(row.treatment_value)} |")
    for _, row in date_examples.iterrows():
        example_lines.append(f"| publication_date | {md_cell(row.source_record_ids)} | {md_cell(row.baseline_value)} | {md_cell(row.treatment_value)} |")
    (cdir / "comparison_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    lines = [
        "# Data Fusion Normalization Experiment Results",
        "",
        "This is a new experiment, not a reproduction of the missing historical isolated run. It holds the source XML, correspondence files, evaluation XML, record grouping, attribute scope, strategy grid, trust settings, and evaluator constant. It compares the legacy normalization implementation from `fde6f25` with the active shared helpers. Correspondences are fixed, so these results measure Data Fusion behavior only; they do not measure Identity Resolution improvement.",
        "",
        "## Frozen design",
        "",
        "Both arms use the exact 13,076 correspondence pairs and the same 48 evaluation records split deterministically into 24 development and 24 test IDs. Each arm chooses among the same strategy grid using development tolerant accuracy only; tie-breaking follows the notebook's candidate order. Thus selected per-attribute fusion strategies may differ by arm, but no test labels select a strategy. `series` is excluded in both, matching the active notebook. See `manifests/frozen_inputs_and_split.json` and arm configs for hashes and exact IDs.",
        "",
        "## Custom strict/tolerant results (held-out test)",
        "",
        "The custom evaluator reports correct values / evaluated gold values. Strict and tolerant definitions follow the current Data Fusion source. This is a value-level attribute accuracy, not Identity Resolution precision/recall/F1.",
        "",
        metrics.to_markdown(index=False),
        "",
        "## Development results (used for strategy selection)",
        "",
        "Development labels were used only to choose strategy candidates. These values are not held-out test results.",
        "",
        dev_metrics.to_markdown(index=False),
        "",
        "## Selected final fusion strategies",
        "",
        "The two arms selected the following strategies using their development grids. This table names the normalization arm separately from its selected fuser:",
        "",
        strategies.to_markdown(index=False),
        "",
        "## PyDI evaluator (reported separately)",
        "",
        f"Baseline: overall {pyb.get('overall_accuracy')} ({pyb.get('total_correct')}/{pyb.get('total_evaluations')} attribute evaluations; {pyb.get('num_evaluated_records')} records; macro {pyb.get('macro_accuracy')}). Treatment: overall {pyt.get('overall_accuracy')} ({pyt.get('total_correct')}/{pyt.get('total_evaluations')} attribute evaluations; {pyt.get('num_evaluated_records')} records; macro {pyt.get('macro_accuracy')}). See per-arm `pydi_metrics_test.json`; this PyDI denominator is kept separate from the custom evaluator table.",
        "",
        "## Output differences and structure",
        "",
        f"Stable provenance groups are identical across arms. The fused outputs contain {len(b):,} rows in Baseline and {len(t):,} in Treatment; {len(diff_df):,} substantive/raw attribute values differ: {dict(Counter(diff_df.attribute)) if len(diff_df) else {}}. Internal fusion confidence/metadata changes are reported separately in `comparison_summary.json`: {dict(diagnostic_differences)}. In the 119 custom test entity-attribute predictions, {int(join.prediction_changed.sum())} literal predictions differ; inspect the prediction comparison because representation-only year changes can still score identically. See `fused_value_differences.csv` and `test_prediction_comparison.csv`. Per-arm `structural_validation.json` checks non-null/unique output IDs and exact-once source-record references.",
        "",
        "Changed values in the five scored fields (title, publisher, publication date, page count, authors): " + ", ".join(f"`{a}` {changed_attrs.get(a, 0):,}" for a in tracked_attrs) + ". The differences are concentrated in normalized title outputs and year-only publication-date outputs; the final selected publisher strategy was source-trust preference, so publisher token grouping did not affect the final fused publisher values.",
        "",
        "Representative fused-value changes (raw source strings and provenance remain available in the arm CSVs):",
        "",
        *example_lines,
        "",
        "## Interpretation limits",
        "",
        "The 48-item evaluation set is used as supplied; its truth provenance is not independently revalidated here. Fixed correspondences isolate fusion from matching, but inherited identity errors can still affect fused groups. The candidate grid is selected on the small 24-entity development partition, so strategy choices are uncertain. The tolerant evaluator uses shared current comparison helpers for both arms, including publisher comparison, so normalization differences in fused values are assessed under one common scoring rule. The Baseline publisher vote retains the legacy empty-key fallback behavior; the Treatment uses the current shared normalizer and current vote grouping exactly as implemented. `publisher_vote` was in the development grid but was not selected in either arm, so publisher token grouping did not determine the final fused publisher values. All 24 publication-date test outputs differ in representation (full source date versus year-only) while both correctly match the year-level truth; this is a normalization effect, not a score gain. Changed fused title examples are observations from fixed clusters, not independently verified title judgments; some are visibly concerning and merit identity/title review before making a quality claim.",
        "",
        "## Reproducibility",
        "",
        "See `baseline/run_manifest.json`, `treatment/run_manifest.json`, and `manifests/frozen_inputs_and_split.json` for input, code, config, runtime, split, and output hashes. Arm output directories contain the full fused CSV, strategy grid/selection, predictions, custom metrics, PyDI metrics, error rows, debug log, and structural checks.",
    ]
    report = cdir / "DATA_FUSION_BEFORE_AFTER_RESULTS.md"
    report.write_text("\n".join(lines) + "\n")
    # Hash the comparison artifacts after the report is complete; manifest itself is excluded.
    files = {p.name: sha(p) for p in cdir.iterdir() if p.is_file() and p.name != "comparison_manifest.json"}
    comp_manifest = {"status": "completed", "summary": summary, "outputs_sha256": files}
    (cdir / "comparison_manifest.json").write_text(json.dumps(comp_manifest, indent=2, ensure_ascii=False) + "\n")
    print(f"Comparison report: {report}")
    print(f"Baseline/Treatment changed test predictions: {int(join.prediction_changed.sum())}/{len(join)}")


if __name__ == "__main__":
    main()
