"""Write TeX rows for supplementary Tables 10 and 11 from the two review CSVs."""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent
SUITES = {"natural": "Language", "programs": "Code", "english": "Books"}


def load():
    rows = {}
    for filename in ("checks.csv", "joint.csv"):
        with (ROOT / filename).open(encoding="utf8", newline="") as stream:
            for record in csv.DictReader(stream):
                key = (record["suite"], record["measure"])
                if key in rows or record["trials"] != "60":
                    raise ValueError(key)
                rows[key] = float(record["mean"]), float(record["half95"])
    return rows


def table(rows, columns):
    output = []
    for suite, name in SUITES.items():
        line = [name]
        for metric, precision, interval in columns:
            mean, width = rows[suite, metric]
            value = f"{mean:.{precision}f}"
            if interval:
                value += rf"\pm {width:.{precision}f}"
            line.append(f"${value}$")
        output.append(" & ".join(line) + r" \\")
    return "\n".join(output) + "\n"


if __name__ == "__main__":
    data = load()
    for n, columns in [
        (10, [("policy_diff_tail", 2, True), ("policy_diff_either", 2, True)]),
        (11, [("separate_relaxed_literal_absent_bridge_count", 2, False),
              ("separate_guard5_literal_absent_bridge_count", 2, False),
              ("separate_guard5_bpt_cost_pct", 3, True)]),
    ]:
        (ROOT / f"table{n}.tex").write_text(table(data, columns), encoding="utf8")
