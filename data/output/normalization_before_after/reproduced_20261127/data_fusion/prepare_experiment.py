#!/usr/bin/env python3
"""Freeze inputs/configurations for the new Data Fusion normalization experiment."""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import random
import subprocess
import sys
from pathlib import Path

import pandas as pd
from PyDI.io import load_xml

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
MAN = OUT / "manifests"
BASELINE_COMMIT = "fde6f252b56068ab963f9f9d2c68ca62e73eabdf"
PAIRS = [
    ("goodreads_amazon", "data/correspondences/goodreads_amazon.csv", 3763),
    ("goodreads_dbpedia", "data/correspondences/goodreads_dbpedia.csv", 7085),
    ("amazon_dbpedia", "data/correspondences/amazon_dbpedia.csv", 2228),
]
INPUTS = [
    "data/goodreads.xml", "data/amazon.xml", "data/dbpedia.xml",
    *(p for _, p, _ in PAIRS), "gold_standard/fusion/fusion_evaluation_set.xml",
]
EXPECTED = {
    "data/correspondences/goodreads_amazon.csv": "59a0f12b6999a480d07ffb86c422048747e746f9c7e27c9a1d0ce6adbd0a229f",
    "data/correspondences/goodreads_dbpedia.csv": "798574b50d261ac2ad877049c2656ba7aae98654c0b083fa376ba52d8c6cbf81",
    "data/correspondences/amazon_dbpedia.csv": "94b71c012a1c6e2bc173e6775d092bbfd56f1bad776a7cd979a1fc4cc430c481",
    "gold_standard/fusion/fusion_evaluation_set.xml": "35e3380d70446e4a7c5730b65b7c2fe8689915720d5e634360ee4dc326aad21c",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def groups_from_corr(frames: list[pd.DataFrame], source_of: dict[str, str]):
    # Include isolated records as singleton groups because final notebook fusion uses include_singletons=True.
    parent: dict[str, str] = {rid: rid for rid in source_of}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for frame in frames:
        for a, b in zip(frame.id1.astype(str), frame.id2.astype(str)):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra
    members: dict[str, list[str]] = {}
    for rid in list(parent):
        members.setdefault(find(rid), []).append(rid)
    canonical = [sorted(xs) for xs in members.values()]
    canonical.sort(key=lambda xs: xs[0])
    return {
        "connected_groups": len(canonical),
        "multi_record_groups": sum(len(x) > 1 for x in canonical),
        "groups_with_repeated_source": sum(
            any(list(source_of.get(r) for r in x).count(n) > 1 for n in ("goodreads", "amazon", "dbpedia"))
            for x in canonical
        ),
        "membership_sha256": hashlib.sha256(
            json.dumps(canonical, separators=(",", ":")).encode()
        ).hexdigest(),
        "groups": canonical,
    }


def main():
    if not MAN.is_dir():
        raise SystemExit(f"Expected experiment directory missing: {MAN}")
    for arm in ("baseline", "treatment", "comparison"):
        p = OUT / arm
        if p.exists() and any(p.iterdir()):
            raise SystemExit(f"Refusing to reuse non-empty output directory: {p}")
        p.mkdir(exist_ok=True)
    input_records = {}
    actual_hashes = {}
    for rel in INPUTS:
        p = ROOT / rel
        if not p.is_file():
            raise SystemExit(f"Missing frozen input: {rel}")
        actual = sha(p)
        if rel in EXPECTED and actual != EXPECTED[rel]:
            raise SystemExit(f"Pinned hash mismatch for {rel}: {actual}")
        actual_hashes[rel] = actual
        if rel.endswith(".xml"):
            frame = load_xml(p, name=p.stem)
            input_records[rel] = {"sha256": actual, "bytes": p.stat().st_size, "records": len(frame)}
        else:
            frame = pd.read_csv(p)
            if len(frame) != next(n for _, q, n in PAIRS if q == rel):
                raise SystemExit(f"Unexpected correspondence row count in {rel}: {len(frame)}")
            input_records[rel] = {"sha256": actual, "bytes": p.stat().st_size, "rows": len(frame)}

    source_frames = {
        n: load_xml(ROOT / "data" / f"{n}.xml", name=n)
        for n in ("goodreads", "amazon", "dbpedia")
    }
    source_ids = {n: set(df.id.astype(str)) for n, df in source_frames.items()}
    source_of = {rid: n for n, ids in source_ids.items() for rid in ids}
    all_ids = set(source_of)
    corr_frames = []
    pair_stats = {}
    for pair_name, rel, expected_n in PAIRS:
        df = pd.read_csv(ROOT / rel)
        a, b = pair_name.split("_")
        valid = df.id1.astype(str).isin(source_ids[a]) & df.id2.astype(str).isin(source_ids[b])
        if not bool(valid.all()):
            raise SystemExit(f"Unresolved IDs in {rel}: {int((~valid).sum())}")
        if df.duplicated(["id1", "id2"]).any():
            raise SystemExit(f"Duplicate correspondence pairs in {rel}")
        corr_frames.append(df)
        pair_stats[rel] = {"rows": len(df), "invalid_id_rows": int((~valid).sum()),
                           "duplicate_pairs": int(df.duplicated(["id1", "id2"]).sum())}
    if sum(v["rows"] for v in pair_stats.values()) != 13076:
        raise SystemExit("The frozen correspondence total is not 13,076")
    groups = groups_from_corr(corr_frames, source_of)

    eval_path = ROOT / "gold_standard/fusion/fusion_evaluation_set.xml"
    evaluation = load_xml(eval_path, name="fusion_gold")
    eval_ids = sorted(evaluation.id.astype(str))
    if len(eval_ids) != 48 or len(set(eval_ids)) != 48:
        raise SystemExit(f"Expected 48 unique evaluation records, got {len(eval_ids)}")
    missing = sorted(set(eval_ids) - all_ids)
    if missing:
        raise SystemExit(f"Evaluation IDs absent from source XML: {missing[:10]}")
    shuffled = eval_ids.copy()
    random.Random(42).shuffle(shuffled)
    split = {"seed": 42, "procedure": "sorted evaluation IDs then random.Random(42).shuffle; first 24 dev, remaining 24 test",
             "development_ids": shuffled[:24], "test_ids": shuffled[24:]}
    if set(split["development_ids"]) & set(split["test_ids"]) or set(shuffled) != set(eval_ids):
        raise SystemExit("Invalid evaluation split")
    eval_to_group = {rid: tuple(group) for group in groups["groups"] for rid in group if rid in set(eval_ids)}
    if len(eval_to_group) != len(eval_ids):
        raise SystemExit("At least one evaluation record is absent from correspondence components")
    groups_per_eval = {group for group in eval_to_group.values()}
    if len(groups_per_eval) != len(eval_ids):
        raise SystemExit("Two evaluation IDs fall in the same frozen correspondence component; evaluator mapping would be ambiguous")
    groups["evaluation_entities_map_to_distinct_components"] = True
    groups["evaluation_id_to_component_members"] = {rid: list(eval_to_group[rid]) for rid in eval_ids}

    hist = subprocess.check_output(["git", "show", f"{BASELINE_COMMIT}:data_fusion.ipynb"], cwd=ROOT)
    hist_sha = hashlib.sha256(hist).hexdigest()
    notebook_path = ROOT / "data_fusion.ipynb"
    helper_paths = [ROOT / "book_normalization.py", ROOT / "publisher_normalization.py"]
    code_hashes = {"active_data_fusion_notebook": sha(notebook_path),
                   "treatment_book_normalization": sha(helper_paths[0]),
                   "treatment_publisher_normalization": sha(helper_paths[1]),
                   "baseline_notebook_commit": BASELINE_COMMIT,
                   "baseline_notebook_sha256": hist_sha,
                   "experiment_runner": sha(OUT / "run_fusion_arm.py") if (OUT / "run_fusion_arm.py").exists() else None}
    packages = {}
    for package in ("uma-pydi", "numpy", "pandas", "scikit-learn", "scipy", "lxml", "nbformat"):
        try:
            packages[package] = md.version(package)
        except md.PackageNotFoundError:
            packages[package] = None
    frozen = {
        "experiment": "new documented Data Fusion normalization comparison; not historical reproduction",
        "created_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "project_root": str(ROOT), "output_root": str(OUT), "python": sys.version,
        "python_executable": sys.executable, "packages": packages,
        "input_files": input_records, "input_hashes": actual_hashes,
        "correspondence_pairs_total": 13076, "correspondence_validation": pair_stats,
        "entity_groups": groups, "evaluation": {"path": "gold_standard/fusion/fusion_evaluation_set.xml",
            "records": len(eval_ids), "ids": eval_ids, "split": split},
        "source_hashes": code_hashes,
        "method": {
            "source_order": ["goodreads", "amazon", "dbpedia"], "filter_mode": "none",
            "include_singletons_in_final_fusion": True, "series": "excluded in both arms per current notebook",
            "evaluated_attributes": ["title", "authors_author", "publisher", "publication_date", "page_count"],
            "normalization_only_difference": True,
            "baseline": "legacy normalizers in data_fusion.ipynb at fde6f25: clean_title; raw publication_date; legacy pub_tokens/publisher_vote key",
            "treatment": "current shared normalize_main_title, normalize_publication_year, normalize_publisher",
            "selection": "same source CANDIDATES grid and permutations; choose by development tolerant accuracy; ties by candidate position; no test-based choice",
            "candidate_grid": {
                "title": ["longest_string", "shortest_string", "voting", "prefer_higher_trust"],
                "authors_author": ["union", "intersection", "intersection_k_sources", "prefer_higher_trust"],
                "publisher": ["longest_string", "voting", "prefer_higher_trust", "publisher_vote"],
                "publication_date": ["voting", "earliest", "most_recent", "prefer_higher_trust"],
                "page_count": ["median", "average", "maximum", "minimum", "voting", "prefer_higher_trust"],
                "format": ["longest_string", "voting", "prefer_higher_trust"],
                "trust_orders": "all six permutations of goodreads, amazon, dbpedia for prefer_higher_trust and publisher_vote",
                "selection_rule": "maximum development tolerant accuracy; stable ties use earlier candidate position then original permutation order",
                "overrides": {},
            },
            "fixed_strategies": {
                "rating": "median", "ratings_count": "median", "price": "prefer_higher_trust",
                "language": "prefer_higher_trust", "format": "prefer_higher_trust (candidate grid has no labeled format truth)",
                "genres_genre": ["prefer_higher_trust", ["goodreads", "amazon", "dbpedia"]],
                "edition": ["prefer_higher_trust", ["amazon", "goodreads", "dbpedia"]],
                "awards_award": ["prefer_higher_trust", ["goodreads", "amazon", "dbpedia"]],
                "series": "excluded",
            },
            "trust": {"prior_trust": {"goodreads": 1.0, "amazon": 1.0, "dbpedia": 1.0},
                      "dataset_dates": {"goodreads": 2020, "amazon": 2023, "dbpedia": 2026},
                      "default_order": ["amazon", "goodreads", "dbpedia"]},
            "evaluation": "same shared evaluator implementation and the same normalized gold values for both arms",
            "source_trust": {"goodreads": 1.0, "amazon": 1.0, "dbpedia": 1.0},
            "dataset_dates": {"goodreads": 2020, "amazon": 2023, "dbpedia": 2026},
        },
    }
    frozen_path = MAN / "frozen_inputs_and_split.json"
    frozen_path.write_text(json.dumps(frozen, indent=2, ensure_ascii=False) + "\n")
    frozen_sha = sha(frozen_path)
    common = {"experiment": frozen["experiment"], "project_root": str(ROOT),
              "frozen_manifest": str(frozen_path.relative_to(ROOT)), "frozen_manifest_sha256": frozen_sha,
              "source_hashes": code_hashes, "input_hashes": actual_hashes,
              "dev_ids": split["development_ids"], "test_ids": split["test_ids"],
              "seed": 42, "source_order": ["goodreads", "amazon", "dbpedia"],
              "filter_mode": "none", "include_singletons": True,
              "normalization_mode": None, "output_dir": None}
    for mode in ("baseline", "treatment"):
        cfg = dict(common)
        cfg["normalization_mode"] = mode
        cfg["output_dir"] = str((OUT / mode).resolve())
        (MAN / f"{mode}.json").write_text(json.dumps(cfg, indent=2) + "\n")
    if len(set(json.dumps({k: v for k, v in json.loads((MAN / f"{m}.json").read_text()).items()
                           if k not in {"normalization_mode", "output_dir"}}, sort_keys=True)
                   for m in ("baseline", "treatment"))) != 1:
        raise SystemExit("Baseline and treatment configs differ outside their allowed two fields")
    print(f"Frozen manifest: {frozen_path} sha256={frozen_sha}")
    print("Frozen counts:", {k: v.get("records", v.get("rows")) for k, v in input_records.items()})
    print("Correspondence rows:", sum(x["rows"] for x in pair_stats.values()), "evaluation split: 24/24")


if __name__ == "__main__":
    main()
