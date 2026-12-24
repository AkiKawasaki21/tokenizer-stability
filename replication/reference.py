"""Independent Python replay of all primary A/P/S lists and all main policies.

This entry point has no dependency on the compiled engine or its scoring code.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
from pathlib import Path
from time import monotonic

from superword_leak import bpe
from .design import PANELS, POLICIES, draw


def replay(job):
    panel, index = job
    trial = draw(panel, index)
    h = trial.samples("anchor")[0]
    prefix, _ = bpe.fit(bpe.byte_rows(h), 4096, bpe.Policy(False), trial.seed)
    train = [bpe.prefix_encode(records, prefix) for records in trial.samples("base")]
    test = bpe.prefix_encode(trial.test(), prefix)
    results = []
    for name, (relax, guard) in POLICIES.items():
        policy = bpe.Policy(relaxed=relax, support=guard)
        rules = [bpe.fit(rows, 1024, policy, trial.seed)[0] for rows in train]
        a, p, s = rules
        ranks = {pair: i for i, pair in enumerate(a)}
        emitted = sum(len(bpe.encode(row, ranks)) for row in test)
        result = dict(panel=panel, draw=index, policy=name,
                      kept_p=sum(pair in ranks for pair in p),
                      kept_s=sum(pair in ranks for pair in s), emitted=emitted)
        for letter, pairs in zip("aps", rules):
            payload = b"".join(len(tok).to_bytes(4, "big")+tok for pair in pairs for tok in pair)
            result["hash_"+letter] = sha256(payload).hexdigest()
        results.append(result)
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    jobs = [(panel, i) for panel in PANELS for i in range(60)]
    rows = []
    start = monotonic()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for n, group in enumerate(pool.map(replay, jobs), 1):
            rows.extend(group)
            if n == 1 or n % 30 == 0:
                print(f"{n}/{len(jobs)} draws in {monotonic()-start:.1f}s", flush=True)
    args.out.mkdir(exist_ok=True, parents=True)
    with (args.out / "reference.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
