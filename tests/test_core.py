import random
import tempfile
import unittest
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from superword_leak import data
from superword_leak.bpe import Policy, fit, byte_rows, bridge, encode, prefix_encode, bpt
from superword_leak.study import change, ranked_change, contrast, matched_displacement, samples, unseen_bridges
from superword_leak.audit import structural


def naive_fit(rows, budget, policy, seed):
    """Slow independent full recount, used only for tiny test problems."""
    rng = random.Random(seed)
    rules, frequencies = [], []
    for _ in range(budget):
        counts = Counter()
        members = defaultdict(set)
        for j, row in enumerate(rows):
            for pair in zip(row, row[1:]):
                s = b"".join(pair)
                if (not policy.relaxed and b" " in pair[1]) or len(s.split()) > policy.cap:
                    continue
                counts[pair] += 1
                members[pair].add(j)
        options = sorted((-cnt, pair) for pair, cnt in counts.items()
                         if cnt >= policy.minimum and
                         (len(b"".join(pair).split()) < 2 or len(members[pair]) >= policy.support))
        if not options:
            break
        n, pair = options[0] if policy.top == 1 else rng.choice(options[:policy.top])
        rules.append(pair)
        frequencies.append(-n)
        rows = [replace(row, pair) for row in rows]
    return (rules, frequencies), rows


def replace(row, pair):
    new = []
    pos = 0
    while pos < len(row):
        if row[pos:pos + 2] == pair:
            new.append(b"".join(pair))
            pos += 2
        else:
            new.append(row[pos])
            pos += 1
    return tuple(new)


class TrainerTests(unittest.TestCase):
    def test_recount_matches_indexed_trainer(self):
        rng = random.Random(7723)
        policies = [Policy(), Policy(relaxed=False), Policy(top=4), Policy(support=3),
                    Policy(cap=2), Policy(minimum=6)]
        for seed in range(9):
            records = [b" ".join(rng.choice([b"aa", b"bb", b"abba", b"ca", b"e"]) for _ in range(9))
                       for _ in range(8)] + [b"aaaaaa", b"", b"only "]
            rows = byte_rows(records)
            for cfg in policies:
                expected, transformed = naive_fit(rows, 24, cfg, seed)
                actual = fit(rows, 24, cfg, seed)
                self.assertEqual(actual, expected, (cfg, seed))
                ranks = {p: j for j, p in enumerate(actual[0])}
                self.assertEqual([encode(row, ranks) for row in rows], transformed)
                self.assertEqual([b"".join(r) for r in transformed], records)

    def test_nonoverlap_count_and_barrier(self):
        self.assertEqual(fit(byte_rows([b"aaaaa"]), 1, Policy(), 2), ([(b"a", b"a")], [4]))
        self.assertEqual(fit(byte_rows([b"a", b"b"] * 9), 1, Policy(), 3), ([], []))
        self.assertFalse(bridge((b" ", b"the")))
        self.assertFalse(bridge((b"the", b" ")))
        self.assertTrue(bridge((b" the", b" room")))

    def test_boundaries_and_cap(self):
        rows = byte_rows([b"the cat sat on the mat"] * 8)
        p, _ = fit(rows, 100, Policy(relaxed=False), 1)
        self.assertFalse(any(bridge(rule) for rule in p))
        words = prefix_encode([b"the cat sat on the mat"] * 8, p)
        relaxed, _ = fit(words, 100, Policy(cap=2), 1)
        self.assertTrue(any(bridge(rule) for rule in relaxed))
        self.assertTrue(all(len(b"".join(rule).split()) <= 2 for rule in relaxed))
        self.assertGreater(bpt(words, relaxed), bpt(words, []))

    def test_reproducibility_and_bad_parameters(self):
        rows = byte_rows([b"a b c a b c"] * 4)
        self.assertEqual(fit(rows, 5, Policy(top=3), 10), fit(rows, 5, Policy(top=3), 10))
        with self.assertRaises(ValueError):
            fit(rows, -1, Policy(), 1)
        with self.assertRaises(ValueError):
            fit(rows, 5, Policy(top=0), 1)

    def test_record_support_not_occurrence_count(self):
        a = [(b"foo", b" bar", b"foo", b" bar")]
        self.assertEqual(fit(a, 1, Policy(support=2), 2)[0], [])
        self.assertEqual(fit(a * 2, 1, Policy(support=2), 2)[0], [(b"foo", b" bar")])


class MetricsTests(unittest.TestCase):
    def test_displacement_and_rank(self):
        a, b = [(b"a", b"b"), (b"b", b"c")], [(b"b", b"c"), (b"a", b"b")]
        self.assertEqual(change(a, b), 0)
        self.assertAlmostEqual(ranked_change(a, b), .5)
        self.assertEqual(change(a, b[1:]), .5)
        self.assertIsNone(change(a, b[1:], 2))
        self.assertEqual(change([], []), 0)
        self.assertEqual(contrast(a, a, a)["excess_ranked"], 0)
        self.assertAlmostEqual(contrast(a, b, a)["excess_ranked"], -.5)
        self.assertIsNone(contrast(a, a, b)["excess_bridge16"])

    def test_rank_match_uses_earlier_neighbor(self):
        left, cross, right = (b"r", b"t"), (b"a", b" b"), (b"x", b"y")
        base = [left, cross, right]
        item = matched_displacement(base, [cross], [left], 1)
        self.assertEqual(item, {"matched_bridge": 1, "matched_other": -1, "matched_gap": 1, "early_other": -1})
        self.assertEqual(unseen_bridges(base, [b"xx a b c"]), 0)
        self.assertEqual(unseen_bridges(base, [b"xx a", b" b c"]), 1)

    def test_matching_and_early_selection_are_distinct(self):
        x, y, b = (b"x", b"y"), (b"y", b"z"), (b" a", b" b")
        result = matched_displacement([x, y, b], [x, b], [y], 1)
        self.assertEqual(result["matched_other"], -1)
        self.assertEqual(result["early_other"], 1)
        self.assertEqual(result["matched_gap"], 1)

    def test_uw_toy_structure(self):
        model = {"type": "BPE", "vocab": {}, "merges": [["Ġ", "the"], ["x", "Ġa"]]}
        meta = structural("BPE", model, [["Ġ", "the"], ["y", "z"]])
        self.assertEqual(meta["ascii_bridges"], 1)
        self.assertEqual(meta["first_1based"], 2)
        self.assertEqual(meta["common_prefix"], 1)
        self.assertEqual(meta["shared_set"], 1)


class DataTests(unittest.TestCase):
    def test_draws_are_paired_and_disjoint(self):
        keys = ("en", "de", "fr")
        pool = {k: [(k + str(i)).encode() for i in range(400)] for k in keys}
        a, h, cells = samples(pool, keys, 27, 0, 2)
        self.assertFalse(set(a) & set(h))
        for k, rows in cells.items():
            self.assertEqual(len(set(rows)), 270)
            self.assertFalse(set(rows) & (set(h) | set(a)))
            self.assertEqual(len(set(rows) - set(cells["base"])), 0 if k == "base" else int(k[-2:]))
        self.assertEqual(Counter(r[:2] for r in cells["shift45"]), {b"en": 45, b"de": 90, b"fr": 135})
        self.assertEqual(Counter(r[:2] for r in cells["placebo45"]), {b"en": 90, b"de": 90, b"fr": 90})

    def test_text_windows(self):
        words = "Ça va bien? " * 40
        blocks = data.windows([words, words])
        self.assertTrue(blocks)
        self.assertEqual(len(blocks), len(set(blocks)))
        for row in blocks:
            self.assertEqual(len(row), 128)
            row.decode("utf-8")
        self.assertEqual(data.windows(["tiny"]), [])

    def test_snapshot_budget_and_existing_file_safety(self):
        self.assertLess(sum(v["size"] for v in data.SOURCES.values()), data.CAP)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "en"
            p.write_bytes(b"test")
            self.assertTrue(data.verified(p, {"size": 4, "sha256": sha256(b"test").hexdigest()}))
            with patch.dict("os.environ", DATA_DIR=tmp):
                with self.assertRaises(ValueError):
                    data.fetch()
            self.assertEqual(p.read_bytes(), b"test")

if __name__ == "__main__":
    unittest.main()
