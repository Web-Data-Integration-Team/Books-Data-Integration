"""Frozen legacy normalization copied from identity_resolution.ipynb at f7d9a68."""
import re
import unicodedata

import pandas as pd


def ascii_lower(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower() if isinstance(s, str) else ""


def clean_title(t):
    # Exact historical sequence from f7d9a68, cell 4.
    t = ascii_lower(t)
    t = re.sub(r"^(.+?)\s{2,}.*\s{2,}\d+$", r"\1", t)
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", t)
    t = re.sub(r"\s*(:| - ).*$", "", t)
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return re.sub(r"^(the|a|an) ", "", t)


PUB_STOP = {"books", "book", "publishing", "publishers", "publisher", "publications", "publication",
            "press", "inc", "ltd", "llc", "co", "company", "and", "the", "group", "limited",
            "corp", "corporation"}
PUB_ABBR = {"pub": "publishing", "pubs": "publishing", "intl": "international", "univ": "university"}


def normalize_publisher(s):
    # Exact historical sequence from f7d9a68, cell 20.
    if not isinstance(s, str) or not s.strip():
        return ""
    s = ascii_lower(s)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    words = [PUB_ABBR.get(w, w) for w in s.split()]
    return " ".join(w for w in words if w not in PUB_STOP)


def normalize_year(value):
    # Exact historical cell-4 behavior: string prefix followed by numeric coercion.
    return pd.to_numeric(pd.Series([value], dtype="string").str[:4], errors="coerce").iloc[0]
