"""Forward-only controlled perturbations. No external merge list is accepted."""
from __future__ import annotations
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from random import Random
import csv
import json
import platform
import time

from .bpe import Policy, Pair, bpt, bridge, byte_rows, fit, prefix_encode
from .data import SUITES, WIDTH, sources

BASE = 90
TEST = 36
PREFIX = 1024
BUDGET = 256
REPEATS = 60
DELTAS = (18, 45)
START = 73000
DIRECTIONS = tuple(permutations(range(3), 2))
POLICIES = {
    "tight": Policy(relaxed=False),
    "relaxed": Policy(),
    "prune6": Policy(minimum=6),
    "random4": Policy(top=4),
    "guard8": Policy(support=8),
    "guard5": Policy(support=5),
}


def samples(pool: dict[str, list[bytes]], keys: tuple, seed: int, donor: int, receiver: int):
    """Same held-out rows for all conditions; no cross-source document splices."""
    rng = Random(seed)
    banks = [rng.sample(pool[key], BASE * 2 + TEST + max(DELTAS)) for key in keys]
    anchor = [r for bank in banks for r in bank[:BASE]]
    common = [r for bank in banks for r in bank[BASE:2 * BASE]]
    holdout = [r for bank in banks for r in bank[BASE * 2:2 * BASE + TEST]]
    cells = {"base": common}
    for delta in DELTAS:
        for condition, source in (("placebo", donor), ("shift", receiver)):
            rows = common.copy()
            start = donor * BASE
            rows[start:start + delta] = banks[source][BASE * 2 + TEST:BASE * 2 + TEST + delta]
            cells[condition + str(delta)] = rows
    return anchor, holdout, cells


def change(a: list[Pair], b: list[Pair], k: int | None = None):
    """Displaced-rule fraction. At unequal size count unmatched slots as changes."""
    if k is not None and min(len(a), len(b)) < k:
        return None
    a, b = a[:k], b[:k]
    return 1 - len(set(a) & set(b)) / max(len(a), len(b), 1) if a or b else 0.0


def ranked_change(a: list[Pair], b: list[Pair]):
    """Average displaced fraction over all nested prefixes, favoring early rules."""
    x, y = set(), set()
    common = 0
    score = 0.0
    for j in range(max(len(a), len(b))):
        if j < len(a):
            common += a[j] in y
            x.add(a[j])
        if j < len(b):
            common += b[j] in x
            y.add(b[j])
        score += 1 - common / (j + 1)
    return score / max(len(a), len(b), 1)


def rule_metrics(a: list[Pair], new: list[Pair]) -> dict:
    out = {"displaced": change(a, new), "ranked": ranked_change(a, new)}
    for k in (32, 64, 128):
        out["first" + str(k)] = change(a, new, k)
    for subset, flag in (("bridge", True), ("other", False)):
        left = [p for p in a if bridge(p) == flag]
        right = [p for p in new if bridge(p) == flag]
        for k in (16, 32):
            out[subset + str(k)] = change(left, right, k)
    return out


def matched_displacement(ref, placebo, shift, count=16):
    """Pair the first reference bridges with nearest unused nonbridge ranks.

    A trial is selected using only the reference. For each reference item, the
    change is 1[kept in placebo] minus 1[kept in shift], in the complete lists.
    """
    empty = {"matched_bridge": None, "matched_other": None, "matched_gap": None,
             "early_other": None}
    cross = [i for i, pair in enumerate(ref) if bridge(pair)][:count]
    other = {i for i, pair in enumerate(ref) if not bridge(pair)}
    if len(cross) < count or len(other) < count:
        return empty
    pset, sset = set(placebo), set(shift)
    early_other = sum((ref[j] in pset) - (ref[j] in sset) for j in sorted(other)[:count])
    total_a = total_b = gaps = 0
    for i in cross:
        j = min(other, key=lambda t: (abs(t-i), t))
        other.remove(j)
        total_a += (ref[i] in pset) - (ref[i] in sset)
        total_b += (ref[j] in pset) - (ref[j] in sset)
        gaps += abs(i - j)
    return {"matched_bridge": total_a / count, "matched_other": total_b / count,
            "matched_gap": gaps / count, "early_other": early_other / count}


def unseen_bridges(rules, holdout):
    """Number of bridge output strings absent from every held-out window."""
    return sum(bridge(p) and not any(p[0] + p[1] in row for row in holdout) for p in rules)


def contrast(a, placebo, shift) -> dict:
    p, q = rule_metrics(a, placebo), rule_metrics(a, shift)
    out = matched_displacement(a, placebo, shift)
    for key, val in p.items():
        out["placebo_" + key] = val
        out["shift_" + key] = q[key]
        out["excess_" + key] = q[key] - val if val is not None and q[key] is not None else None
    return out


def _rows(suite, rep, pool):
    seed = START + rep
    donor, receiver = DIRECTIONS[rep % len(DIRECTIONS)]
    keys = SUITES[suite]
    anchor, holdout, cells = samples(pool, keys, seed, donor, receiver)
    meta = {"suite": suite, "seed": seed, "donor": keys[donor], "receiver": keys[receiver]}
    frozen, _ = fit(byte_rows(anchor), PREFIX, POLICIES["tight"], seed)
    if len(frozen) != PREFIX:
        raise RuntimeError("insufficient anchor merges")
    raw = list(dict.fromkeys(holdout + [r for rows in cells.values() for r in rows]))
    lookup = dict(zip(raw, prefix_encode(raw, frozen)))
    test_rows = [lookup[r] for r in holdout]
    coded = {k: [lookup[r] for r in group] for k, group in cells.items()}
    for policy, settings in POLICIES.items():
        rules = {k: fit(v, BUDGET, settings, seed + 900_000)[0] for k, v in coded.items()}
        ref = rules["base"]
        if len(ref) != len(set(ref)):
            raise RuntimeError("repeated rule")
        measures = {
            "bpt": bpt(test_rows, ref), "base_merges": len(ref),
            "bridges": sum(bridge(p) for p in ref), "unseen": unseen_bridges(ref, holdout),
            "base_bpt": bpt(test_rows, []),
        }
        # Randomness-only check holds both data and prefix constant.
        measures["rng_only"] = (change(ref, fit(coded["base"], BUDGET, settings, seed + 950_000)[0])
                                if settings.top > 1 else 0.0)
        for delta in DELTAS:
            placebo, shift = rules["placebo" + str(delta)], rules["shift" + str(delta)]
            yield {**meta, "mode": "frozen", "policy": policy, "records": delta,
                   **measures, "placebo_merges": len(placebo), "shift_merges": len(shift),
                   **contrast(ref, placebo, shift)}
    # Joint training is closer to the UW setup: both stages see the same data.
    tails = {"tight": {}, "relaxed": {}}
    for name in ("base", "placebo45", "shift45"):
        p, _ = fit(byte_rows(cells[name]), PREFIX, POLICIES["tight"], seed)
        if len(p) != PREFIX:
            raise RuntimeError("insufficient joint merges")
        data = prefix_encode(cells[name], p)
        if name == "base":
            test_rows = prefix_encode(holdout, p)
        for policy in tails:
            tails[policy][name] = fit(data, BUDGET, POLICIES[policy], seed)[0]
    for policy, rules in tails.items():
        a, b, c = rules["base"], rules["placebo45"], rules["shift45"]
        yield {**meta, "mode": "joint", "policy": policy, "records": 45,
               "bpt": bpt(test_rows, a), "base_merges": len(a),
               "bridges": sum(bridge(p) for p in a), "unseen": unseen_bridges(a, holdout), "base_bpt": bpt(test_rows, []),
               "rng_only": 0.0, "placebo_merges": len(b), "shift_merges": len(c),
               **contrast(a, b, c)}


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError("no rows")
    path.parent.mkdir(exist_ok=True, parents=True)
    path = path.resolve()
    tmp = path.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def run(root: Path, smoke: bool = False) -> None:
    t = time.perf_counter()
    pool = sources()
    repeats = 1 if smoke else REPEATS
    rows = []
    for suite in SUITES:
        for rep in range(repeats):
            rows.extend(_rows(suite, rep, pool))
            print(suite, rep + 1, "/", repeats, "elapsed", round(time.perf_counter() - t, 2), flush=True)
    write_csv(root / "cells.csv", rows)
    provenance = {
        "datasets": {k: len(v) for k, v in pool.items()},
        "dataset_hashes": {k: sha256(b"".join(v)).hexdigest() for k, v in pool.items()},
        "seeds": list(range(START, START + repeats)),
        "records_per_class": BASE, "held_out_per_class": TEST,
        "removed_records": DELTAS, "prefix": PREFIX, "extension_budget": BUDGET,
        "width_bytes": WIDTH, "python": platform.python_version(),
        "rows": len(rows), "sha256": sha256((root / "cells.csv").read_bytes()).hexdigest(),
    }
    (root / "protocol.json").write_text(json.dumps(provenance, indent=2) + "\n")
