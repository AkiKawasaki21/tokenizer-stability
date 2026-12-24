# Walk through a pilot trial

This example uses the original 270-window design. The [replication guide](README.md) walks through the 2,700-window design and shows how to inspect a draw offline.

A tokenizer learns which adjacent pieces to combine. In a language sample, a rule might form a common word. With the restriction on spaces lifted, a later rule can join parts of two words. A practical question is whether changing the sources of training text disrupts more rules than drawing fresh passages from the same sources.

## 1. Change the source of the same windows

The [data loader](superword_leak/data.py) normalizes whitespace, cuts nonoverlapping 128-byte windows within each sentence, code file or paragraph, removes invalid and short slices and eliminates exact duplicates. The language pool contains English, German and French. Consider one direction, English to French.

| Continuation sample | English | German | French |
|---|---:|---:|---:|
| Reference | 90 | 90 | 90 |
| Replace 45 English windows with fresh English | 90 | 90 | 90 |
| Replace the same 45 windows with fresh French | 45 | 90 | 135 |

The other 225 windows stay fixed. The altered source share is 45/270, or 16.67 percentage points of normalized continuation bytes. The smaller intervention replaces 18 windows nested inside the same draw.

The primary comparison uses an additional, disjoint, balanced set of 270 windows for stage one. Across both stages each fitted tokenizer sees 540 distinct windows. A further 108 windows are reserved for evaluation. [Sampling implementation](superword_leak/study.py)

## 2. Learn and score the merges

The [trainer](superword_leak/bpe.py) starts with byte values. It counts adjacent pairs within each window, including overlapping occurrences. In a string of five identical bytes the repeated pair has count four, yet a left-to-right replacement makes only two merges. An index and a priority queue update neighboring counts. The [tests](tests/test_core.py) compare this procedure to a slow full recount on small examples.

Stage one learns 1,024 merges limited to runs with an optional leading space. In the primary experiment the same prefix is reused across all three continuation samples. The second stage learns up to 256 more rules. Tight preserves stage-one boundaries. Relaxed allows up to four nonempty space-separated runs per output. A **bridge** is a rule whose output has at least two such runs. A leading space alone does not qualify.

Each rule's identity is its ordered pair of operands. For lists of 256 unique rules, suppose the reference shares 200 with the same-source run and 180 with the changed-source run. Then the changed-source run lost 20 additional reference rules. The excess displacement is 100 × 20/256 = 7.8125 percentage points. This example illustrates the formula. The [measured results](results/table2.csv) average over six directions and ten trials in each direction.

There are 180 original suite-by-seed trials. Each produces 14 related rows, covering six policies at two replacement sizes and two joint-training comparisons at 45 replacements. The 2,520 rows include repeated measurements. The intervals quantify sampling variation for these finite pools and directions.

## 3. Interpret the controls

1. **Rules versus policies.** A comparison of Tight and Relaxed uses all continuation rules. Comparing bridges to nearby other rules within Relaxed asks a different question. The first 16 selected bridges can be atypical. A rule falling to 17th counts as lost in a top-16 list but survives under a full-list check. [Table 3](results/table3.csv)
2. **Relearning stage one.** When each condition learns its own prefix on its continuation sample, the number of distinct training windows falls to 270. A reference rule can also move into the other prefix. Crediting that rule as retained changes the estimated policy ordering for two suites. [Table 5](results/table5.csv) and [additional scoring](review/joint.csv)
3. **Guard5.** A bridge candidate needs support in five different windows. There are fewer such rules, and a lower fraction of their output strings is absent from held-out text. A string can occur in text without ever being emitted as a final token. Counting final emissions across the full continuation gives no consistent overall gain. [Usage checks](review/checks.csv)
4. **Compression.** Bytes per token equals the number of evaluation bytes divided by the total tokens emitted. Higher values mean fewer tokens for the same bytes. The cost of a policy is the trial average of 100 × (1 − policy BPT / Relaxed BPT). We did not measure speed or model accuracy. [Table 4](results/table4.csv)
5. **Coverage.** Original train and evaluation windows are disjoint within a trial but may share a file or paragraph. The follow-up excludes the training sentences, files and paragraphs before drawing a new holdout. It still uses the same repository and editions. [Methods](review/README.md)

## 4. Distinguish the questions

The measured response is a magnitude. It does not identify which source increased or by how much. [Hayase et al.](https://arxiv.org/html/2407.16607v4#S4) estimate hidden proportions using an ordered merge history and representative samples from candidate categories. This study supplies the source shares by design. The [UW comparison](results/table6.csv) is a count of visible patterns and shared rules in public files. No estimator of hidden proportions was trained or tested.
