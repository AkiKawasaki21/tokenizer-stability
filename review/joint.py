"""Joint-training sensitivity to the definition of rule survival."""
import math

from superword_leak import bpe, data, study
from review.checks import original_results, summarize


def trial(suite, pool, saved, rep):
    seed = study.START + rep
    _, _, cases = study.samples(pool, data.SUITES[suite], seed, *study.DIRECTIONS[rep % 6])
    policies = ("tight", "relaxed")
    prefixes = []
    tails = {policy: [] for policy in policies}
    for condition in ("base", "placebo45", "shift45"):
        texts = cases[condition]
        prefix, _ = bpe.fit(bpe.byte_rows(texts), 1024, study.POLICIES["tight"], seed)
        prefixes.append(prefix)
        rows = bpe.prefix_encode(texts, prefix)
        for policy in policies:
            suffix, _ = bpe.fit(rows, 256, study.POLICIES[policy], seed)
            if len(set(prefix + suffix)) != 1280:
                raise ValueError("Expected 1,280 unique rules")
            tails[policy].append(suffix)

    out = {}
    for policy in policies:
        a, p, s = tails[policy]
        source = saved[suite, seed, "joint", policy]
        for score, before, after in (("tail", p, s), ("either", prefixes[1] + p, prefixes[2] + s)):
            key = policy + "_" + score
            out[key] = 100 * (len(set(a) & set(before)) - len(set(a) & set(after))) / 256
            if score == "tail" and not math.isclose(out[key], 100 * float(source["excess_displaced"])):
                raise ValueError("Joint baseline mismatch")
            if policy == "relaxed":
                stats = study.matched_displacement(a, before, after)
                out["matched_" + score] = 100 * (stats["matched_bridge"] - stats["matched_other"])
                if score == "tail":
                    old = float(source["matched_bridge"]) - float(source["matched_other"])
                    if not math.isclose(out["matched_tail"], 100 * old):
                        raise ValueError("Joint matching mismatch")
        for i, name in ((1, "placebo"), (2, "shift")):
            out[policy + "_" + name + "_moved"] = 100 * len(set(a) & set(prefixes[i])) / 256
    for score in ("tail", "either"):
        out["policy_diff_" + score] = out["relaxed_" + score] - out["tight_" + score]
    out["matched_change"] = out["matched_either"] - out["matched_tail"]
    return out


if __name__ == "__main__":
    pool = data.sources()
    saved = original_results()
    summarize(lambda suite, rep: trial(suite, pool, saved, rep), (0,))
