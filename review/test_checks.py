"""Small, offline regression tests for the supplementary comparisons."""
import unittest

from superword_leak.bpe import byte_rows
from review.checks import held_out, matching_coverage, separate_holdout
from review.tables import load


class SupplementTests(unittest.TestCase):
    def test_literal_match_can_be_an_intermediate_merge(self):
        raw = [b"a bc"]
        rules = [(b" ", b"b"), (b"a", b" b"), (b"a b", b"c")]
        result = held_out(rules, raw, byte_rows(raw))
        self.assertEqual(result["literal_absent_bridge_count"], 0)
        self.assertEqual(result["never_emitted_bridge_count"], 1)
        self.assertEqual(result["never_emitted_all_count"], 2)
        self.assertEqual(result["bpt"], 4)

    def test_frequency_and_rank_are_both_required(self):
        rules = [(bytes([65+i]), suffix) for i in range(16) for suffix in (b" b", b"b")]
        counts = list(range(2, 18))
        self.assertEqual(matching_coverage(rules, [x for x in counts for _ in range(2)]), 100)
        self.assertEqual(matching_coverage(rules, [2, 3] * 16), 0)
        self.assertEqual(matching_coverage(rules, [x for i in counts for x in (i, i+8)]), 0)

    def test_holdout_excludes_every_possible_origin(self):
        pools = {k: [bytes([k, i]) for i in range(40)] for k in range(3)}
        parents = {b: {b} for values in pools.values() for b in values}
        anchor = [b"a"]
        cases = {"base": [b"b"], "shift45": [b"c"]}
        for token in (b"a", b"b", b"c"):
            parents[token] = {token}
        for values in pools.values():
            for i, token in enumerate((b"a", b"b", b"c")):
                parents[values[i]].add(token)
        previous = [v[3] for v in pools.values()]
        sample = separate_holdout(tuple(pools), pools, parents, anchor, cases, previous, 1)
        self.assertEqual(set(sample), {b for v in pools.values() for b in v[4:]})

    def test_stage_credit_arithmetic(self):
        records = load()
        for suite in ("natural", "programs", "english"):
            for policy in ("tight", "relaxed"):
                def get(metric):
                    return records[suite, policy + "_" + metric][0]
                self.assertAlmostEqual(get("either"), get("tail") + get("placebo_moved")
                                       - get("shift_moved"), delta=2e-6)


if __name__ == "__main__":
    unittest.main()
