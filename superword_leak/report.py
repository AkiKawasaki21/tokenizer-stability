"""Deterministic, paired summaries. Raw conditions are never treated as independent."""
from __future__ import annotations
from collections import defaultdict
from hashlib import sha256
from math import sqrt, isclose
from pathlib import Path
from statistics import fmean, variance
import csv
import json
from .data import SUITES
from .study import DELTAS, DIRECTIONS, POLICIES, REPEATS, START, write_csv

NAMES = {"natural": "Language", "programs": "Code", "english": "Books"}
POLICY_LABEL = {"tight": "Tight", "relaxed": "Relaxed", "prune6": "Floor6",
                "random4": "Rand4", "guard5": "Guard5", "guard8": "Guard8"}
POLICY_ORDER = tuple(POLICY_LABEL)
NUM_TABLES = 9
NUM_FIGURES = 3


def read(path: Path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def cells(root: Path):
    label = {"suite", "mode", "policy", "donor", "receiver"}
    return [{k: (x if k in label else float(x) if x else None) for k, x in row.items()}
            for row in read(root / "cells.csv")]


def group(rows, suite, policy="relaxed", mode="frozen", records=45):
    return sorted((r for r in rows if (r["suite"], r["policy"], r["mode"], r["records"])
                   == (suite, policy, mode, records)), key=lambda r: r["seed"])


def interval(rows, measure):
    """Equal-weighted six-direction mean, normal Monte Carlo half-width.

    Conditional on the finite windows and fixed direction allocation, not a
    confidence interval for generalization to new corpora or to other languages.
    """
    groups = defaultdict(list)
    for x in rows:
        val = measure(x)
        if val is None:
            raise ValueError("incomplete cell")
        groups[x["donor"], x["receiver"]].append(val)
    if len(groups) != len(DIRECTIONS) or any(len(v) < 2 for v in groups.values()):
        raise ValueError("need all directions and replication for an interval")
    width = 1.96 * sqrt(sum(variance(v) / len(v) for v in groups.values())) / len(groups)
    return fmean(fmean(v) for v in groups.values()), width


def fmt(v, digits=2):
    return f"{0 if abs(v) < 0.5*10**(-digits) else v:.{digits}f}"


def add_ci(target, name, rows, fn):
    avg, width = interval(rows, fn)
    target[name] = avg
    target[name + "_half95"] = width


def paired(rows, other, variable, multiplier=100):
    assert [r["seed"] for r in rows] == [r["seed"] for r in other]
    baseline = {r["seed"]: r[variable] for r in other}
    return lambda r: multiplier * (r[variable] - baseline[r["seed"]])


def build_table(number: int, source: Path):
    raw = cells(source)
    records, tex = [], []
    meta = json.loads((source / "protocol.json").read_text())
    def emit(item, columns):
        records.append(item)
        tex.append(" & ".join(str(c) for c in columns) + r" \\")
    for suite, title in NAMES.items():
        rows = group(raw, suite)
        tight = group(raw, suite, "tight")
        if number == 1:
            for cat in SUITES[suite]:
                item = {"suite": suite, "source": cat, "windows": meta["datasets"][cat]}
                emit(item, [title, cat, f'{item["windows"]:,}'])
        elif number == 2:
            for rule in ("tight", "relaxed"):
                rec = group(raw, suite, rule)
                item = {"suite": suite, "policy": rule}
                for k in ("placebo_displaced", "shift_displaced", "excess_displaced", "excess_ranked"):
                    add_ci(item, k, rec, lambda r: 100 * r[k])
                add_ci(item, "versus_tight", rec, paired(rec, tight, "excess_displaced"))
                emit(item, [title, POLICY_LABEL[rule], fmt(item["placebo_displaced"], 1),
                            fmt(item["shift_displaced"], 1), fmt(item["excess_displaced"]),
                            fmt(item["excess_displaced_half95"])])
        elif number == 3:
            item = {"suite": suite, "n": len(rows)}
            for k in ("matched_bridge", "matched_other"):
                add_ci(item, k, rows, lambda r: 100 * r[k])
            add_ci(item, "matched_diff", rows, lambda r: 100*(r["matched_bridge"] - r["matched_other"]))
            add_ci(item, "naive_diff", rows, lambda r: 100*(r["excess_bridge16"] - r["excess_other16"]))
            add_ci(item, "full_first_diff", rows, lambda r: 100*(r["matched_bridge"] - r["early_other"]))
            add_ci(item, "matching_increment", rows, lambda r: 100*(r["early_other"] - r["matched_other"]))
            item["rank_gap"] = fmean(r["matched_gap"] for r in rows)
            emit(item, [title, fmt(item["matched_bridge"]), fmt(item["matched_other"]),
                        fmt(item["matched_diff"]), fmt(item["matched_diff_half95"]), fmt(item["rank_gap"])])
        elif number == 4:
            for rule in POLICY_ORDER:
                rec = group(raw, suite, rule)
                item = {"suite": suite, "policy": rule}
                for k in ("base_merges", "bridges", "unseen", "bpt", "base_bpt"):
                    item[k] = fmean(r[k] for r in rec)
                add_ci(item, "excess_pp", rec, lambda r: 100*r["excess_displaced"])
                add_ci(item, "diff_pp", rec, paired(rec, rows, "excess_displaced"))
                ref_bpt = {r["seed"]:r["bpt"] for r in rows}
                add_ci(item, "bpt_cost_pct", rec, lambda r: 100*(1-r["bpt"]/ref_bpt[r["seed"]]))
                add_ci(item, "unseen_diff", rec, paired(rec, rows, "unseen", 1))
                emit(item, [title, POLICY_LABEL[rule], fmt(item["base_merges"], 1), fmt(item["bridges"], 1),
                            fmt(item["unseen"], 1), fmt(item["bpt"], 4), fmt(item["bpt_cost_pct"]),
                            fmt(item["excess_pp"]), fmt(item["diff_pp"]), fmt(item["diff_pp_half95"])])
        elif number == 5:
            for rule in ("tight", "relaxed"):
                rec = group(raw, suite, rule, "joint")
                item = {"suite": suite, "policy": rule}
                for k in ("placebo_displaced", "shift_displaced", "excess_displaced"):
                    add_ci(item, k, rec, lambda r: 100*r[k])
                add_ci(item, "versus_frozen", rec, paired(rec, group(raw, suite, rule), "excess_displaced"))
                add_ci(item, "versus_tight", rec, paired(rec, group(raw, suite, "tight", "joint"), "excess_displaced"))
                emit(item, [title, POLICY_LABEL[rule], fmt(item["placebo_displaced"], 1),
                            fmt(item["shift_displaced"], 1), fmt(item["excess_displaced"]),
                            fmt(item["excess_displaced_half95"])])
        elif number == 6 and suite == "natural":
            for item in read(source / "uw_public.csv"):
                emit(item, [item["release"], item["common_prefix"], item["shared_set"],
                            item["ascii_bridges"], item["first_1based"] or "--"])
        elif number == 7:
            for src, target in DIRECTIONS:
                d, r = SUITES[suite][src], SUITES[suite][target]
                rec = [x for x in rows if x["donor"] == d and x["receiver"] == r]
                item = {"suite": suite, "donor": d, "receiver": r, "n": len(rec)}
                for k in ("excess_displaced", "excess_ranked"):
                    item[k] = 100*fmean(x[k] for x in rec)
                emit(item, [title, d, r, fmt(item["excess_displaced"]), fmt(item["excess_ranked"])])
        elif number == 8:
            for rule in POLICY_ORDER:
                rec = group(raw, suite, rule)
                ok = [r for r in rec if r["excess_first32"] is not None]
                item = {"suite": suite, "policy": rule, "n32": len(ok)}
                item["first32"] = 100*fmean(r["excess_first32"] for r in ok)
                item["rng_pp"] = 100*fmean(r["rng_only"] for r in rec)
                item["ranked_pp"] = 100*fmean(r["excess_ranked"] for r in rec)
                emit(item, [title, POLICY_LABEL[rule], len(ok), fmt(item["first32"]),
                            fmt(item["rng_pp"]), fmt(item["ranked_pp"])])
        elif number == 9:
            for delta in DELTAS:
                rec = group(raw, suite, records=delta)
                item = {"suite": suite, "records": delta}
                for k in ("excess_first32", "excess_first64", "excess_first128", "excess_displaced"):
                    add_ci(item, k, rec, lambda r: 100*r[k])
                emit(item, [title, delta] + [fmt(item[k]) for k in
                      ("excess_first32", "excess_first64", "excess_first128", "excess_displaced")])
    return records, "\n".join(tex) + "\n"


def table(number, root):
    data, tex = build_table(number, root)
    dest = root / f"table{number}"
    write_csv(dest.with_suffix(".csv"), data)
    dest.with_suffix(".tex").write_text(tex, encoding="utf8")


def figure(number, root):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    plt.rcParams.update({"pdf.fonttype":42, "axes.spines.top":False, "axes.spines.right":False,
                         "font.size":9, "axes.labelsize":9, "font.family":"DejaVu Sans"})
    colors = ["#096f7b", "#c15221", "#565282"]
    if number == 1:
        stats, _ = build_table(9, root)
        fig, axes = plt.subplots(1, 3, figsize=(6.28, 2.45), sharey=True)
        for ax, (s, title) in zip(axes, NAMES.items()):
            for idx, item in enumerate(x for x in stats if x["suite"] == s):
                cols = ["excess_first32","excess_first64","excess_first128","excess_displaced"]
                ax.errorbar(range(4), [item[c] for c in cols], yerr=[item[c+"_half95"] for c in cols],
                            color=colors[idx], marker=["o","s"][idx], capsize=2, lw=1.4, ms=3,
                            label=["18 replaced","45 replaced"][idx])
            ax.set_title(title, fontsize=10)
            ax.axhline(0,linewidth=.6,color="#7e8388")
            ax.set_xticks(range(4), ("32","64","128","256"))
            ax.set_xlabel("First k rules")
        axes[0].set_ylabel("Excess change (pp)")
        handles, labels = axes[-1].get_legend_handles_labels()
        fig.legend(handles, labels, ncol=2, frameon=False, loc="lower center")
        fig.subplots_adjust(left=.10, bottom=.32, right=.98, wspace=.14, top=.87)
    elif number == 2:
        stats, _ = build_table(3, root)
        fig, ax = plt.subplots(figsize=(3.04, 2.15))
        for j, row in enumerate(stats):
            for i, key in enumerate(("naive_diff", "full_first_diff", "matched_diff")):
                ax.errorbar(row[key], 2-j+.19*(1-i), xerr=row[key+"_half95"],
                            color=colors[i], marker=["o","s","^"][i], ms=4, capsize=2, elinewidth=1.2,
                            label=(["Cut","Full","Matched"][i] if j==0 else None))
        ax.axvline(0, color="#555", lw=.7)
        ax.set_yticks([2,1,0], list(NAMES.values()))
        ax.set_ylim(-.55,2.60)
        ax.set_xlabel("Bridge minus other (pp)")
        ax.legend(loc="lower center", bbox_to_anchor=(.43,-.68), ncol=3, frameon=False, fontsize=8,
                  handlelength=.8, columnspacing=1.1)
        fig.subplots_adjust(left=.243,bottom=.39,right=.95,top=.97)
    elif number == 3:
        stats, _ = build_table(4, root)
        fig, axes = plt.subplots(1, 2, figsize=(6.28, 2.85))
        relevant = ["random4", "guard5", "guard8", "prune6", "tight"]
        for ax, key, label in zip(axes, ["bpt_cost_pct", "diff_pp"],
                                   ["Compression cost (%)", "Excess change vs relaxed (pp)"]):
            for i, (s, title) in enumerate(NAMES.items()):
                rec = {x["policy"]: x for x in stats if x["suite"] == s}
                ax.errorbar([rec[k][key] for k in relevant],
                            [4 - j + (.2 - .2*i) for j in range(5)],
                            xerr=[rec[k][key+"_half95"] for k in relevant],
                            color=colors[i], ls="none", marker=["o","s","^"][i], capsize=2,
                            ms=3.5, elinewidth=1, label=title)
            ax.set_yticks([4,3,2,1,0], [POLICY_LABEL[k] for k in relevant])
            ax.axvline(0, lw=.75, color="#50545b")
            ax.set_xlabel(label)
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
        fig.subplots_adjust(left=.11,bottom=.29,top=.98,right=.97,wspace=.42)
    else:
        raise ValueError(number)
    fig.savefig(root / f"figure{number}.pdf", metadata={"CreationDate":None,"ModDate":None})
    plt.close(fig)


def verify(root):
    meta = json.loads((root / "protocol.json").read_text())
    if sha256((root / "cells.csv").read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("Raw result checksum mismatch")
    raw = cells(root)
    expected = {(s, START+i, mode, policy, count) for s in SUITES for i in range(REPEATS)
                for mode in ("joint", "frozen")
                for policy in (POLICIES if mode=="frozen" else ("tight","relaxed"))
                for count in (DELTAS if mode=="frozen" else (45,))}
    keys = {(r["suite"], r["seed"], r["mode"], r["policy"], r["records"]) for r in raw}
    if keys != expected or len(keys) != len(raw):
        raise ValueError("Missing or duplicated trial")
    for row in raw:
        if not isclose(row["excess_displaced"], row["shift_displaced"] - row["placebo_displaced"]):
            raise ValueError("Unpaired difference")
        if row["unseen"] > row["bridges"] or row["bridges"] > row["base_merges"]:
            raise ValueError("Impossible bridge counts")
    if len(read(root / "uw_public.csv")) != 4:
        raise ValueError("Missing UW release")
    for n in range(1, NUM_TABLES+1):
        records, tex = build_table(n, root)
        if (root / f"table{n}.tex").read_text(encoding="utf8") != tex:
            raise ValueError(f"Stale table {n} LaTeX")
        saved = read(root / f"table{n}.csv")
        if len(saved) != len(records):
            raise ValueError(f"Stale table {n} row count")
        for a, b in zip(records, saved):
            for key, v in a.items():
                good = isclose(v, float(b[key]), abs_tol=1e-11) if isinstance(v, float) else str(v) == b[key]
                if not good:
                    raise ValueError(f"Stale table {n} cell {key}")
    for n in range(1, NUM_FIGURES+1):
        if not (root / f"figure{n}.pdf").read_bytes().startswith(b"%PDF-"):
            raise ValueError(f"Missing figure {n}")
    print(f"Verified {len(raw)} paired rows, {NUM_TABLES} recomputed tables, "
          f"{NUM_FIGURES} figure files and four public audit rows.")
