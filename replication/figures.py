"""Vector figures and a repository preview. Read only the retained summaries."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from .report import load, NAMES

INK, TEAL, ORANGE, PALE, GRAY = "#132E43", "#066762", "#B04A19", "#9FBDC0", "#476273"
META = dict(CreationDate=None, ModDate=None)


def style():
    plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans",
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.spines.bottom": False,
                         "font.size": 9, "axes.labelcolor": INK, "text.color": INK,
                         "xtick.color": GRAY, "ytick.color": INK})


def values(root):
    return {(r["panel"], r["metric"]): (float(r["mean"]), float(r["half95"]))
            for r in load(root / "summary.csv")}


def primary(root):
    style()
    v, directions = values(root), load(root / "directions.csv")
    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    fig.subplots_adjust(left=.179, right=.742, top=.853, bottom=.169)
    ax.set_xlim(-.5, 18.5)
    ax.set_ylim(-.49, 6.50)
    ax.set_xticks(range(0, 19, 3))
    ax.set_yticks(range(6, -1, -1), list(NAMES.values()))
    ax.tick_params(length=0, pad=5)
    ax.grid(axis="x", lw=.6, color="#DEEAEB")
    ax.set_axisbelow(True)
    ax.axhspan(-.48, .48, color="#FCF1E9", zorder=-1)
    ax.axhline(.51, color="#DDE7E9", lw=.65)
    for y, name in zip(range(6, -1, -1), NAMES):
        x, h = v[name, "main.relaxed.excess"]
        color = ORANGE if name == "pooled" else TEAL
        dots = [float(r["mean"]) for r in directions if r["panel"] == name]
        if dots:
            ax.scatter(dots, [y+.16]*len(dots), facecolor=PALE, edgecolor="white", lw=.45, s=18)
        center = y - .095 if dots else y
        ax.errorbar(x, center, xerr=h, fmt="D", color=color, ms=3.7, lw=1.5, capsize=2.6)
        ax.text(1.035, y, f"{x:.2f}", ha="left", transform=ax.get_yaxis_transform(),
                va="center", color=color, weight="bold", fontsize=9)
        ax.text(1.175, y, f"[{x-h:.2f}, {x+h:.2f}]", ha="left", transform=ax.get_yaxis_transform(),
                va="center", fontsize=8.25)
    ax.text(1.035, 1.035, "Mean", weight="bold", transform=ax.transAxes, fontsize=8.25)
    ax.text(1.175, 1.035, "95% interval", weight="bold", transform=ax.transAxes, fontsize=8.25)
    ax.set_xlabel("Excess displacement (percentage points)", labelpad=5)
    ax.legend(handles=[Line2D([], [], marker="o", color=PALE, ls="none", ms=5,
                              label="Direction mean"),
                       Line2D([], [], marker="D", color=TEAL, lw=1.25, ms=3.7,
                              label="Panel mean and interval")],
              bbox_to_anchor=(-.01, 1.13), loc="upper left", borderaxespad=0,
              ncol=2, frameon=False, fontsize=8.25, columnspacing=1)
    return fig


def factorial(root):
    style()
    v = values(root)
    fig, ax = plt.subplots(figsize=(3.0, 2.28))
    fig.subplots_adjust(left=.155, bottom=.18, top=.808, right=.95)
    for keys, color, marker, label in [
            (("subset", "moving.relaxed.excess"), TEAL, "o", "No reuse"),
            (("reuse.relaxed.excess", "reuse_moving.relaxed.excess"), ORANGE, "s", "5/6 reuse")]:
        y, h = zip(*(v["pooled", k] for k in keys))
        ax.errorbar([0, 1], y, yerr=h, fmt=marker+"-", ms=4.25, lw=1.45, color=color,
                    label=label, capsize=3)
    ax.set_xticks([0, 1], ["Shared", "Changing"])
    ax.set_xlim(-.22, 1.23)
    ax.set_ylim(9, 15.35)
    ax.set_yticks(range(9, 16, 2))
    ax.grid(axis="y", lw=.6, color="#DEEAEB")
    ax.tick_params(length=0, pad=4)
    ax.set_ylabel("Excess (pp)", labelpad=3)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.30), ncol=2, columnspacing=1,
              frameon=False, fontsize=8, handlelength=1.5)
    return fig


def render(root):
    for fn in (primary, factorial):
        fig = fn(root)
        fig.savefig(root / (fn.__name__ + ".pdf"), metadata=META)
        if fn == primary:
            fig.savefig(root / "primary.png", dpi=220)
        plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    render(p.parse_args().out)
