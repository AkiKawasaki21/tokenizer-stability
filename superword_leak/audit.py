"""Read-only structural audit of four fixed public UW tokenizer artifacts.

No inference from third-party merge order: count literal visible patterns and
shared prefixes only. Textual merge contents are never written to results.
"""
from __future__ import annotations
from pathlib import Path
from .data import input_file
from .study import write_csv
import json
import re

RELEASES = (
    ("BPE", "uwbase.json"),
    ("t80k", "uw80.json"),
    ("t160k", "uw160.json"),
    ("t180k", "uw.json"),
)
# In Hugging Face ByteLevel BPE the ASCII space is displayed as U+0120.
ASCII_BRIDGE = re.compile(r"[A-Za-z]\u0120[A-Za-z]")


def structural(label: str, model: dict, baseline: list[list[str]]) -> dict:
    merges = model["merges"]
    if model["type"] != "BPE" or any(len(pair) != 2 or not isinstance(pair, list) for pair in merges):
        raise ValueError("Unexpected format")
    common = 0
    for first, second in zip(merges, baseline):
        if first != second:
            break
        common += 1
    hits = [n for n, (a, b) in enumerate(merges, 1) if ASCII_BRIDGE.search(a + b)]
    nominal = int(label[1:-1]) * 1000 if label != "BPE" else len(merges)
    if nominal > len(merges):
        raise ValueError("insufficient merges")
    equal_items = len({tuple(p) for p in merges[:nominal]} &
                      {tuple(p) for p in baseline[:nominal]})
    return {"release": label, "nominal": nominal, "shared_set": equal_items, "vocabulary": len(model["vocab"]), "rules": len(merges),
            "common_prefix": common, "suffix_length": len(merges) - common,
            "ascii_bridges": len(hits), "first_1based": hits[0] if hits else None,
            "hits_after_prefix": sum(i > common for i in hits)}


def audit(root: Path):
    rows = []
    baseline = json.loads(input_file(RELEASES[0][1]).read_bytes())["model"]["merges"]
    for label, filename in RELEASES:
        model = json.loads(input_file(filename).read_bytes())["model"]
        rows.append(structural(label, model, baseline))
        del model
    write_csv(root / "uw_public.csv", rows)
