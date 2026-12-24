"""Run all paired fits. Only numeric outcomes and digests leave the data directory."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
from pathlib import Path
from time import monotonic

from ._engine import Rows, fit
from .design import PANELS, POLICIES, draw


def digest(rules):
    h = sha256()
    for pair in rules:
        for x in pair:
            h.update(len(x).to_bytes(4, "big") + x)
    return h.hexdigest()


def matches(flags, counts, scores):
    selected = [i for i, bridge in enumerate(flags) if bridge][:64]
    unused = {i for i, bridge in enumerate(flags) if not bridge}
    pairs = []
    for i in selected:
        candidates = [j for j in range(max(i-20, 0), min(i+21, len(flags)))
                      if j in unused and counts[i] == counts[j]]
        if candidates:
            j = min(candidates, key=lambda j: (abs(i-j), j))
            unused.remove(j)
            pairs.append((i, j))
    return dict(eligible=len(selected), matched=len(pairs),
                bridge_score=sum(scores[i] for i, j in pairs),
                control_score=sum(scores[j] for i, j in pairs),
                total_gap=sum(abs(i-j) for i, j in pairs))


def outcomes(stages, prefixes, budget, held=None, text=None, match=False):
    a, p, s = [m.rules() for m in stages]
    if any(len(set(r)) != len(r) for r in (a, p, s)) or not a:
        raise ValueError("Repeated or empty list")
    if budget != 4096 and any(len(r) != budget for r in (a, p, s)):
        raise ValueError("Unfilled list")
    ps, ss = set(p), set(s)
    scores = [int(r in ps) - int(r in ss) for r in a]
    out = dict(rules_a=len(a), rules_p=len(p), rules_s=len(s),
               kept_p=len(ps.intersection(a)), kept_s=len(ss.intersection(a)),
               prefix_p=0, prefix_s=0, hash_a=digest(a), hash_p=digest(p), hash_s=digest(s))
    if prefixes[1] is not prefixes[0]:
        for name, pref in zip(("p", "s"), prefixes[1:]):
            out["prefix_" + name] = len(set(pref.rules()).intersection(a))
    if held is not None:
        hist = stages[0].encode(held).histogram()
        freqs = hist[-len(a):]
        flags = [len((x+y).split()) >= 2 for x, y in a]
        out.update(emitted=sum(hist), unused=freqs.count(0), bridges=sum(flags),
                   absent=sum((x+y) not in text for (x, y), yes in zip(a, flags) if yes),
                   unused_bridges=sum(flag and not f for flag, f in zip(flags, freqs)),
                   weight=sum(freqs), weighted_score=sum(f*d for f, d in zip(freqs, scores)))
        if match:
            out.update(matches(flags, stages[0].counts, scores))
    return out


def run_one(job):
    panel, index = job
    trial = draw(panel, index)
    test = trial.test()
    # 0xff cannot occur in valid UTF-8, so no match can span two windows.
    text = b"\xff".join(test)
    holdout = Rows(test)
    observations = []
    cache = {}

    def scenario(name, anchors, samples, prefix=4096, budget=1024,
                 reverse=False, policies=("relaxed",), evaluate=False):
        models = []
        encoded = []
        for h, x in zip(anchors, samples):
            key = (id(h), prefix, reverse)
            if key not in cache:
                model = fit(Rows(h), prefix, False, 0, reverse)
                if len(model.counts) != prefix and name != "prefix8k":
                    raise ValueError("Unfilled prefix")
                cache[key] = model, {}
            model, rows = cache[key]
            models.append(model)
            if id(x) not in rows:
                rows[id(x)] = model.encode(Rows(x))
            encoded.append(rows[id(x)])
        held = models[0].encode(holdout) if evaluate else None
        for policy in policies:
            stages = [fit(x, budget, *POLICIES[policy], reverse) for x in encoded]
            observations.append(dict(**trial.key(), scenario=name, policy=policy,
                                     windows=len(samples[0]), prefix=prefix, budget=budget,
                                     learned_prefix=len(models[0].counts),
                                     **outcomes(stages, models, budget, held, text,
                                                name == "main" and policy == "relaxed")))

    h = trial.samples("anchor")
    x = trial.samples("base")
    fixed = (h[0],) * 3
    scenario("main", fixed, x, policies=POLICIES, evaluate=True)
    if index < 12:
        scenario("long", fixed, x, budget=4096, policies=("relaxed", "guard5"), evaluate=True)
        scenario("prefix2k", fixed, x, prefix=2048)
        scenario("prefix8k", fixed, x, prefix=8192)
        scenario("prefix7680", fixed, x, prefix=7680)
        scenario("reverse", fixed, x, reverse=True)
        scenario("pilot_large", fixed, x, prefix=1024, budget=256)
        small = trial.samples("base", small=True)
        small_h = trial.samples("anchor", small=True)
        scenario("pilot_small", (small_h[0],)*3, small, prefix=1024, budget=256)
        reuse = tuple(z[:450] + x[0][450:] for z in h)
        scenario("moving", h, x)
        scenario("reuse", (reuse[0],)*3, x)
        scenario("reuse_moving", reuse, x)
        scenario("joint", x, x)
    return observations, trial.describe()


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="Draw zero only, all panels")
    args = parser.parse_args()
    jobs = [(p, i) for p in PANELS for i in range(1 if args.smoke else 60)]
    start = monotonic()
    results, sample = [], []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for n, (rows, info) in enumerate(pool.map(run_one, jobs), 1):
            results.extend(rows)
            sample.extend(info)
            if n % 12 == 0 or n == 1:
                print(f"{n}/{len(jobs)} trials after {monotonic()-start:.1f}s", flush=True)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "trials.csv", results)
    write_csv(args.out / "samples.csv", sample)
    print(f"Recorded {len(results)} paired conditions")


if __name__ == "__main__":
    main()
