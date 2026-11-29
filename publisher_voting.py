"""Publisher voting that keeps source spellings and excludes empty keys."""

from __future__ import annotations

import math
from collections import Counter

from publisher_normalization import normalize_publisher


def _is_missing(value) -> bool:
    """Match the Data Fusion notebook's scalar missing-value conventions."""
    if isinstance(value, (list, tuple, set)):
        return len(value) == 0
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() in {"", "nan", "<NA>", "None"}
    try:
        if math.isnan(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip() in {"", "nan", "<NA>", "None"}


def publisher_vote(values, sources=None, source_datasets=None, trust_map=None, **kwargs):
    """Vote over nonempty normalized publisher keys, returning an original value.

    Values whose normalized key is empty are missing evidence and do not enter
    either a voting group or the confidence denominator. The chosen publisher
    remains its original source spelling; normalization is used only as the key.
    """
    sources = sources or [None] * len(values)
    source_datasets = source_datasets or {}
    eligible = []
    for value, source in zip(values, sources):
        if _is_missing(value):
            continue
        key = normalize_publisher(value)
        if not key:
            continue
        eligible.append((value, source_datasets.get(source), key))

    if not eligible:
        return None, 0.0, {"reason": "no_valid_values"}

    clusters = {}
    for value, dataset, key in eligible:
        clusters.setdefault(key, []).append((value, dataset))

    trust = trust_map or {}
    key, members = max(
        clusters.items(),
        key=lambda item: (
            len(item[1]),
            max(trust.get(dataset, 0) for _, dataset in item[1]),
        ),
    )
    spellings = Counter(value for value, _ in members)
    selected_value = max(spellings, key=lambda value: (spellings[value], len(str(value))))
    return selected_value, len(members) / len(eligible), {
        "normalized_key": key,
        "clusters": len(clusters),
        "votes": len(members),
    }
