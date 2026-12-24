"""Reproduce the additional review checks. Run from the project root.

    python3 -B -m review.checks > /tmp/review.csv

Expects the original results/ and DATA_DIR. No downloads or source text output.
"""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import fmean, variance
from unittest.mock import patch

from superword_leak import bpe, data, study


def traced_pools():
    """Track source units before deduplication without changing the actual loader."""
    original = data.windows
    parents = defaultdict(set)
    unit = 0

    def trace(texts):
        nonlocal unit
        rows = set()
        for text in texts:  # one UD sentence, source file or Gutenberg paragraph
            unit += 1
            for block in original([text]):
                rows.add(block)
                parents[block].add(unit)
        return sorted(rows)

    with patch.object(data, "windows", trace):
        pool = data.sources()
    if pool != data.sources():
        raise ValueError("Provenance instrumentation changed the original pools")
    return pool, parents


def original_results():
    with Path("results/cells.csv").open(newline="", encoding="utf8") as file:
        return {(r["suite"], int(r["seed"]), r["mode"], r["policy"]): r
                for r in csv.DictReader(file) if r["records"] == "45"}


def held_out(rules, test, coded):
    """Count literal absence, then count outputs never emitted as final tokens."""
    ranks = {rule: i for i, rule in enumerate(rules)}
    rows = [bpe.encode(r, ranks) for r in coded]
    if [b"".join(r) for r in rows] != test:
        raise ValueError("Encoding failed to conserve input bytes")
    tokens = {token for row in rows for token in row}
    outputs = [left + right for left, right in rules]
    bridges = [q for q in outputs if len(q.split()) >= 2]
    absent = sum(not any(q in x for x in test) for q in bridges)
    return {
        "literal_absent_bridge_count": absent,
        "literal_absent_bridge_pct": 100 * absent / len(bridges),
        "never_emitted_bridge_count": sum(q not in tokens for q in bridges),
        "never_emitted_all_count": sum(q not in tokens for q in outputs),
        "bpt": sum(map(len, test)) / sum(map(len, rows)),
    }


def matching_coverage(rules, counts):
    """Diagnostic only. Match first 16 bridges to unused nonbridges, in rank order."""
    bridge = [len((a + b).split()) >= 2 for a, b in rules]
    selected = [i for i, flag in enumerate(bridge) if flag][:16]
    if len(selected) != 16:
        raise ValueError("Too few reference bridges")
    available = {i for i, flag in enumerate(bridge) if not flag}
    matched = 0
    for i in selected:
        options = [j for j in available if abs(i - j) <= 5 and counts[i] == counts[j]]
        if options:
            available.remove(min(options, key=lambda j: (abs(i - j), j)))
            matched += 1
    return 100 * matched / 16


def separate_holdout(keys, pool, parents, anchor, cases, test, seed):
    """Stress test on new windows from units missing from all training conditions."""
    used = set(test)
    train = set(anchor).union(*cases.values())
    forbidden = set().union(*(parents[b] for b in train))
    rng = Random(seed + 2_000_000)
    other = []
    for key in keys:
        eligible = [b for b in pool[key] if b not in used and parents[b].isdisjoint(forbidden)]
        other.extend(rng.sample(eligible, 36))
    if len(set(other)) != 108 or any(parents[b] & forbidden for b in other):
        raise ValueError("Holdout separation failed")
    return other


def policy_measures(rules_by_policy, test, prefix):
    coded = bpe.prefix_encode(test, prefix)
    row = {}
    for policy, rules in rules_by_policy.items():
        measures = held_out(rules, test, coded)
        row.update({policy + "_" + k: v for k, v in measures.items()})
    row["guard5_bpt_cost_pct"] = 100 * (1 - row["guard5_bpt"] / row["relaxed_bpt"])
    for k in ("literal_absent_bridge_pct", "never_emitted_bridge_count", "never_emitted_all_count"):
        row["guard5_change_" + k] = row["guard5_" + k] - row["relaxed_" + k]
    return row


def trial(suite, pool, parents, saved, rep):
    seed = study.START + rep
    donor, receiver = study.DIRECTIONS[rep % 6]
    anchor, test, cases = study.samples(pool, data.SUITES[suite], seed, donor, receiver)
    training = anchor + cases["base"]
    if len(set(training + test)) != 648 or any(set(test) & set(v) for v in cases.values()):
        raise ValueError("Unexpected window overlap")
    prefix, _ = bpe.fit(bpe.byte_rows(anchor), 1024, study.POLICIES["tight"], seed)
    if len(prefix) != 1024:
        raise ValueError("Prefix did not reach the required budget")

    def fit(rows, policy):
        return bpe.fit(rows, 256, study.POLICIES[policy], seed + 900_000)

    base = bpe.prefix_encode(cases["base"], prefix)
    ref, counts = fit(base, "relaxed")
    comparisons = [fit(bpe.prefix_encode(cases[name], prefix), "relaxed")[0]
                   for name in ("placebo45", "shift45")]
    if any(len(lst) != 256 or len(set(lst)) != 256 for lst in [ref, *comparisons]):
        raise ValueError("Primary comparison requires 256 distinct rules per list")
    p, s = (len(set(ref).intersection(other)) for other in comparisons)
    excess = 100 * (p - s) / 256
    if rep >= 60:
        return {"new_seeds_excess_pp": excess}

    def entry(policy, mode="frozen"):
        return saved[suite, seed, mode, policy]

    def checked(value, expected):
        if not math.isclose(value, float(expected), abs_tol=1e-12):
            raise ValueError((suite, seed, value, expected))

    relaxed = entry("relaxed")
    checked(excess / 100, relaxed["excess_displaced"])
    # Require unambiguous parentage on both sides for a conservative lower bound.
    ids = {next(iter(parents[b])) for b in training if len(parents[b]) == 1}
    overlap = sum(len(parents[b]) == 1 and bool(ids & parents[b]) for b in test)
    row = {
        "original_excess_pp": excess,
        "positive_trial_pct": 100 * (excess > 0),
        "same_parent_holdout_lower_bound_pct": 100 * overlap / len(test),
        "rank5_equal_count_match_pct": matching_coverage(ref, counts),
    }
    # Compute paired changes before estimating the Monte Carlo half-width.
    for mode in ("frozen", "joint"):
        r = entry("relaxed", mode)
        row[mode + "_policy_diff_pp"] = 100 * (
            float(r["excess_displaced"]) - float(entry("tight", mode)["excess_displaced"]))
        row[mode + "_matched_pp"] = 100 * (float(r["matched_bridge"]) - float(r["matched_other"]))
    row["joint_minus_frozen_policy_diff_pp"] = row["joint_policy_diff_pp"] - row["frozen_policy_diff_pp"]
    row["full_minus_cut_pp"] = 100 * (
        float(relaxed["matched_bridge"]) - float(relaxed["early_other"])
        - float(relaxed["excess_bridge16"]) + float(relaxed["excess_other16"]))

    policies = {"relaxed": ref, "guard5": fit(base, "guard5")[0]}
    row.update(policy_measures(policies, test, prefix))
    for policy in policies:
        checked(row[policy + "_bpt"], entry(policy)["bpt"])
        checked(row[policy + "_literal_absent_bridge_count"], entry(policy)["unseen"])
    other = separate_holdout(data.SUITES[suite], pool, parents, anchor, cases, test, seed)
    row.update({"separate_" + k: v for k, v in policy_measures(policies, other, prefix).items()})
    return row


def summarize(run_trial, starts):
    """Aggregate balanced 60-trial blocks with one Monte Carlo variance per direction."""
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["suite", "first_seed", "trials", "measure", "mean", "half95", "min", "max"])
    for suite in data.SUITES:
        for start in starts:
            print(suite, study.START + start, file=sys.stderr, flush=True)
            rows = [run_trial(suite, i) for i in range(start, start + 60)]
            for name in rows[0]:
                values = [r[name] for r in rows]
                # The design cycles through the six directions in a fixed order.
                width = 1.96 * math.sqrt(sum(variance(values[j::6]) / 10 for j in range(6))) / 6
                stats = (fmean(values), width, min(values), max(values))
                writer.writerow([suite, study.START + start, len(rows), name, *(f"{x:.6f}" for x in stats)])
            sys.stdout.flush()


if __name__ == "__main__":
    pool, parents = traced_pools()
    saved = original_results()
    summarize(lambda suite, rep: trial(suite, pool, parents, saved, rep), (0, 60))
