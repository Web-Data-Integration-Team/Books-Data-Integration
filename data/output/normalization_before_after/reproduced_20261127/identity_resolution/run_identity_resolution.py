#!/usr/bin/env python3
"""Run the newly registered, paired Identity Resolution normalization experiment.

Run from the repository root with the project's .venv-pydi Python. The script
never writes outside its own new output directory and fails if arm directories
already contain artifacts.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import os
import platform
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# This script must be launched from the repository root. Add only the project
# and experiment directories so the shared helpers and frozen baseline import
# do not depend on how a shell configures PYTHONPATH.
ROOT = Path.cwd().resolve()
EXP = ROOT / "data/output/normalization_before_after/reproduced_20261127/identity_resolution"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(EXP))

import joblib
import importlib.metadata
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit

from PyDI.io import load_xml
from PyDI.entitymatching import FeatureExtractor, GreedyOneToOneMatchingAlgorithm
from PyDI.entitymatching.base import BaseComparator
from PyDI.entitymatching.comparators import NumericComparator, StringComparator
from PyDI.entitymatching.evaluation import EntityMatchingEvaluator

import baseline_normalization as legacy
from book_normalization import normalize_main_title, normalize_publication_year
from publisher_normalization import normalize_publisher as shared_normalize_publisher


SRC_XML = {n: ROOT / f"data/{n}.xml" for n in ("goodreads", "amazon", "dbpedia")}
LABEL_FILES = {
    pair: [ROOT / f"gold_standard/{pair}_train.csv", ROOT / f"gold_standard/{pair}_test.csv"]
    for pair in ("goodreads_dbpedia", "amazon_dbpedia")
}
PAIRS = (("goodreads", "dbpedia"), ("amazon", "dbpedia"))
SEED = 42
TARGET_TEST = 0.15
TARGET_DEV = 0.15
THRESHOLD = 0.5
RF_PARAMS = {"n_estimators": 100, "max_depth": None, "class_weight": None, "random_state": SEED}
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "phd", "md", "dr", "ms", "mr", "mrs"}
HISTORICAL_BASELINE = "f7d9a688f7566190c1c8b18e52d3dfd4659814d0"
CURRENT_NOTEBOOK_COMMIT = "fde6f252b56068ab963f9f9d2c68ca62e73eabdf"
NORMALIZATION_SOURCE_FILES = [ROOT / "book_normalization.py", ROOT / "publisher_normalization.py"]
NOTEBOOK = ROOT / "identity_resolution.ipynb"
PLAN = EXP / "experiment_plan.md"
BASELINE_COPY = EXP / "baseline_normalization.py"
RUNNER_COPY = EXP / "run_identity_resolution.py"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


class BothPresent(BaseComparator):
    """Presence comparator copied from identity_resolution.ipynb cell 10."""
    def __init__(self, column):
        super().__init__(name=f"BothPresent({column})")
        self.column = column

    def compare(self, record1, record2):
        def ok(v):
            if isinstance(v, (list, tuple)):
                return len(v) > 0
            try:
                if v is None or pd.isna(v):
                    return False
            except (TypeError, ValueError):
                pass
            return str(v).strip() not in ("", "nan", "<NA>")
        return float(ok(record1.get(self.column)) and ok(record2.get(self.column)))


COMPARATORS = [
    StringComparator("title_clean", similarity_function="jaro_winkler"),
    StringComparator("title_clean", similarity_function="levenshtein"),
    StringComparator("title", similarity_function="jaccard", tokenization="word", preprocess=str.lower),
    StringComparator("title_after_colon", similarity_function="jaro_winkler"),
    StringComparator("first_author", similarity_function="jaro_winkler", preprocess=str.lower),
    StringComparator("authors_author", similarity_function="jaccard", tokenization="word",
                     preprocess=str.lower, list_strategy="best_match"),
    StringComparator("publisher_clean", similarity_function="jaccard", tokenization="word"),
    StringComparator("publisher_norm", similarity_function="jaccard", tokenization="word"),
    NumericComparator("year", method="absolute_difference", max_difference=10),
    NumericComparator("page_count", method="relative_difference", max_difference=0.5),
    StringComparator("format_clean", similarity_function="jaro_winkler"),
    StringComparator("language_clean", similarity_function="jaro_winkler"),
    BothPresent("year"), BothPresent("page_count"), BothPresent("publisher"), BothPresent("format"),
]
FEATURE_NAMES = [x.name for x in COMPARATORS]


def ascii_lower(v):
    import unicodedata
    return unicodedata.normalize("NFKD", v).encode("ascii", "ignore").decode().lower() if isinstance(v, str) else ""


def first_author(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    return re.sub(r"\(.*?\)", "", value).strip() if isinstance(value, str) else ""


def surname(value):
    value = re.sub(r"\(.*?\)", "", value or "").strip()
    if "," in value:
        words = re.sub(r"[^a-z ]", " ", ascii_lower(value.split(",")[0])).split()
        return words[-1] if words else ""
    words = [word for word in re.sub(r"[^a-z ]", " ", ascii_lower(value)).split() if word not in SUFFIXES]
    return words[-1] if words else ""


def prep_records(name: str, mode: str) -> pd.DataFrame:
    df = load_xml(SRC_XML[name], name=name, nested_handling="aggregate")
    for col in ["title", "authors_author", "publisher", "publication_date", "page_count", "language", "format"]:
        if col not in df:
            df[col] = None
    df["title_raw"] = df["title"]
    df["publication_date_raw"] = df["publication_date"]
    if mode == "before":
        df["title_clean"] = df["title"].map(legacy.clean_title)
        df["title_after_colon"] = df["title"].map(
            lambda t: legacy.clean_title(t.split(":", 1)[1]) if isinstance(t, str) and ":" in t else legacy.clean_title(t))
        # Exact historical cell-4 expression from f7d9a68.
        df["year"] = pd.to_numeric(df["publication_date"].astype("string").str[:4], errors="coerce")
        df["publisher_norm"] = df["publisher"].map(legacy.normalize_publisher)
    elif mode == "after":
        def cleaned_title(v):
            x = normalize_main_title(v, source=name)
            return re.sub(r"^(the|a|an) ", "", re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", ascii_lower(x))).strip())
        df["title_clean"] = df["title"].map(cleaned_title)
        df["title_after_colon"] = df["title"].map(
            lambda t: cleaned_title(t.split(":", 1)[1]) if isinstance(t, str) and ":" in t else cleaned_title(t))
        df["year"] = pd.to_numeric(df["publication_date"].map(normalize_publication_year), errors="coerce")
        df["publisher_norm"] = df["publisher"].map(shared_normalize_publisher)
    else:
        raise ValueError(f"Unknown normalization mode {mode}")
    df["first_author"] = df["authors_author"].map(first_author)
    df["author_surname"] = df["first_author"].map(surname)
    df["publisher_clean"] = df["publisher"].map(ascii_lower)
    df["format_clean"] = df["format"].map(ascii_lower)
    df["language_clean"] = df["language"].map(ascii_lower)
    for c in ("page_count",):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if df["id"].isna().any() or df["id"].duplicated().any():
        raise RuntimeError(f"{name}: source IDs are missing or duplicated")
    return df


def make_candidates(A: pd.DataFrame, B: pd.DataFrame) -> pd.DataFrame:
    """Current notebook's union: surname, title/title, title/after-colon, after-colon/title."""
    pairs: set[tuple[str, str]] = set()
    for ca, cb in (("author_surname", "author_surname"), ("title_clean", "title_clean"),
                   ("title_clean", "title_after_colon"), ("title_after_colon", "title_clean")):
        left = A.loc[A[ca].fillna("") != "", ["id", ca]].copy()
        right = B.loc[B[cb].fillna("") != "", ["id", cb]].copy()
        left.columns = ["id1", "key"]
        right.columns = ["id2", "key"]
        for block in left.merge(right, on="key", sort=True)[["id1", "id2"]].itertuples(index=False, name=None):
            pairs.add((str(block[0]), str(block[1])))
    return pd.DataFrame(sorted(pairs), columns=["id1", "id2"])


def id_rows_only(paths):
    """Read pair IDs without accessing label cells; used to create the split."""
    out = []
    for path in paths:
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            i1, i2 = header.index("id1"), header.index("id2")
            for row in reader:
                out.append((row[i1].strip(), row[i2].strip(), path.name))
    return out


def component_groups(rows):
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]
    def union(x, y):
        x, y = find(x), find(y)
        if x != y:
            parent[y] = x
    for left, right, _ in rows:
        union("L:" + left, "R:" + right)
    groups = {}
    for i, (left, right, _) in enumerate(rows):
        root = find("L:" + left)
        groups[i] = root
    return groups


def make_splits() -> dict[str, dict[tuple[str, str], str]]:
    """Group-disjoint, deterministic 70/15/15 split; reads IDs only, never labels."""
    all_assignments = {}
    for pair, paths in LABEL_FILES.items():
        rows = id_rows_only(paths)
        pair_keys = [(a, b) for a, b, _ in rows]
        if len(set(pair_keys)) != len(pair_keys):
            raise RuntimeError(f"Duplicate labeled pair across source files: {pair}")
        groups = component_groups(rows)
        group_ids = np.array([groups[i] for i in range(len(rows))], dtype=object)
        idx = np.arange(len(rows))
        test_split = GroupShuffleSplit(n_splits=1, test_size=TARGET_TEST, random_state=SEED)
        train_dev_idx, test_idx = next(test_split.split(idx, groups=group_ids))
        dev_fraction_of_remaining = TARGET_DEV / (1.0 - TARGET_TEST)
        dev_split = GroupShuffleSplit(n_splits=1, test_size=dev_fraction_of_remaining, random_state=SEED + 1)
        train_rel, dev_rel = next(dev_split.split(train_dev_idx, groups=group_ids[train_dev_idx]))
        train_idx, dev_idx = train_dev_idx[train_rel], train_dev_idx[dev_rel]
        assignment = {}
        for indices, label in ((train_idx, "train"), (dev_idx, "development"), (test_idx, "test")):
            for i in indices:
                assignment[pair_keys[i]] = label
        if len(assignment) != len(pair_keys):
            raise RuntimeError(f"Split failed to assign every pair in {pair}")
        for s1 in ("train", "development", "test"):
            for s2 in ("train", "development", "test"):
                if s1 >= s2:
                    continue
                ids1 = {x for (a, b), s in assignment.items() if s == s1 for x in (a, b)}
                ids2 = {x for (a, b), s in assignment.items() if s == s2 for x in (a, b)}
                if ids1 & ids2:
                    raise RuntimeError(f"Record-ID leakage across {s1}/{s2} for {pair}: {len(ids1 & ids2)}")
        all_assignments[pair] = assignment
    return all_assignments


def read_labels_for_pairs(pair: str, allowed: set[tuple[str, str]]) -> pd.DataFrame:
    """Only accesses label values for explicitly requested split pair IDs."""
    out = []
    for path in LABEL_FILES[pair]:
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            header = next(reader)
            i1, i2, il = header.index("id1"), header.index("id2"), header.index("label")
            for row in reader:
                key = (row[i1].strip(), row[i2].strip())
                if key not in allowed:
                    continue
                lab = row[il].strip().upper()
                if lab not in ("TRUE", "FALSE"):
                    raise RuntimeError(f"Unrecognized label {lab!r} for {pair} {key}")
                out.append({"id1": key[0], "id2": key[1], "label": lab == "TRUE"})
    if len(out) != len(allowed):
        raise RuntimeError(f"Missing labels for {pair}: expected {len(allowed)}, found {len(out)}")
    return pd.DataFrame(out)


def extract_features(A, B, pairs, labels=None):
    fe = FeatureExtractor(COMPARATORS)
    return fe.create_features(A, B, pairs[["id1", "id2"]], labels=labels, id_column="id")


def score_candidates(model, A, B, candidates, output: Path, test_pair_keys: set[tuple[str, str]]):
    fe = FeatureExtractor(COMPARATORS)
    test_scores = {}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id1", "id2", "score"])
        for start in range(0, len(candidates), 25000):
            chunk = candidates.iloc[start:start + 25000]
            feat = fe.create_features(A, B, chunk, id_column="id")
            if not set(FEATURE_NAMES).issubset(feat.columns):
                raise RuntimeError(f"PyDI feature columns differ; got {list(feat.columns)}")
            prob = model.predict_proba(feat[FEATURE_NAMES])[:, 1]
            output_rows = []
            for (id1, id2), score in zip(chunk[["id1", "id2"]].itertuples(index=False, name=None), prob):
                id1, id2, score = str(id1), str(id2), float(score)
                output_rows.append((id1, id2, f"{score:.12g}"))
                if (id1, id2) in test_pair_keys:
                    test_scores[(id1, id2)] = score
            writer.writerows(output_rows)
            if (start // 25000) % 10 == 0:
                logging.info("Scored %s / %s candidates", min(start + len(chunk), len(candidates)), len(candidates))
    scores = pd.read_csv(output)
    accepted = scores.loc[scores.score >= THRESHOLD, ["id1", "id2", "score"]]
    matched = GreedyOneToOneMatchingAlgorithm().cluster(accepted.reset_index(drop=True))
    return matched, test_scores


def evaluate(matched, labels, candidates, n_possible):
    positives = set(zip(labels.loc[labels.label, "id1"], labels.loc[labels.label, "id2"]))
    candidate_set = set(zip(candidates.id1, candidates.id2))
    candidate_hits = len(positives & candidate_set)
    ev = EntityMatchingEvaluator.evaluate_matching(correspondences=matched, test_pairs=labels)
    return {
        "labeled_pairs": int(len(labels)), "positive_labels": int(labels.label.sum()),
        "negative_labels": int((~labels.label).sum()), "candidate_pairs": int(len(candidates)),
        "total_possible_pairs": int(n_possible),
        "candidate_recall": candidate_hits / len(positives) if positives else None,
        "candidate_true_positives": candidate_hits,
        "reduction_ratio": 1.0 - len(candidates) / n_possible,
        "predicted_one_to_one_correspondences": int(len(matched)),
        "TP": int(ev["true_positives"]), "FP": int(ev["false_positives"]),
        "FN": int(ev["false_negatives"]), "TN": int(ev["true_negatives"]),
        "precision": float(ev["precision"]), "recall": float(ev["recall"]), "F1": float(ev["f1"]),
        "evaluation_semantics": "PyDI sampled-pair evaluator; false positives are predictions explicitly labeled FALSE; unlabeled predictions are reported separately.",
    }


def config_document(splits):
    files = [*SRC_XML.values(), *[p for paths in LABEL_FILES.values() for p in paths], NOTEBOOK, PLAN,
             *NORMALIZATION_SOURCE_FILES, BASELINE_COPY, RUNNER_COPY]
    return {
        "experiment_name": "new_identity_resolution_before_after_normalization",
        "not_historical_v2": True,
        "registered_at_utc": datetime.now(timezone.utc).isoformat(),
        "working_directory": str(ROOT),
        "source_commit": CURRENT_NOTEBOOK_COMMIT,
        "baseline_source_commit": HISTORICAL_BASELINE,
        "normalization_mode": {"baseline": "before", "treatment": "after"},
        "pairs": ["goodreads_dbpedia", "amazon_dbpedia"],
        "features": FEATURE_NAMES,
        "feature_source": "identity_resolution.ipynb cell 10 at fde6f252; exact 16 comparator order",
        "model": {"class": "sklearn.ensemble.RandomForestClassifier", "parameters": RF_PARAMS,
                  "fixed_for_both_arms": True, "threshold": THRESHOLD},
        "candidate_generation": "union of first-author surname, title/title, title/title-after-colon, title-after-colon/title; recomputed independently per arm",
        "post_matching": "PyDI GreedyOneToOneMatchingAlgorithm, score >= 0.5",
        "split": {"algorithm": "GroupShuffleSplit on connected components of the pair-ID graph; label-independent",
                  "seed": SEED, "target_train_development_test": [0.70, 0.15, 0.15],
                  "component_construction": "all labeled pair IDs connected bipartitely within each dataset pair"},
        "test_label_access_note": "Preflight had previously read only aggregate class counts from the old train/test CSVs before this config was frozen. No pair-specific test labels or test metrics informed choices.",
        "files_sha256": {str(p.relative_to(ROOT)): sha(p) for p in files},
        "runtime": {"python": sys.version, "executable": sys.executable, "platform": platform.platform(),
                    "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                    "scipy": __import__("scipy").__version__, "joblib": joblib.__version__,
                    "pydi": importlib.metadata.version("uma-pydi")},
    }


def main():
    if ROOT != Path(os.environ.get("WDI_PROJECT_ROOT", ROOT)).resolve():
        raise RuntimeError("Unexpected project root")
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError(f"Expected project Python 3.12, got {sys.version}")
    expected_python = ROOT / ".venv-pydi/bin/python"
    if Path(sys.executable).resolve() != expected_python.resolve():
        raise RuntimeError(f"Use the project-local PyDI interpreter: {expected_python}; got {sys.executable}")
    if not EXP.is_dir() or not (EXP / "experiment_plan.md").is_file():
        raise RuntimeError(f"Experiment plan missing at {EXP}")
    config_path = EXP / "frozen_config.json"
    split_path = EXP / "split_manifest.csv"
    runlog = EXP / "run.log"
    comparison_dir = EXP / "comparison"
    if config_path.exists() or split_path.exists() or runlog.exists():
        raise RuntimeError("Frozen config/split/log already exists; refusing to overwrite")
    if comparison_dir.exists() and any(comparison_dir.iterdir()):
        raise RuntimeError(f"Refusing to overwrite existing comparison files: {comparison_dir}")
    arm_dirs = {m: EXP / m for m in ("baseline", "treatment")}
    for d in arm_dirs.values():
        if d.exists() and any(d.iterdir()):
            raise RuntimeError(f"Refusing to overwrite existing output: {d}")
        d.mkdir(parents=True, exist_ok=True)
    comparison_dir.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(runlog, encoding="utf-8"), logging.StreamHandler(sys.stdout)], force=True)
    logging.info("Registered configuration before accessing labels for the new held-out split")

    # Split assignment reads pair IDs only. Labels are intentionally not read here.
    splits = make_splits()
    split_rows = []
    for pair, assignment in splits.items():
        for (id1, id2), part in sorted(assignment.items()):
            split_rows.append({"pair": pair, "id1": id1, "id2": id2, "split": part})
    pd.DataFrame(split_rows).to_csv(split_path, index=False)
    config = config_document(splits)
    write_json(config_path, config)
    config_hash = sha(config_path)
    logging.info("Frozen config SHA256 %s", config_hash)

    # Load sources; source hashes are rechecked before and after the run.
    initial_input_hashes = {str(p.relative_to(ROOT)): sha(p) for p in [*SRC_XML.values(), *[q for ps in LABEL_FILES.values() for q in ps]]}
    if any(initial_input_hashes[k] != v for k, v in config["files_sha256"].items() if k in initial_input_hashes):
        raise RuntimeError("A frozen input changed after config creation")
    arm_results, arm_test_scores, arm_candidates, arm_predictions = {}, {}, {}, {}

    # Read only train/development label values. The new test partition is still unopened.
    split_lock = pd.DataFrame(split_rows)
    source_data = {mode: {n: prep_records(n, mode) for n in ("goodreads", "amazon", "dbpedia")}
                   for mode in ("before", "after")}
    source_id_sets = {n: set(df.id.astype(str)) for n, df in source_data["before"].items()}
    for pair, assignment in splits.items():
        left, right = pair.split("_", 1)
        bad_left = {a for a, _ in assignment if a not in source_id_sets[left]}
        bad_right = {b for _, b in assignment if b not in source_id_sets[right]}
        if bad_left or bad_right:
            raise RuntimeError(f"Gold-standard IDs missing from XML for {pair}: left={len(bad_left)}, right={len(bad_right)}")
    for mode, arm in (("before", "baseline"), ("after", "treatment")):
        logging.info("Starting %s arm", arm)
        arm_results[arm] = {}
        arm_test_scores[arm] = {}
        arm_candidates[arm] = {}
        arm_predictions[arm] = {}
        for left, right in PAIRS:
            pair = f"{left}_{right}"
            logging.info("%s: generating candidates", pair)
            A, B = source_data[mode][left], source_data[mode][right]
            candidates = make_candidates(A, B)
            if candidates.empty:
                raise RuntimeError(f"Empty blocking candidate set for {arm}/{pair}")
            arm_candidates[arm][pair] = candidates
            assignment = splits[pair]
            train_keys = {k for k, s in assignment.items() if s == "train"}
            dev_keys = {k for k, s in assignment.items() if s == "development"}
            test_keys = {k for k, s in assignment.items() if s == "test"}
            train_labels = read_labels_for_pairs(pair, train_keys)
            dev_labels = read_labels_for_pairs(pair, dev_keys)
            train_feat = extract_features(A, B, train_labels, train_labels.label.astype(bool))
            dev_feat = extract_features(A, B, dev_labels, dev_labels.label.astype(bool))
            xtrain = train_feat[FEATURE_NAMES]
            ytrain = train_feat["label"].astype(bool)
            if ytrain.nunique() != 2:
                raise RuntimeError(f"Training split does not contain both labels for {pair}: {ytrain.value_counts().to_dict()}")
            model = RandomForestClassifier(**RF_PARAMS)
            t0 = time.monotonic()
            model.fit(xtrain, ytrain)
            logging.info("%s/%s fit completed in %.1fs; train=%d dev=%d", arm, pair, time.monotonic()-t0, len(train_feat), len(dev_feat))
            model_path = arm_dirs[arm] / f"{pair}_model.joblib"
            joblib.dump(model, model_path)
            test_keys_ordered = set(test_keys)
            score_path = arm_dirs[arm] / f"{pair}_candidate_scores.csv"
            matched, test_scores = score_candidates(model, A, B, candidates, score_path, test_keys_ordered)
            pred_path = arm_dirs[arm] / f"{pair}_one_to_one_predictions.csv"
            matched.to_csv(pred_path, index=False)
            dev_metrics = evaluate(matched, dev_labels, candidates, len(A) * len(B))
            dev_metrics.update({"pair": pair, "arm": arm, "model_fit_seconds": round(time.monotonic()-t0, 3),
                                "threshold": THRESHOLD})
            write_json(arm_dirs[arm] / f"{pair}_development_metrics.json", dev_metrics)
            arm_results[arm][pair] = {"development": dev_metrics, "candidate_count": len(candidates),
                                      "left_records": len(A), "right_records": len(B)}
            arm_test_scores[arm][pair] = test_scores
            arm_predictions[arm][pair] = matched
            logging.info("%s/%s development F1 %.4f; candidate recall %.4f; predicted=%d",
                         arm, pair, dev_metrics["F1"], dev_metrics["candidate_recall"], len(matched))

    # Both arms, split, features, model settings, and threshold are now frozen before test labels are read.
    lock = {"locked_at_utc": datetime.now(timezone.utc).isoformat(), "config_sha256": config_hash,
            "feature_names": FEATURE_NAMES, "model": config["model"],
            "fitted_model_sha256": {f"{arm}/{pair}_model.joblib": sha(arm_dirs[arm] / f"{pair}_model.joblib")
                                    for arm in arm_dirs for pair in ("goodreads_dbpedia", "amazon_dbpedia")},
            "dev_results_sha256": {f"{arm}/{pair}_development_metrics.json": sha(arm_dirs[arm] / f"{pair}_development_metrics.json")
                                   for arm in arm_dirs for pair in ("goodreads_dbpedia", "amazon_dbpedia")},
            "test_label_values_read": False}
    lock_path = EXP / "model_and_test_lock.json"
    write_json(lock_path, lock)
    logging.info("Model/config lock written (SHA256 %s); now opening held-out label values", sha(lock_path))

    # Held-out labels are read only after config and both arms' development results are locked.
    test_metrics_rows = []
    test_prediction_status = {}
    test_error_rows_by_arm = {}
    for left, right in PAIRS:
        pair = f"{left}_{right}"
        test_keys = {k for k, s in splits[pair].items() if s == "test"}
        test_labels = read_labels_for_pairs(pair, test_keys)
        positive = set(zip(test_labels.loc[test_labels.label, "id1"], test_labels.loc[test_labels.label, "id2"]))
        for arm in ("baseline", "treatment"):
            matched = arm_predictions[arm][pair]
            A = source_data["before" if arm == "baseline" else "after"][left]
            B = source_data["before" if arm == "baseline" else "after"][right]
            cand = arm_candidates[arm][pair]
            metrics = evaluate(matched, test_labels, cand, len(A) * len(B))
            metrics.update({"pair": pair, "arm": arm, "threshold": THRESHOLD})
            write_json(arm_dirs[arm] / f"{pair}_test_metrics.json", metrics)
            test_metrics_rows.append(metrics)
            predicted = set(zip(matched.id1.astype(str), matched.id2.astype(str)))
            test_prediction_status[arm, pair] = predicted & test_keys
            test_scores = arm_test_scores[arm][pair]
            error_rows = []
            candidate_set = set(zip(cand.id1.astype(str), cand.id2.astype(str)))
            for _, row in test_labels.iterrows():
                key = (str(row.id1), str(row.id2))
                got = key in predicted
                err = "TP" if got and row.label else "FP" if got else "FN" if row.label else "TN"
                if err in ("FP", "FN"):
                    r1 = A.loc[A.id.astype(str) == key[0]].iloc[0]
                    r2 = B.loc[B.id.astype(str) == key[1]].iloc[0]
                    error_rows.append({"pair": pair, "arm": arm, "error": err, "id1": key[0], "id2": key[1],
                                       "label": bool(row.label), "predicted": got,
                                       "candidate_generated": key in candidate_set,
                                       "candidate_score": test_scores.get(key),
                                       "title1": r1.title_raw, "title2": r2.title_raw,
                                       "author1": r1.authors_author, "author2": r2.authors_author,
                                       "publisher1": r1.publisher, "publisher2": r2.publisher,
                                       "publication_date1_raw": r1.publication_date_raw,
                                       "publication_date2_raw": r2.publication_date_raw})
            pd.DataFrame(error_rows, columns=["pair", "arm", "error", "id1", "id2", "label", "predicted",
                                                "candidate_generated", "candidate_score", "title1", "title2", "author1", "author2",
                                                "publisher1", "publisher2", "publication_date1_raw", "publication_date2_raw"]
                         ).to_csv(arm_dirs[arm] / f"{pair}_test_errors.csv", index=False)
            test_error_rows_by_arm[arm, pair] = error_rows

    # Paired test prediction differences on the exact held-out labeled pair list.
    changed = []
    for pair in ("goodreads_dbpedia", "amazon_dbpedia"):
        keys = set(splits[pair])
        test_keys = {k for k, s in splits[pair].items() if s == "test"}
        test_labels = read_labels_for_pairs(pair, test_keys)
        label_map = {(str(r.id1), str(r.id2)): bool(r.label) for _, r in test_labels.iterrows()}
        base = test_prediction_status["baseline", pair]
        treat = test_prediction_status["treatment", pair]
        for id1, id2 in sorted((base ^ treat) & test_keys):
            left, right = pair.split("_", 1)
            d1 = source_data["before"][left].set_index("id")
            d2 = source_data["before"][right].set_index("id")
            changed.append({"pair": pair, "id1": id1, "id2": id2, "gold_label": label_map[(id1, id2)],
                            "baseline_predicted": (id1, id2) in base,
                            "treatment_predicted": (id1, id2) in treat,
                            "baseline_title1": d1.loc[id1].title_raw, "baseline_title2": d2.loc[id2].title_raw})
    pd.DataFrame(changed, columns=["pair", "id1", "id2", "gold_label", "baseline_predicted", "treatment_predicted",
                                    "baseline_title1", "baseline_title2"]).to_csv(EXP / "comparison/changed_test_predictions.csv", index=False)
    pd.DataFrame([v for arm in ("baseline", "treatment") for pair in ("goodreads_dbpedia", "amazon_dbpedia")
                  for v in [arm_results[arm][pair]["development"]]]).to_csv(EXP / "comparison/development_metrics.csv", index=False)
    pd.DataFrame(test_metrics_rows).to_csv(EXP / "comparison/test_metrics.csv", index=False)

    # Integrity checks after execution: frozen inputs and source code must be unchanged.
    after_hashes = {str(p.relative_to(ROOT)): sha(p) for p in [*SRC_XML.values(), *[q for ps in LABEL_FILES.values() for q in ps]]}
    if after_hashes != initial_input_hashes:
        raise RuntimeError("Frozen input hashes changed during experiment")
    frozen_source_hashes_after = {rel: sha(ROOT / rel) for rel in config["files_sha256"]}
    if frozen_source_hashes_after != config["files_sha256"]:
        raise RuntimeError("A frozen source/configuration artifact changed during experiment")
    logging.info("All metric artifacts complete; generating final inventory")
    artifact_hashes = {}
    for path in sorted(EXP.rglob("*")):
        if path.is_file() and path.name not in ("run_manifest.json", "run_manifest.sha256"):
            artifact_hashes[str(path.relative_to(EXP))] = sha(path)
    manifest = {
        "status": "complete",
        "experiment": "new_before_after_identity_resolution_normalization",
        "not_v2_reproduction": True,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "config_path": str(config_path.relative_to(ROOT)), "config_sha256": config_hash,
        "model_lock_path": str(lock_path.relative_to(ROOT)), "model_lock_sha256": sha(lock_path),
        "input_hashes_after_run": after_hashes,
        "input_hashes_unchanged": after_hashes == initial_input_hashes,
        "frozen_source_hashes_after_run": frozen_source_hashes_after,
        "frozen_source_hashes_unchanged": frozen_source_hashes_after == config["files_sha256"],
        "runtime": config["runtime"], "features": FEATURE_NAMES, "rf_parameters": RF_PARAMS,
        "threshold": THRESHOLD, "split_counts": {p: {s: sum(x == s for x in a.values()) for s in ("train", "development", "test")}
                                                    for p, a in splits.items()},
        "development_metrics": {a: {p: arm_results[a][p]["development"] for p in arm_results[a]} for a in arm_results},
        "test_metrics": test_metrics_rows, "changed_test_prediction_count": len(changed),
        "artifacts_sha256_excluding_manifest": artifact_hashes,
        "limitations": ["Gold-standard labels are a sampled, weakly supervised set; per-row external citations/lookup dates are absent.",
                        "Aggregate class counts from the pre-existing train/test files were inspected during preflight before this run configuration was frozen.",
                        "PyDI sampled-pair precision counts only predictions explicitly labeled FALSE; unlabeled predictions are excluded from that denominator."],
    }
    manifest_path = EXP / "run_manifest.json"
    write_json(manifest_path, manifest)
    (EXP / "run_manifest.sha256").write_text(f"{sha(manifest_path)}  run_manifest.json\n", encoding="utf-8")
    f1_changes = {}
    for pair in ("goodreads_dbpedia", "amazon_dbpedia"):
        baseline_f1 = next(x["F1"] for x in test_metrics_rows if x["arm"] == "baseline" and x["pair"] == pair)
        treatment_f1 = next(x["F1"] for x in test_metrics_rows if x["arm"] == "treatment" and x["pair"] == pair)
        f1_changes[pair] = treatment_f1 - baseline_f1
    lines = ["# Identity Resolution before/after results — new experiment", "",
             "> This is not a reproduction of historical V2. See `experiment_plan.md` and `run_manifest.json`.", "",
             "## Development results", "",
             pd.DataFrame([v for a in ("baseline", "treatment") for p in ("goodreads_dbpedia", "amazon_dbpedia")
                           for v in [arm_results[a][p]["development"]]])[["arm", "pair", "positive_labels", "candidate_pairs", "candidate_recall", "reduction_ratio", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "predicted_one_to_one_correspondences"]].to_markdown(index=False),
             "", "## Held-out test results", "",
             pd.DataFrame(test_metrics_rows)[["arm", "pair", "positive_labels", "candidate_pairs", "candidate_recall", "reduction_ratio", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "predicted_one_to_one_correspondences"]].to_markdown(index=False),
             "", "## Paired test comparison", "",
             f"Treatment minus Baseline F1: Goodreads–DBpedia **{f1_changes['goodreads_dbpedia']:+.4f}**; Amazon–DBpedia **{f1_changes['amazon_dbpedia']:+.4f}**.",
             f"Changed predictions among labeled test pairs: **{len(changed)}**. See `comparison/changed_test_predictions.csv`.", "",
             "Representative changed predictions:", "",
             "| Pair | ID 1 | ID 2 | Label | Baseline | Treatment | Source titles |",
             "|---|---|---|---|---:|---:|---|"]
    for row in changed[:12]:
        titles = f"{row['baseline_title1']} / {row['baseline_title2']}".replace("|", "\\|")
        lines.append(f"| {row['pair']} | {row['id1']} | {row['id2']} | {row['gold_label']} | {row['baseline_predicted']} | {row['treatment_predicted']} | {titles} |")
    lines += ["", "Representative sampled errors (full details in the per-arm error CSVs):", "",
              "| Arm | Pair | Error | IDs | Candidate generated | Titles |",
              "|---|---|---|---|---:|---|"]
    for arm in ("baseline", "treatment"):
        for pair in ("goodreads_dbpedia", "amazon_dbpedia"):
            for row in test_error_rows_by_arm.get((arm, pair), [])[:3]:
                titles = f"{row['title1']} / {row['title2']}".replace("|", "\\|")
                lines.append(f"| {arm} | {pair} | {row['error']} | {row['id1']} / {row['id2']} | {row['candidate_generated']} | {titles} |")
    lines += ["",
             "## Interpretation limits", "",
             "The runs share the same component-disjoint split, 16 features, Random Forest parameters, 0.5 threshold, candidate-generation procedure, and greedy one-to-one procedure. The arms recompute their own candidates, so candidate recall and reduction ratio can differ. Metrics are pairwise metrics on the sampled labels, not population-wide accuracy. PyDI evaluator counts are limited to explicit labeled pairs; consult the run manifest for the full caveats.", ""]
    report = EXP / "comparison/IDENTITY_RESOLUTION_BEFORE_AFTER_RESULTS.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    # Update artifact inventory to include final report and then rewrite the manifest once.
    manifest["artifacts_sha256_excluding_manifest"][str(report.relative_to(EXP))] = sha(report)
    write_json(manifest_path, manifest)
    (EXP / "run_manifest.sha256").write_text(f"{sha(manifest_path)}  run_manifest.json\n", encoding="utf-8")
    print(f"Completed; run manifest SHA256 {sha(manifest_path)}")


if __name__ == "__main__":
    main()
