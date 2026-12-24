# Supplementary checks

These exploratory analyses were designed after the original results were available. They leave the original six policies, input bytes, study code, results and comparison units intact. Each summary uses 60 trials, ten per ordered source pair. Intervals describe Monte Carlo variation within the existing pools. The scripts use only the Python standard library.

## Reproduce the checks

Run from the project root with the 11 verified files in `DATA_DIR`. Use the [pilot guide](../PILOT.md) fetch step if necessary. Run the four supplementary unit tests offline with `python3 -B -m unittest -v review.test_checks`. The scripts need the original `results/cells.csv`. The first two commands retrain the relevant tokenizers. The last command regenerates the two short LaTeX tables from the included summaries.

```sh
mkdir -p results/replay
python3 -B -m review.checks > results/replay/checks.csv
python3 -B -m review.joint > results/replay/joint.csv
cmp review/checks.csv results/replay/checks.csv
cmp review/joint.csv results/replay/joint.csv
python3 -B -m review.tables
```

[checks.csv](checks.csv) and [joint.csv](joint.csv) contain means, nominal 95% normal half-widths and trial extrema to six decimals. Intervals use the same stratification as the paper. The columns for extrema refer to individual draws. Percentages of positive trials are descriptive. A normal interval is unreliable near 0% or 100%. All settings use the 45-window intervention. The suite names `natural`, `programs` and `english` denote languages, code and books.

## What the measurements mean

- **New draws.** Repeat the main frozen Relaxed comparison using 73060–73119, maintaining the six-direction rotation. Estimate excess from the number of reference rules retained in the placebo minus the number retained after the shift, divided by 256 and expressed in points. The same calculation checks all 180 original trial values on seeds 73000–73059.
- **Joint training.** In [joint.py](joint.py), `tail` tests reference continuation rules against 256 continuation rules. `either` checks the same reference rules against all 1,280 learned rules in the comparison tokenizer. Both divide by 256. A moved rule retains both operands in the prefix. `policy_diff` means Relaxed minus Tight. Comparisons using either stage measure reference-rule retention, which is asymmetric. No denominator is changed to 1,280.
- **Scoring and matching.** `full_minus_cut_pp` is the paired change in the bridge-minus-other contrast when survival can occur anywhere in the continuation. The exploratory matching check retains the first 16 reference bridges, uses increasing rank, requires identical occurrence counts at selection and a gap of at most five ranks, takes the nearest eligible unused other rule, breaks ties toward earlier ranks and skips failures. It reports coverage. The count includes overlapping occurrences and can differ from the number of supporting windows. Avoid interpreting the joint matched contrast as a like-for-like comparison. Mean rank gaps in those rows exceed 50 in all three suites.
- **Shared origins.** [checks.py](checks.py) assigns a unique ID to each original sentence, file or blank-line-separated paragraph. The traced loader must return exactly the original sorted pools. For a lower bound on overlap with the frozen reference tokenizer's two training stages, both the test window and a training window must map to the same single ID. Windows with multiple possible origins do not contribute to that bound. A draw can recur across seeds.
- **Stricter holdout.** Fields starting with `separate_` exclude all possible origins of the anchor, reference, placebo and shifted training windows, along with the original holdout windows. Draw 36 per category without replacement from the remaining eligible windows using seed + 2,000,000. Compare the same fitted policies. This changes evaluation coverage and can favor short files. The test still uses the original books, repository and treebanks.
- **Use.** Literal absence is assessed on raw normalized windows. The emitted-output check counts a rule if its concatenated output never appears as a final encoded token in any holdout window. Such a rule can still build longer tokens. The difference is Guard5 minus Relaxed, except that BPT cost uses 100 × (1 − Guard5 BPT / Relaxed BPT). Percentages of absent bridge outputs are means of per-trial fractions. Output counts are per rule.

The supplementary CSVs were regenerated twice on CPython 3.14.6 on macOS. All compared rows matched. The new-seed result checks sampling stability with the same training implementation and sources. The [separate replication](../README.md) adds new corpora and a second implementation.
