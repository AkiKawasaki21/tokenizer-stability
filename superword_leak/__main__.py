"""Repository entry point. No web calls except the explicit fetch command."""
from pathlib import Path
import argparse
from . import audit, data, report, study


def main():
    parser = argparse.ArgumentParser(prog="python -m superword_leak")
    parser.add_argument("--out", type=Path, default=Path("results"), help="output directory (default results)")
    cmd = parser.add_subparsers(required=True, dest="action")
    cmd.add_parser("fetch", help="download or verify the pinned files under DATA_DIR")
    cmd.add_parser("smoke", help="run one seed per suite, under OUT/smoke, using DATA_DIR")
    cmd.add_parser("study", help="train on the public, known-mixture windows")
    cmd.add_parser("audit", help="descriptive counts on the four pinned UW files")
    cmd.add_parser("report", help="all tables and figures from the stored aggregates")
    cmd.add_parser("verify", help="recompute and check saved tables without data downloads")
    cmd.add_parser("table", help="one table from stored aggregates").add_argument("id", type=int, choices=range(1,report.NUM_TABLES+1))
    cmd.add_parser("figure", help="one figure from stored aggregates").add_argument("id", type=int, choices=range(1,report.NUM_FIGURES+1))
    args = parser.parse_args()
    root = args.out
    if args.action == "fetch":
        data.fetch()
    elif args.action == "study":
        study.run(root)
    elif args.action == "smoke":
        study.run(root / "smoke", smoke=True)
    elif args.action == "audit":
        audit.audit(root)
    elif args.action == "table":
        report.table(args.id, root)
    elif args.action == "figure":
        report.figure(args.id, root)
    elif args.action == "verify":
        report.verify(root)
    elif args.action == "report":
        for n in range(1, report.NUM_TABLES+1):
            report.table(n, root)
        for n in range(1, report.NUM_FIGURES+1):
            report.figure(n, root)


if __name__ == "__main__":
    main()
