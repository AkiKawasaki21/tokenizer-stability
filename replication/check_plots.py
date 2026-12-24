"""Compare plotted artist positions and actual error segments against the CSVs."""
from math import isclose
from shutil import copyfile
from unittest.mock import patch

from matplotlib.container import ErrorbarContainer
from matplotlib import pyplot as plt

from superword_leak.report import figure, NAMES as PILOT
from .figures import primary, factorial
from .prepare import RESULTS
from .report import NAMES, load


def near(x, y):
    if not isclose(float(x), float(y), rel_tol=1e-10, abs_tol=1e-9):
        raise ValueError(f"Figure mismatch {x}, expected {y}")


def compare(fig, expected):
    groups = [c for ax in fig.axes for c in ax.containers if isinstance(c, ErrorbarContainer)]
    n = 0
    for group, (axis, values) in zip(groups, expected, strict=True):
        line, _, (errors,) = group.lines
        coords = line.get_xydata()
        for point, ends, (v, hw) in zip(coords, errors.get_segments(), values, strict=True):
            near(point[axis], v)
            near(ends[0, axis], float(v)-float(hw))
            near(ends[1, axis], float(v)+float(hw))
            n += 1
    plt.close(fig)
    return n


def check_plots(tmp):
    old = RESULTS.parent
    for filename in ("cells.csv", "uw_public.csv", "protocol.json"):
        copyfile(old / filename, tmp / filename)
    expected = {
        1: [(1, [(r[k], r[k+"_half95"]) for k in
                 ("excess_first32", "excess_first64", "excess_first128", "excess_displaced")])
            for r in load(old / "table9.csv")],
        2: [(0, [(r[k], r[k+"_half95"])]) for r in load(old / "table3.csv")
            for k in ("naive_diff", "full_first_diff", "matched_diff")],
        3: []}
    policy = {(r["suite"], r["policy"]): r for r in load(old / "table4.csv")}
    for metric in ("bpt_cost_pct", "diff_pp"):
        for panel in PILOT:
            selected = [policy[panel, p] for p in ("random4", "guard5", "guard8", "prune6", "tight")]
            expected[3].append((0, [(r[metric], r[metric+"_half95"]) for r in selected]))
    total = 0
    for number, series in expected.items():
        with patch.object(plt, "close"):
            figure(number, tmp)
            fig = plt.gcf()
        total += compare(fig, series)
    src = {(r["panel"], r["metric"]): (r["mean"], r["half95"])
           for r in load(RESULTS / "summary.csv")}
    fig = primary(tmp)
    points = [float(p[0]) for c in fig.axes[0].collections
              if c.__class__.__name__ == "PathCollection" for p in c.get_offsets()]
    directions = load(RESULTS / "directions.csv")
    for x, y in zip(points, [r["mean"] for p in NAMES for r in directions if r["panel"] == p],
                    strict=True):
        near(x, y)
    total += compare(fig, [(0, [src[p, "main.relaxed.excess"]]) for p in NAMES])
    total += compare(factorial(tmp), [
        (1, [src["pooled", "subset"], src["pooled", "moving.relaxed.excess"]]),
        (1, [src["pooled", "reuse.relaxed.excess"], src["pooled", "reuse_moving.relaxed.excess"]])])
    print(f"Verified {total} plotted estimates with both interval endpoints and {len(points)} direction means.")
