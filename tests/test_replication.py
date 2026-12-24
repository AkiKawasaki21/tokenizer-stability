"""Synthetic parity tests need no corpus files."""
from collections import Counter, defaultdict
from itertools import chain
from random import Random
import unittest
from unittest.mock import patch

from replication import design
from replication.prepare import include
from replication.report import estimate, excess
from superword_leak.bpe import Policy, byte_rows, encode, fit as python_fit
try:
    from replication._engine import Rows, fit
    from replication.run import matches
except ModuleNotFoundError:
    Rows = None


def recount(data, budget, reverse, guard):
    """Exhaustive pair recount, including reverse ties, on tiny normalized examples."""
    rows = byte_rows(data)
    rules, counts = [], []
    for _ in range(budget):
        freq, support = Counter(), defaultdict(set)
        for i, row in enumerate(rows):
            for p in zip(row, row[1:]):
                freq[p] += 1
                support[p].add(i)
        choices = [p for p, n in freq.items() if n >= 2
                   and len(b"".join(p).split()) <= 4
                   and (len(b"".join(p).split()) < 2 or len(support[p]) >= guard)]
        if not choices:
            break
        n = max(freq[p] for p in choices)
        best = (max if reverse else min)(p for p in choices if freq[p] == n)
        rules.append(best)
        counts.append(n)
        rows = [encode(row, {best: 0}) for row in rows]
    return rules, counts, rows


@unittest.skipIf(Rows is None, "Build the extension with python -m replication.build")
class EngineTests(unittest.TestCase):
    def test_recount_both_tie_orders(self):
        rng = Random(120)
        for _ in range(5):
            data = [b" ".join(rng.choices([b"x", b"aa", b"xyz", b"bbbb", "á".encode()], k=13))
                    for _ in range(16)]
            for guard in (0, 5):
                for reverse in (False, True):
                    model = fit(Rows(data), 30, True, guard, reverse)
                    self.assertEqual((model.rules(), model.counts, model.encode(Rows(data)).unpack()),
                                     recount(data, 30, reverse, guard))

    def test_leftmost_overlaps(self):
        data = Rows([b"aaaaa", b"", b"x"])
        m = fit(data, 1)
        self.assertEqual(m.counts, [4])
        self.assertEqual(m.encode(data).unpack(), [(b"aa", b"aa", b"a"), (), (b"x",)])

    def test_prefix_and_guard(self):
        data = [b" xx xx yy"] * 4 + [b" zz yy"] * 6
        p = fit(Rows(data), 3)
        train = p.encode(Rows(data))
        self.assertEqual((p.rules(), p.counts), python_fit(byte_rows(data), 3, Policy(False), 0))
        for g in (0, 5):
            m = fit(train, 20, True, g)
            self.assertEqual((m.rules(), m.counts),
                             python_fit(train.unpack(), 20, Policy(True, support=g), 0))
            with self.assertRaises(ValueError):
                m.encode(Rows(data))

    def test_matching(self):
        d = matches([False, True, False, True], [5, 5, 5, 6], [0, 1, -1, 0])
        self.assertEqual((d["eligible"], d["matched"], d["control_score"]), (2, 1, 0))
        self.assertEqual(matches([True]*21+[False], [5]+[3]*20+[5], [0]*22)["matched"], 0)


class AnalysisTests(unittest.TestCase):
    def test_stratified_error(self):
        m, h = estimate([("a", 2), ("a", 4), ("b", 11), ("b", 11)])
        self.assertEqual(m, 7)
        self.assertAlmostEqual(h, .98)
        self.assertEqual(excess({"kept_p": 4, "kept_s": 5, "rules_a": 10}), -10)

    def test_code_filter(self):
        cpp = dict(prefix="src", label="cpp")
        self.assertTrue(include("src/io/file.cc", cpp))
        for name in ("src/mock/a.cc", "src/unit_test.cc", "src/third_party/f.cpp",
                     "src/file.pb.cc", "src/file_benchmark.cc", "other/io.cpp"):
            self.assertFalse(include(name, cpp))
        self.assertFalse(include("x/src/test/java/Y.java", dict(prefix=".", label="java")))

    def test_design(self):
        banks = {}
        for label in design.PANELS["code1"].split():
            for role in design.ROLES:
                banks[label, role] = [[b"aaaa" + f"{label}/{role}/{b}/{i}".encode()
                                       for i in range(700)] for b in range(2)]
        with patch("replication.design.pools", return_value=banks):
            t = design.draw("code1", 17)
        a, p, s = t.samples("base")
        h, _, _ = t.samples("anchor")
        self.assertEqual(len(set(chain(a, h, t.test()))), 6480)
        self.assertEqual(p[450:], a[450:])
        self.assertEqual(s[450:], a[450:])
        self.assertEqual(len(set(chain(a, p, s))), 3600)
        self.assertEqual(sum(b"/0/" in r for r in s), 1350)
        for small, full in zip(t.samples("base", True), (a, p, s)):
            self.assertTrue(set(small) <= set(full))
