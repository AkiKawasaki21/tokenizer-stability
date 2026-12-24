"""LaTeX rows for the replication paper, generated from the retained CSVs."""
import argparse
from pathlib import Path
from .report import load, NAMES


def tables(root):
    stats = {(r["panel"], r["metric"]): (float(r["mean"]), float(r["half95"]))
             for r in load(root / "summary.csv")}

    def val(metric, panel="pooled", places=2, interval=False):
        v, h = stats[panel, metric]
        body = f"{v:.{places}f}"
        if interval:
            body += rf"\pm {h:.{places}f}"
        return "$" + body + "$"

    def save(name, rows):
        (root / (name + ".tex")).write_text(
            "".join(" & ".join(row) + r" \\" + "\n" for row in rows))

    primary = []
    for p, label in NAMES.items():
        primary.append([label, val("main.relaxed.same", p), val("main.relaxed.shift", p),
                        val("main.relaxed.excess", p), val("main.relaxed.weighted", p, 2, True),
                        val("main.relaxed.weight", p, 0), val("main.tight.change", p, 2, True)])
    primary[-1][0] = r"\midrule " + primary[-1][0]
    save("panels", primary)
    robustness = []
    for name, k, n, prefix, budget in [
            ("Small sample", "pilot_small.relaxed.excess", "270", "1,024", "256"),
            ("More text", "pilot_large.relaxed.excess", "2,700", "1,024", "256"),
            ("Short prefix", "prefix2k.relaxed.excess", "2,700", "2,048", "1,024"),
            ("Main subset", "subset", "2,700", "4,096", "1,024"),
            ("Reverse ties", "reverse.relaxed.excess", "2,700", "4,096", "1,024"),
            ("Longer prefix", "prefix7680.relaxed.excess", "2,700", "7,680", "1,024"),
            ("Capped prefix", "prefix8k.relaxed.excess", "2,700", r"$\leq$8,192", "1,024"),
            ("Long continuation", "long.relaxed.excess", "2,700", "4,096", "4,096")]:
        robustness.append([name, n, prefix, budget, val(k, interval=True)])
    save("budgets", robustness)
    usage = []
    for name, size, policies in [("main", "1,024", ("relaxed", "guard5", "tight")),
                                 ("long", "4,096", ("relaxed", "guard5"))]:
        for policy in policies:
            path = f"{name}.{policy}."
            line = [size, policy.capitalize(), val(path+"bridges", places=1),
                    val(path+"absent", places=1), val(path+"absent_pct", places=2)
                    if policy != "tight" else "---", val(path+"unused", places=1),
                    val(path+"bpt", places=4)]
            usage.append(line)
    usage[3][0] = r"\midrule " + usage[3][0]
    save("usage", usage)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    tables(p.parse_args().out)
