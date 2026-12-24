"""Summarize paired contrasts. Sampling uncertainty is conditional on these pools."""
from collections import defaultdict
import argparse
import csv
import math
from pathlib import Path
from statistics import mean, variance

from .design import PANELS

NAMES = dict(lang1="Parliament I", lang2="Parliament II", code1="Code I",
             code2="Code II", books1="Books I", books2="Books II", pooled="All panels")
EXTRAS = ("prefix2k", "prefix8k", "prefix7680", "reverse", "pilot_large", "pilot_small",
          "moving", "reuse", "reuse_moving", "joint")
MAIN = ("main", "relaxed")


def load(path):
    with path.open(newline="") as stream:
        return [{k: int(v) if v.lstrip("-").isdecimal() and not k.startswith("hash_") else v
                 for k, v in r.items()} for r in csv.DictReader(stream)]


def index_rows(rows):
    grouped = defaultdict(dict)
    for r in rows:
        cell = grouped[r["panel"], r["draw"]]
        key = r["scenario"], r["policy"]
        if key in cell:
            raise ValueError("Duplicate condition")
        cell[key] = r
    return grouped


def estimate(pairs):
    """Input (stratum, number) pairs. Each stratum receives the same weight."""
    grouped = defaultdict(list)
    for key, x in pairs:
        grouped[key].append(x)
    strata = list(grouped.values())
    center = mean(mean(v) for v in strata)
    se = math.sqrt(sum(variance(v) / len(v) for v in strata)) / len(strata)
    return center, 1.96 * se


def excess(r):
    return 100 * (r["kept_p"] - r["kept_s"]) / r["rules_a"]


def metrics(cell):
    a = cell[MAIN]
    values = {}
    for (name, policy), r in cell.items():
        k = name + "." + policy + "."
        values[k+"excess"] = excess(r)
        values[k+"same"] = 100 * (1 - r["kept_p"] / r["rules_a"])
        values[k+"shift"] = 100 * (1 - r["kept_s"] / r["rules_a"])
        if name not in ("main", "long"):
            continue
        ref = cell[name, "relaxed"]
        values[k+"bpt"] = (1080*128) / r["emitted"]
        values[k+"cost"] = 100 * (1 - ref["emitted"] / r["emitted"])
        values[k+"change"] = excess(r) - excess(ref)
        values[k+"changed"] = int(r["hash_a"] != ref["hash_a"])
        for fld in ("bridges", "absent", "unused", "unused_bridges", "weight"):
            values[k+fld] = r[fld]
            values[k+"delta_"+fld] = r[fld] - ref[fld]
        values[k+"unused_pct"] = 100 * r["unused"] / r["rules_a"]
        if r["bridges"]:
            values[k+"absent_pct"] = 100 * r["absent"] / r["bridges"]
            values[k+"delta_absent_pct"] = 100 * (
                r["absent"] / r["bridges"] - ref["absent"] / ref["bridges"])
        if r["weight"]:
            values[k+"weighted"] = 100 * r["weighted_score"] / r["weight"]
    if ("joint", "relaxed") in cell:
        def e(name):
            return excess(cell[name, "relaxed"])
        j = cell["joint", "relaxed"]
        values["subset"] = excess(a)
        values["joint_any"] = excess(j) + 100 * (j["prefix_p"] - j["prefix_s"]) / j["rules_a"]
        values["joint_change"] = values["joint_any"] - excess(j)
        values["moving_effect"] = e("moving") - e("main")
        values["reuse_effect"] = e("reuse_moving") - e("reuse")
        values["interaction"] = values["reuse_effect"] - values["moving_effect"]
        values["scale_change"] = e("pilot_large") - e("pilot_small")
        for name in ("prefix2k", "prefix8k", "prefix7680", "reverse"):
            values[name + "_change"] = e(name) - e("main")
    return values


def describe(rows):
    summaries = defaultdict(list)
    directions = defaultdict(list)
    match = defaultdict(list)
    for (panel, _), cell in index_rows(rows).items():
        a = cell[MAIN]
        stratum = panel, a["donor"], a["receiver"]
        directions[stratum].append(excess(a))
        for group in (panel, "pooled"):
            match[group].append(a)
            for metric, x in metrics(cell).items():
                summaries[group, metric].append((stratum, x))
    table = []
    for (group, metric), pairs in sorted(summaries.items()):
        n = len(pairs)
        m, hw = estimate(pairs)
        if n not in (12, 60, 72, 360):
            raise ValueError(f"Unexpected denominator for {group}, {metric}: {n}")
        table.append(dict(panel=group, metric=metric, trials=n,
                          mean=f"{m:.9f}", half95=f"{hw:.9f}",
                          low=f"{m-hw:.9f}", high=f"{m+hw:.9f}"))
    by_pair = []
    for (panel, donor, receiver), v in sorted(directions.items()):
        m, hw = estimate([(None, x) for x in v])
        by_pair.append(dict(panel=panel, donor=donor, receiver=receiver, trials=len(v),
                            mean=f"{m:.9f}", half95=f"{hw:.9f}", positive=sum(x > 0 for x in v)))
    matched = []
    for group, v in match.items():
        def total(key):
            return sum(r[key] for r in v)
        n, d = total("matched"), total("eligible")
        matched.append(dict(panel=group, eligible=d, matched=n,
                            coverage=f"{100*n/d:.6f}" if d else "",
                            empty=sum(r["matched"] == 0 for r in v),
                            mean_gap=f"{total('total_gap')/n:.6f}" if n else "",
                            contrast=f"{100*(total('bridge_score')-total('control_score'))/n:.6f}"
                            if n else ""))
    influence = []
    for omit in ("lang", "code", "books", *PANELS):
        sample = [x for (panel, _, _), group in directions.items()
                  if not panel.startswith(omit) for x in group]
        influence.append(dict(excluded=omit, trials=len(sample), mean=f"{mean(sample):.9f}"))
    return {"summary": table, "directions": by_pair, "matching": matched, "influence": influence}


def report(root):
    for name, rows in describe(load(root / "trials.csv")).items():
        with (root / (name+".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    report(p.parse_args().out)
