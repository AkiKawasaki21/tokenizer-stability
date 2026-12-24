"""Read a single paired trial and recompute its effect without a network or compiler."""
import argparse
from .report import load, NAMES
from .prepare import RESULTS, PANELS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", choices=PANELS, default="lang1")
    parser.add_argument("--draw", type=int, choices=range(60), default=0, metavar="0-59")
    args = parser.parse_args()
    row = next(r for r in load(RESULTS / "trials.csv")
               if (r["panel"], r["draw"], r["scenario"], r["policy"]) ==
               (args.panel, args.draw, "main", "relaxed"))
    n, p, s = row["rules_a"], row["kept_p"], row["kept_s"]
    print(f"{NAMES[args.panel]}, draw {args.draw}, {row['donor']} to {row['receiver']}")
    print(f"{'Same source':17} {p:4}/{n} rules retained, {100*(n-p)/n:.2f}% displaced")
    print(f"{'Switched source':17} {s:4}/{n} rules retained, {100*(n-s)/n:.2f}% displaced")
    print(f"Excess = 100 × ({p} − {s}) / {n} = {100*(p-s)/n:.2f} percentage points")


if __name__ == "__main__":
    main()
