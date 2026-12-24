"""Compare both engines on whole training and evaluation draws, including token order."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path

from superword_leak import bpe
from ._engine import Rows, fit
from .design import draw, PANELS, POLICIES


def fingerprint(rules, counts, encoded):
    h = sha256()
    for (a, b), n in zip(rules, counts, strict=True):
        for data in (a, b, n.to_bytes(4, "big")):
            h.update(len(data).to_bytes(4, "big") + data)
    for row in encoded:
        h.update(len(row).to_bytes(4, "big"))
        for token in row:
            h.update(len(token).to_bytes(4, "big") + token)
    return h.hexdigest()


def check(panel):
    trial = draw(panel, 0)
    a = trial.samples("base")[0]
    h = trial.samples("anchor")[0]
    test = trial.test()
    prefix = fit(Rows(h), 4096)
    reference = bpe.fit(bpe.byte_rows(h), 4096, bpe.Policy(False), trial.seed)
    train, held = prefix.encode(Rows(a)), prefix.encode(Rows(test))
    py_train = bpe.prefix_encode(a, reference[0])
    py_test = bpe.prefix_encode(test, reference[0])
    if ((prefix.rules(), prefix.counts) != reference or py_train != train.unpack()
            or py_test != held.unpack()):
        raise ValueError("Prefix disagreement for " + panel)
    result = {"prefix": fingerprint(*reference, py_test)}
    for name, (relax, guard) in POLICIES.items():
        stage = fit(train, 1024, relax, guard)
        expected = bpe.fit(py_train, 1024, bpe.Policy(relax, support=guard), trial.seed)
        ranks = {pair: i for i, pair in enumerate(expected[0])}
        py_rows = [bpe.encode(row, ranks) for row in py_test]
        if (stage.rules(), stage.counts) != expected or stage.encode(held).unpack() != py_rows:
            raise ValueError(f"Continuation disagreement for {panel} {name}")
        result[name] = fingerprint(*expected, py_rows)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=2)
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = dict(zip(PANELS, pool.map(check, PANELS)))
    (args.out / "parity.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
    print("Agreement for all six draws, three policies, both stages and all test token sequences.")


if __name__ == "__main__":
    main()
