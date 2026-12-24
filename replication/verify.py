"""Offline numerical and file-integrity checks on pilot and replication artifacts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
import re
import tempfile

from superword_leak.report import verify as pilot
from .design import DIRECTIONS, POLICIES
from .prepare import PANELS, RESULTS, ROLES, read_manifest
from .report import MAIN, EXTRAS, index_rows, load, report

ROOT = RESULTS.parents[1]
HASH = re.compile(r"[a-f0-9]{64}")


def require(value, message):
    if not value:
        raise ValueError(message)


def check_inputs():
    manifest = read_manifest()
    inventory = json.loads((RESULTS / "inventory.json").read_text())
    banks = inventory["banks"]
    require(len(manifest) == 48 and {b["source"] for b in banks} == set(manifest), "Source list")
    require(len(inventory["days"]) == 144 and
            set(Counter(map(tuple, inventory["days"].values())).values()) == {24}, "Day split")
    require(len(banks) == 72 and sum(b["windows"] for b in banks) == 880291, "Window inventory")
    require(all(b["groups"] > 0 and HASH.fullmatch(b["sha256"]) for b in banks), "Bank metadata")
    require(len({item["repo"] for item in manifest.values() if "repo" in item}) == 18, "Projects")
    require(len({item["title"] for item in manifest.values() if "title" in item}) == 24, "Books")
    samples = load(RESULTS / "samples.csv")
    expected = {(p, i, lab, role) for p, labels in PANELS.items() for i in range(60)
                for lab in labels.split() for role in ROLES}
    require(len(samples) == len(expected) and
            {(r["panel"], r["draw"], r["label"], r["role"]) for r in samples} == expected,
            "Draw inventory")
    for r in samples:
        require(r["windows"] == (360 if r["role"] == "test" else 900) and
                1 <= r["groups"] <= r["windows"] and HASH.fullmatch(r["digest"]), "Sample metadata")
    parity = json.loads((RESULTS / "parity.json").read_text())
    require(set(parity) == set(PANELS) and
            all(set(v) == {"prefix", *POLICIES} and all(HASH.fullmatch(h) for h in v.values())
                for v in parity.values()), "Engine parity inventory")


def check_trials(rows, independent):
    cells = index_rows(rows)
    require(set(cells) == {(p, i) for p in PANELS for i in range(60)}, "Missing draw")
    for (panel, i), cell in cells.items():
        expected = {("main", p) for p in POLICIES}
        if i < 12:
            expected.update((name, "relaxed") for name in EXTRAS)
            expected.update({("long", "relaxed"), ("long", "guard5")})
            for a, b in ((MAIN, ("moving", "relaxed")), (("reuse", "relaxed"),
                                                        ("reuse_moving", "relaxed"))):
                require(cell[a]["hash_a"] == cell[b]["hash_a"], "Unpaired reference list")
        require(set(cell) == expected, f"Wrong conditions {panel} {i}")
        labels = PANELS[panel].split()
        d, r = DIRECTIONS[i % 6]
        for (name, policy), row in cell.items():
            require(row["seed"] == 410000 + 1000*list(PANELS).index(panel)+i and
                    (row["donor"], row["receiver"]) == (labels[d], labels[r]), "Wrong allocation")
            prefix = {"prefix2k": 2048, "prefix8k": 8192, "prefix7680": 7680,
                      "pilot_small": 1024, "pilot_large": 1024}.get(name, 4096)
            budget = 256 if name.startswith("pilot_") else 4096 if name == "long" else 1024
            require(row["prefix"] == prefix and row["budget"] == budget and
                    row["windows"] == (270 if name == "pilot_small" else 2700), "Wrong size")
            require(row["learned_prefix"] == prefix or
                    (name == "prefix8k" and panel == "books1" and
                     7988 <= row["learned_prefix"] <= 8162), "Unexpected prefix length")
            for k in "aps":
                require(row["rules_"+k] == budget and HASH.fullmatch(row["hash_"+k]),
                        f"Rule list {panel} {i} {name}")
            for k in "ps":
                extra = row["prefix_"+k]
                require(0 <= row["kept_"+k] <= budget-extra and extra >= 0, "Retention count")
                require(not extra or name in ("moving", "reuse_moving", "joint"), "Stage movement")
            if name in ("main", "long"):
                require(0 <= row["absent"] <= row["unused_bridges"] <= row["bridges"] <= budget
                        and row["unused_bridges"] <= row["unused"] <= budget, "Usage count")
                require(abs(row["weighted_score"]) <= row["weight"] <= row["emitted"] <= 138240,
                        "Emission count")
                require((policy == "tight") == (row["bridges"] == 0), "Bridge restriction")
        a = cell[MAIN]
        require(0 <= a["matched"] <= a["eligible"] <= 64 and
                a["total_gap"] <= 20 * a["matched"] and
                max(abs(a["bridge_score"]), abs(a["control_score"])) <= a["matched"], "Matching")
    keys = {(r["panel"], r["draw"], r["policy"]) for r in independent}
    require(len(independent) == len(keys) == 1080, "Python comparison count")
    for r in independent:
        saved = cells[r["panel"], r["draw"]]["main", r["policy"]]
        require(all(saved[k] == v for k, v in r.items()), "Python/C++ disagreement")
    # Independent pooled estimate using integer sums before any division.
    v = [c[MAIN]["kept_p"]-c[MAIN]["kept_s"] for c in cells.values()]
    primary = next(r for r in load(RESULTS / "summary.csv")
                   if r["metric"] == "main.relaxed.excess" and r["panel"] == "pooled")
    require(isclose(100*sum(v)/(360*1024), float(primary["mean"]), abs_tol=1e-9), "Primary identity")


def check_golden():
    pins = json.loads((ROOT / "replication" / "checksums.json").read_text())
    for name in ("results/protocol.json", "results/uw_public.csv", "results/replication/trials.csv",
                 "results/replication/reference.csv", "replication/PLAN.md", "replication/sources.json"):
        require(name in pins, "Missing integrity record " + name)
    for name, digest in pins.items():
        require(sha256((ROOT / name).read_bytes()).hexdigest() == digest, "Altered file " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots", action="store_true", help="Also compare rendered data and intervals")
    args = parser.parse_args()
    check_golden()
    pilot(ROOT / "results")
    check_inputs()
    check_trials(load(RESULTS / "trials.csv"), load(RESULTS / "reference.csv"))
    from .tables import tables
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "trials.csv").write_bytes((RESULTS / "trials.csv").read_bytes())
        report(root)
        tables(root)
        for f in root.iterdir():
            require(f.read_bytes() == (RESULTS / f.name).read_bytes(), "Stale " + f.name)
        if args.plots:
            from .check_plots import check_plots
            check_plots(root)
    result = next(r for r in load(RESULTS / "summary.csv")
                  if r["panel"] == "pooled" and r["metric"] == "main.relaxed.excess")
    print("Verified input ledger, 360 paired draws, Python replay, secondary results and tables.")
    print(f"Primary estimate {float(result['mean']):.2f} pp "
          f"(conditional 95% interval {float(result['low']):.2f} to {float(result['high']):.2f}).")


if __name__ == "__main__":
    main()
