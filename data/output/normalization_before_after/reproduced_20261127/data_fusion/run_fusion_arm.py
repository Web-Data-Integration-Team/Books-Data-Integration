#!/usr/bin/env python3
"""Run one frozen arm of the new isolated Data Fusion normalization experiment."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import logging
import math
import re
import time
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import PyDI.fusion as pf
from PyDI.fusion import (DataFusionEngine, DataFusionEvaluator, DataFusionStrategy,
                         longest_string, prefer_higher_trust, tokenized_match, union)
from PyDI.io import load_xml

import sys
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from book_normalization import normalize_main_title, normalize_publication_year
from publisher_normalization import normalize_publisher, pub_jaccard, pub_tokens

NAMES = ["goodreads", "amazon", "dbpedia"]
PAIRS = [("goodreads", "amazon"), ("goodreads", "dbpedia"), ("amazon", "dbpedia")]
STRING_ATTRS = ["title", "publisher", "publication_date", "format", "language"]
NUMERIC_ATTRS = ["page_count", "rating", "ratings_count", "price"]
LIST_ATTRS = ["authors_author"]
FUSE_ATTRS = STRING_ATTRS + LIST_ATTRS + NUMERIC_ATTRS
EVAL_ATTRS = ["title", "authors_author", "publisher", "publication_date", "page_count"]
DATE_ATTRS = ["publication_date"]
NUMERIC_TOL = {"page_count": 0.02}
PRIOR_TRUST = {"goodreads": 1.0, "amazon": 1.0, "dbpedia": 1.0}
DATASET_DATE = {"goodreads": 2020, "amazon": 2023, "dbpedia": 2026}
DEFAULT_ORDER = ("amazon", "goodreads", "dbpedia")
FIXED = {"rating": ("median",), "ratings_count": ("median",), "price": ("prefer_higher_trust",),
         "language": ("prefer_higher_trust",), "format": ("prefer_higher_trust",)}
OTHER_ATTRS = {
    "genres_genre": ("prefer_higher_trust", ("goodreads", "amazon", "dbpedia")),
    "edition": ("prefer_higher_trust", ("amazon", "goodreads", "dbpedia")),
    "awards_award": ("prefer_higher_trust", ("goodreads", "amazon", "dbpedia")),
}
CANDIDATES = {
    "title": [("longest_string",), ("shortest_string",), ("voting", "vote"), ("prefer_higher_trust",)],
    "authors_author": [("union",), ("intersection",), ("intersection_k_sources",), ("prefer_higher_trust",)],
    "publisher": [("longest_string",), ("voting", "vote"), ("prefer_higher_trust",), ("publisher_vote",)],
    "publication_date": [("voting", "vote"), ("earliest",), ("most_recent",), ("prefer_higher_trust",)],
    "page_count": [("median", "median_value"), ("average", "mean"), ("maximum", "max_value"),
                   ("minimum", "min_value"), ("voting", "vote"), ("prefer_higher_trust",)],
    "format": [("longest_string",), ("voting", "vote"), ("prefer_higher_trust",)],
}
ORDERS = list(itertools.permutations(NAMES))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_default(x):
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating,)): return None if not math.isfinite(float(x)) else float(x)
    if isinstance(x, (np.ndarray,)): return x.tolist()
    if isinstance(x, (set, tuple)): return list(x)
    if pd.isna(x): return None
    return str(x)


def is_null(v):
    if isinstance(v, (list, tuple, set)):
        return len(v) == 0
    if v is None:
        return True
    try:
        if pd.isna(v): return True
    except (TypeError, ValueError):
        pass
    return str(v).strip() in ("", "nan", "<NA>", "None")


def to_list(v):
    if isinstance(v, (list, tuple, set)):
        out = [str(x).strip() for x in v if not is_null(x)]
    elif is_null(v):
        out = []
    else:
        out = [str(v).strip()]
    return out or None


AUTHOR_ROLES = {"goodreads author", "author", "writer", "pseudonym", "creator"}
PAREN = re.compile(r"\s*\(([^()]*)\)\s*")
JOINED = re.compile(r"\s+(?:and|&)\s+")


def split_joined(name):
    parts = JOINED.split(name)
    return parts if len(parts) > 1 and all(len(p.split()) >= 2 for p in parts) else [name]


def clean_authors(names, source):
    if not isinstance(names, list): return names
    out, contributors = [], []
    for x in names:
        x = re.sub(r"\s+", " ", str(x)).strip()
        if not x or (x.endswith(")") and "(" not in x): continue
        notes = [m.lower().strip() for m in re.findall(r"\(([^()]*)\)", x)]
        if source == "goodreads" and not all(n in AUTHOR_ROLES or "author" in n for n in notes):
            contributors.append(PAREN.sub(" ", x).strip())
            continue
        if any(re.search(r"\b(novel|novella|book)\b", n) for n in notes): continue
        out.extend(split_joined(PAREN.sub(" ", x).strip()))
    if not out: out = contributors
    seen, result = set(), []
    for x in out:
        if x.lower() not in seen:
            seen.add(x.lower()); result.append(x)
    return result or None


def tokens(v):
    if isinstance(v, (list, tuple, set)): v = " ".join(str(x) for x in v)
    s = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode().lower()
    return set(re.sub(r"[^a-z0-9 ]", " ", s).split())


def tok_jaccard(a, b):
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / len(ta | tb) if (ta | tb) else 1.0


def strict_equal(a, b):
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return {str(x).strip().lower() for x in (a or [])} == {str(x).strip().lower() for x in (b or [])}
    try: return float(a) == float(b)
    except (TypeError, ValueError): return str(a).strip().lower() == str(b).strip().lower()


def relative_tolerance_match(fused_value, expected_value, tolerance=0.02):
    if is_null(fused_value) or is_null(expected_value):
        return is_null(fused_value) and is_null(expected_value)
    try: f, e = float(fused_value), float(expected_value)
    except (TypeError, ValueError): return False
    return abs(f - e) <= tolerance * abs(e)


def publisher_match(fused_value, expected_value, threshold=0.8):
    if is_null(fused_value) or is_null(expected_value):
        return is_null(fused_value) and is_null(expected_value)
    return pub_jaccard(fused_value, expected_value) >= threshold


def publication_year_match(fused_value, expected_value, **kwargs):
    if is_null(fused_value) or is_null(expected_value):
        return is_null(fused_value) and is_null(expected_value)
    a, b = normalize_publication_year(fused_value), normalize_publication_year(expected_value)
    return a is not None and a == b


def similar_values(a, b, attr, thr=0.8):
    if attr in NUMERIC_ATTRS:
        return relative_tolerance_match(a, b, NUMERIC_TOL[attr]) if attr in NUMERIC_TOL else strict_equal(a, b)
    if attr == "publisher": return publisher_match(a, b, thr)
    if attr in DATE_ATTRS: return publication_year_match(a, b)
    return tok_jaccard(a, b) >= thr


# Exact legacy Data Fusion normalization from notebook source at commit fde6f25.
TRAIL_PAREN = re.compile(r"\s*\([^()]*\)\s*$")
TRAIL_GENRE = re.compile(r"\s*:\s*an? (novel|thriller|memoir|mystery|romance|novella)\b.*$", re.I)
LEGACY_PUB_STOP = {"books", "book", "publishing", "publishers", "publisher", "publications", "publication", "press", "pr",
                   "inc", "ltd", "llc", "limited", "co", "company", "corp", "corporation", "group", "pvt", "verlag",
                   "uk", "usa", "us", "the", "and", "sons"}


def legacy_clean_title(v):
    if not isinstance(v, str): return v
    s = v.strip()
    while True:
        t = TRAIL_GENRE.sub("", TRAIL_PAREN.sub("", s)).strip()
        if t == s or not t: break
        s = t
    return s


def legacy_pub_tokens(v):
    s = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", " ", s).replace("&", " and ").replace("'", "").replace(".", " ")
    s = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()
    s = re.sub(r"\b([a-z])\s(?=[a-z]\b)", r"\1", s)
    toks = set(s.split())
    return (toks - LEGACY_PUB_STOP) or toks


def publisher_vote_factory(mode):
    def publisher_vote(values, sources=None, source_datasets=None, trust_map=None, **kwargs):
        sources = sources or [None] * len(values)
        pairs = [(v, (source_datasets or {}).get(s)) for v, s in zip(values, sources) if not is_null(v)]
        if not pairs: return None, 0.0, {"reason": "no_valid_values"}
        clusters = {}
        for v, ds in pairs:
            key = (" ".join(sorted(legacy_pub_tokens(v))) if mode == "baseline" else normalize_publisher(v))
            clusters.setdefault(key, []).append((v, ds))
        trust = trust_map or {}
        key, members = max(clusters.items(), key=lambda kv: (len(kv[1]), max(trust.get(ds, 0) for _, ds in kv[1])))
        spellings = Counter(v for v, _ in members)
        value = max(spellings, key=lambda v: (spellings[v], len(str(v))))
        return value, len(members) / len(pairs), {"normalized_key": key, "clusters": len(clusters), "votes": len(members)}
    publisher_vote.__name__ = "publisher_vote"
    return publisher_vote


def load_sources(mode):
    data = {}
    source_of = {}
    for name in NAMES:
        df = load_xml(ROOT / "data" / f"{name}.xml", name=name)
        df.attrs["source"] = name
        # Same current attribute scope in both arms: series retained in source XML, excluded from fusion.
        df.drop(columns=["series"], errors="ignore", inplace=True)
        for c in FUSE_ATTRS:
            if c not in df.columns: df[c] = None
        for c in NUMERIC_ATTRS: df[c] = pd.to_numeric(df[c], errors="coerce")
        df["authors_author"] = df["authors_author"].map(to_list)
        df["authors_raw"] = df["authors_author"]
        df["authors_author"] = df["authors_author"].map(lambda v: clean_authors(v, name))
        df["title_raw"] = df["title"]
        if mode == "baseline":
            df["title"] = df["title"].map(legacy_clean_title)
            # Legacy source left publication_date unchanged.
        else:
            df["title"] = df["title"].map(lambda v: normalize_main_title(v, source=name))
            df["publication_date_raw"] = df["publication_date"]
            df["publication_date"] = df["publication_date"].map(normalize_publication_year)
        # Raw date provenance field is present in both arms and does not alter the fused publication_date.
        if "publication_date_raw" not in df:
            df["publication_date_raw"] = df["publication_date"]
        data[name] = df
        for rid in df.id.astype(str):
            if rid in source_of: raise RuntimeError(f"Duplicate cross-source ID: {rid}")
            source_of[rid] = name
    return data, source_of


def load_correspondences():
    result = []
    for a, b in PAIRS:
        c = pd.read_csv(ROOT / "data" / "correspondences" / f"{a}_{b}.csv")
        if "similarity" not in c: c["similarity"] = c["score"]
        result.append(c[["id1", "id2", "similarity"]])
    return result


def attach_eval_id(fused, expected_ids):
    out = fused.copy()
    out["eval_id"] = out["_fusion_sources"].apply(lambda s: next((x for x in s if x in expected_ids), None))
    return out


def trust_from_order(order):
    return {n: len(order) - i for i, n in enumerate(order)}


def publisher_vote_for(mode):
    return publisher_vote_factory(mode)


def build_functions(mode):
    pub_vote = publisher_vote_for(mode)
    custom = {"publisher_vote": pub_vote}
    def fn(*names):
        for name in names:
            f = custom.get(name) or getattr(pf, name, None)
            if f is not None: return f
        return None
    trust_aware = {prefer_higher_trust, pub_vote}
    return fn, trust_aware, pub_vote


def add_eval_functions(strategy):
    for attr in ["title", "authors_author", "format"]:
        strategy.add_evaluation_function(attr, tokenized_match, threshold=0.8)
    strategy.add_evaluation_function("publisher", publisher_match, threshold=0.8)
    strategy.add_evaluation_function("publication_date", publication_year_match)
    strategy.add_evaluation_function("page_count", relative_tolerance_match, tolerance=NUMERIC_TOL["page_count"])


def accuracy_table(fused, expected, require_all=False):
    frame = fused[fused.eval_id.notna()].drop_duplicates("eval_id").set_index("eval_id")
    truth = expected.set_index("id")
    rows, predictions = [], []
    for attr in EVAL_ATTRS:
        n = strict = tolerant = 0
        for eid, true in truth[attr].items():
            if is_null(true): continue
            if eid not in frame.index:
                if require_all: raise RuntimeError(f"Evaluation entity missing from fused output: {eid}")
                continue
            got = frame.at[eid, attr]
            s_ok = (not is_null(got)) and (similar_values(got, true, attr) if attr in DATE_ATTRS else strict_equal(got, true))
            t_ok = (not is_null(got)) and similar_values(got, true, attr, 0.8)
            n += 1; strict += int(s_ok); tolerant += int(t_ok)
            predictions.append({"eval_id": eid, "attribute": attr, "expected": true, "predicted": got,
                                "strict_correct": bool(s_ok), "tolerant_correct": bool(t_ok)})
        rows.append({"attribute": attr, "denominator": n, "strict_correct": strict,
                     "strict_accuracy": strict / n if n else None, "tolerant_correct": tolerant,
                     "tolerant_accuracy": tolerant / n if n else None,
                     "strict_errors": n - strict, "tolerant_errors": n - tolerant})
    total_n = sum(r["denominator"] for r in rows)
    rows.append({"attribute": "OVERALL", "denominator": total_n,
                 "strict_correct": sum(r["strict_correct"] for r in rows),
                 "strict_accuracy": sum(r["strict_correct"] for r in rows) / total_n,
                 "tolerant_correct": sum(r["tolerant_correct"] for r in rows),
                 "tolerant_accuracy": sum(r["tolerant_correct"] for r in rows) / total_n,
                 "strict_errors": total_n - sum(r["strict_correct"] for r in rows),
                 "tolerant_errors": total_n - sum(r["tolerant_correct"] for r in rows)})
    return pd.DataFrame(rows), pd.DataFrame(predictions)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    config_path = Path(args.config).resolve()
    cfg = json.loads(config_path.read_text())
    mode = cfg["normalization_mode"]
    if mode not in {"baseline", "treatment"}: raise SystemExit("Unknown normalization mode")
    out = Path(cfg["output_dir"]).resolve()
    if out.parent != Path(__file__).resolve().parent or out.name != mode:
        raise SystemExit("Output directory does not match this arm")
    if out.exists() and any(out.iterdir()): raise SystemExit(f"Refusing to overwrite existing arm output: {out}")
    out.mkdir(exist_ok=True)
    frozen_path = ROOT / cfg["frozen_manifest"]
    if sha(frozen_path) != cfg["frozen_manifest_sha256"]: raise SystemExit("Frozen input manifest hash mismatch")
    frozen = json.loads(frozen_path.read_text())
    for rel, expected in cfg["input_hashes"].items():
        p = ROOT / rel
        if not p.is_file() or sha(p) != expected: raise SystemExit(f"Input changed: {rel}")
    for rel, expected in cfg["source_hashes"].items():
        if rel == "baseline_notebook_commit": continue
        if rel == "baseline_notebook_sha256":
            import subprocess
            current = hashlib.sha256(subprocess.check_output(["git", "show", f"{cfg['source_hashes']['baseline_notebook_commit']}:data_fusion.ipynb"], cwd=ROOT)).hexdigest()
        elif rel == "experiment_runner":
            current = sha(Path(__file__))
        elif rel == "active_data_fusion_notebook": current = sha(ROOT / "data_fusion.ipynb")
        elif rel == "treatment_book_normalization": current = sha(ROOT / "book_normalization.py")
        elif rel == "treatment_publisher_normalization": current = sha(ROOT / "publisher_normalization.py")
        else: continue
        if current != expected: raise SystemExit(f"Source changed since freeze: {rel}")
    for key, wanted in (("dev_ids", frozen["evaluation"]["split"]["development_ids"]),
                        ("test_ids", frozen["evaluation"]["split"]["test_ids"])):
        if cfg[key] != wanted: raise SystemExit(f"Config split mismatch: {key}")
    log_path = out / "run.log"
    logging.basicConfig(level=logging.INFO, handlers=[logging.FileHandler(log_path), logging.StreamHandler()],
                        format="%(asctime)s %(levelname)s %(message)s", force=True)
    started = time.time()
    logging.info("Starting %s normalization arm", mode)
    dfs, source_of = load_sources(mode)
    corr_list = load_correspondences()
    corr_rows = sum(len(x) for x in corr_list)
    if corr_rows != 13076: raise RuntimeError(f"Expected 13,076 frozen pairs, got {corr_rows}")
    # This deliberately mirrors notebook cell 21. Gold values are normalized once with the active shared
    # evaluator convention, and are identical for both arms.
    eval_df = load_xml(ROOT / "gold_standard/fusion/fusion_evaluation_set.xml", name="fusion_gold")
    for c in NUMERIC_ATTRS:
        if c in eval_df: eval_df[c] = pd.to_numeric(eval_df[c], errors="coerce")
    if "authors_author" in eval_df: eval_df["authors_author"] = eval_df["authors_author"].map(to_list)
    eval_df["publication_date_raw"] = eval_df["publication_date"]
    eval_df["publication_date"] = eval_df["publication_date"].map(normalize_publication_year)
    if "title" in eval_df:
        eval_df["title_raw"] = eval_df["title"]
        eval_df["title"] = eval_df.apply(lambda r: normalize_main_title(r["title"], source=source_of.get(str(r["id"]))), axis=1)
    if set(eval_df.id.astype(str)) != set(cfg["dev_ids"]) | set(cfg["test_ids"]):
        raise RuntimeError("Evaluation IDs do not match the frozen split")
    eval_dev = eval_df[eval_df.id.astype(str).isin(cfg["dev_ids"])].reset_index(drop=True)
    eval_test = eval_df[eval_df.id.astype(str).isin(cfg["test_ids"])].reset_index(drop=True)
    fn, trust_aware, _ = build_functions(mode)
    for n, df in dfs.items():
        df.attrs["trust"] = PRIOR_TRUST[n]
        df.attrs["dataset_date"] = DATASET_DATE[n]
    expected_ids = set(eval_df.id.astype(str))
    grid_rows = []
    for attr, options in CANDIDATES.items():
        if attr not in eval_dev.columns: continue
        for pos, names in enumerate(options):
            f = fn(*names)
            if f is None: continue
            orders = ORDERS if f in trust_aware else [tuple(NAMES)]
            for order in orders:
                strategy = DataFusionStrategy(f"{attr}:{getattr(f, '__name__', 'f')}")
                strategy.add_attribute_fuser(attr, f, trust_map=trust_from_order(order)) if f in trust_aware else strategy.add_attribute_fuser(attr, f)
                quiet = logging.getLogger().level
                logging.getLogger().setLevel(logging.WARNING)
                try:
                    predicted = DataFusionEngine(strategy).run(datasets=[dfs[n] for n in NAMES], correspondences=corr_list, id_column="id")
                finally:
                    logging.getLogger().setLevel(quiet)
                predicted = attach_eval_id(predicted, expected_ids)
                metrics, _ = accuracy_table(predicted, eval_dev[["id"] + [a for a in EVAL_ATTRS if a in eval_dev.columns]])
                score = metrics.loc[metrics.attribute == attr]
                if score.empty: continue
                grid_rows.append({"attribute": attr, "function": names[0], "pos": pos,
                                  "order": list(order) if f in trust_aware else None,
                                  "trust_order": " > ".join(order) if f in trust_aware else "-",
                                  "strict_accuracy": float(score.iloc[0].strict_accuracy),
                                  "strict_correct": int(score.iloc[0].strict_correct),
                                  "strict_denominator": int(score.iloc[0].denominator),
                                  "tolerant_accuracy": float(score.iloc[0].tolerant_accuracy),
                                  "tolerant_correct": int(score.iloc[0].tolerant_correct),
                                  "tolerant_denominator": int(score.iloc[0].denominator)})
    grid = pd.DataFrame(grid_rows)
    grid.to_csv(out / "strategy_grid_dev.csv", index=False)
    chosen = {}
    selected_rows = []
    if not grid.empty:
        for attr, sub in grid.groupby("attribute", sort=False):
            best = sub.sort_values(["tolerant_accuracy", "pos"], ascending=[False, True], kind="stable").iloc[0]
            chosen[attr] = (best["function"], tuple(best["order"]) if isinstance(best["order"], list) else None)
            selected_rows.append({"attribute": attr, "function": best["function"],
                                  "trust_order": best["trust_order"], "dev_tolerant_correct": int(best["tolerant_correct"]),
                                  "dev_denominator": int(best["tolerant_denominator"]),
                                  "dev_tolerant_accuracy": float(best["tolerant_accuracy"])})
    strategy = DataFusionStrategy(f"Normalization_{mode}")
    strategy_rows = []
    for attr in FUSE_ATTRS:
        name, order = chosen.get(attr, (FIXED.get(attr, ("prefer_higher_trust",))[0], None))
        f = fn(name) or prefer_higher_trust
        if f in trust_aware:
            order = order or DEFAULT_ORDER
            strategy.add_attribute_fuser(attr, f, trust_map=trust_from_order(order))
        else:
            order = None
            strategy.add_attribute_fuser(attr, f)
        strategy_rows.append({"attribute": attr, "function": getattr(f, "__name__", name),
                              "trust_order": " > ".join(order) if order else "-",
                              "selection": "development grid" if attr in chosen else "fixed source rule"})
    for attr, (name, order) in OTHER_ATTRS.items():
        strategy.add_attribute_fuser(attr, fn(name), trust_map=trust_from_order(order))
        strategy_rows.append({"attribute": attr, "function": name, "trust_order": " > ".join(order), "selection": "fixed, no gold truth"})
    add_eval_functions(strategy)
    pd.DataFrame(selected_rows).to_csv(out / "selected_development_strategies.csv", index=False)
    pd.DataFrame(strategy_rows).to_csv(out / "final_fusion_strategy.csv", index=False)
    logging.info("Selected strategies: %s", strategy_rows)
    fused = DataFusionEngine(strategy, debug=True, debug_file=str(out / "fusion_debug.jsonl")).run(
        datasets=[dfs[n] for n in NAMES], correspondences=corr_list, id_column="id", include_singletons=True)
    fused.to_csv(out / "fused_books.csv", index=False)
    fused_eval = attach_eval_id(fused, expected_ids)
    test_eval = fused_eval[fused_eval.eval_id.astype(str).isin(cfg["test_ids"])].copy()
    if set(test_eval.eval_id.astype(str)) != set(cfg["test_ids"]):
        absent = sorted(set(cfg["test_ids"]) - set(test_eval.eval_id.astype(str)))
        raise RuntimeError(f"Final fusion omitted test evaluation entities: {absent}")
    dev_eval = fused_eval[fused_eval.eval_id.astype(str).isin(cfg["dev_ids"])].copy()
    dev_metrics, dev_predictions = accuracy_table(dev_eval, eval_dev[["id"] + [a for a in EVAL_ATTRS if a in eval_dev.columns]], require_all=True)
    test_metrics, test_predictions = accuracy_table(test_eval, eval_test[["id"] + [a for a in EVAL_ATTRS if a in eval_test.columns]], require_all=True)
    dev_metrics.to_csv(out / "custom_metrics_development.csv", index=False)
    test_metrics.to_csv(out / "custom_metrics_test.csv", index=False)
    dev_predictions.to_csv(out / "predictions_development.csv", index=False)
    test_predictions.to_csv(out / "predictions_test.csv", index=False)
    dev_predictions[~dev_predictions.tolerant_correct].to_csv(out / "tolerant_errors_development.csv", index=False)
    test_predictions[~test_predictions.tolerant_correct].to_csv(out / "tolerant_errors_test.csv", index=False)
    py = DataFusionEvaluator(strategy, debug=True, debug_file=str(out / "evaluation_debug.jsonl"),
                             fusion_debug_logs=str(out / "fusion_debug.jsonl"))
    py_metrics = py.evaluate(fused_df=attach_eval_id(fused, expected_ids), fused_id_column="eval_id",
                             expected_df=eval_test, expected_id_column="id")
    (out / "pydi_metrics_test.json").write_text(json.dumps(py_metrics, indent=2, default=json_default) + "\n")

    source_ids = {n: set(df.id.astype(str)) for n, df in dfs.items()}
    references = [str(x) for values in fused["_fusion_sources"] for x in values]
    counts = Counter(references)
    invalid_refs = sorted(set(references) - set(source_of := {rid: n for n, ids in source_ids.items() for rid in ids}))
    missing_refs = sorted(set(source_of) - set(references))
    duplicate_refs = sorted(x for x, c in counts.items() if c != 1)
    structural = {"fused_rows": len(fused), "id_column_present": "id" in fused,
                  "null_ids": int(fused.id.isna().sum()), "duplicate_fused_ids": int(fused.id.duplicated().sum()),
                  "source_reference_count": len(references), "unique_source_references": len(counts),
                  "missing_source_references": len(missing_refs), "unknown_source_references": len(invalid_refs),
                  "duplicate_source_references": len(duplicate_refs), "coverage_complete_exactly_once": not (missing_refs or invalid_refs or duplicate_refs),
                  "evaluation_entities_present": len(set(fused_eval.eval_id.dropna().astype(str)) & expected_ids)}
    (out / "structural_validation.json").write_text(json.dumps(structural, indent=2) + "\n")
    (out / "structural_validation_details.json").write_text(json.dumps({"missing_source_references": missing_refs,
          "unknown_source_references": invalid_refs, "duplicate_source_references": duplicate_refs}, indent=2) + "\n")
    if not structural["coverage_complete_exactly_once"]:
        logging.warning("Source-reference validation did not pass: %s", structural)
    elapsed = time.time() - started
    output_hashes = {p.name: sha(p) for p in out.iterdir() if p.is_file() and p.name != "run_manifest.json"}
    manifest = {"status": "completed", "normalization_mode": mode,
                "completed_utc": datetime.now(timezone.utc).isoformat(), "runtime_seconds": elapsed,
                "config_path": str(config_path.relative_to(ROOT)), "config_sha256": sha(config_path),
                "frozen_manifest_sha256": cfg["frozen_manifest_sha256"],
                "source_hashes": cfg["source_hashes"], "input_hashes": cfg["input_hashes"],
                "correspondence_rows": corr_rows, "dev_ids": cfg["dev_ids"], "test_ids": cfg["test_ids"],
                "selected_development_strategies": selected_rows, "final_strategy": strategy_rows,
                "custom_development_metrics": dev_metrics.to_dict(orient="records"),
                "custom_test_metrics": test_metrics.to_dict(orient="records"),
                "pydi_test_metrics": py_metrics, "structural_validation": structural,
                "outputs_sha256": output_hashes}
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2, default=json_default) + "\n")
    print(json.dumps({"mode": mode, "status": "completed", "runtime_seconds": elapsed,
                      "rows": len(fused), "test_metrics": test_metrics.to_dict(orient="records"),
                      "pydi_metrics": py_metrics, "structural_validation": structural}, indent=2, default=json_default))


if __name__ == "__main__":
    main()
