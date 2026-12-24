# Replication run record

Recorded 24 December 2026 on macOS 27.2, arm64, CPython 3.12.13, Apple Clang 21.0.0 with C++17 and `-O3`, pybind11 3.0.1, Matplotlib 3.10.8 and Tectonic 0.17.0. The [requirements](../../requirements.txt) pin the Python environment for building, retraining and checking the results. The full [commands](../../replication/README.md) run from the project root.

## Sequence and scope

- The development study is preserved at `0a50176`. The [local plan](../../replication/PLAN.md) was committed at `bf8c676`. The [manifest](../../replication/sources.json), processed inventory and sampling design were recorded at `e29082f` before the first model fit on these data. These are local history records. There was no public preregistration.
- All 48 input files passed size and SHA-256 checks. Repreparing 72 source banks reproduced the inventory exactly. Roles contain 880,291 distinct eligible 128-byte windows in total. No training samples or tokenizer strings are distributed.
- A full-size first draw per panel passed exact agreement checks on prefix rules and counts, continuation-training rows, reference continuation rules and counts, and held-out token sequences for each of three policies. See [parity digests](parity.json).
- The 8,192-rule sensitivity check first stopped at a short Books I prefix. A later nesting test identified an error limited to the small-sample condition. The [decision log](../../replication/DECISIONS.md) details both. A record-level comparison after correction changed exactly the 72 small-sample rows and left all 1,872 others identical.
- The corrected compiled run used four workers with `PYTHONHASHSEED=19`. A second run rebuilt the inputs and used five workers with `PYTHONHASHSEED=3276`. [Trials](trials.csv), [samples](samples.csv), [summary](summary.csv), [directions](directions.csv), [matching](matching.csv) and the post hoc [influence table](influence.csv) matched byte for byte. The two training processes took about 281 and 156 seconds of elapsed time, respectively, under different concurrent workloads. These timings exclude download and preparation and do not constitute a speed comparison.
- The [Python replay](reference.csv) used five workers and `PYTHONHASHSEED=2871`. It independently trained all three main policies for A, P and S, with identical ordered continuation digests in 3,240 comparisons. All 1,080 comparisons of reference test token totals and retention counts passed. That run used the same normalizer, source assignments and random samples as C++.
- The [checksum file](../../replication/checksums.json) pins paper sources, PDFs, both source manifests, study records, plots, tables, the pilot protocol and the public UW audit. It checks integrity against this release and is separate from the numerical recomputation.

## Primary arithmetic

In the 360 main Relaxed comparisons, 307,576 of 368,640 reference rules survived the same-source control and 270,518 survived the switch, counting a rule once per draw. The difference is 37,058. Equal numbers of draws in each direction and panel make the pooled mean identical to 100 × 37,058 / 368,640 = 10.052626 points.

The 95% Monte Carlo half-width is 0.144280 points. It uses within-direction variances of paired differences. The 1,944 condition rows are dependent by design. The number of independently selected corpora cannot be inferred from that row count. Across the 360 trials the reference emitted 1,340,577 continuation tokens on the evaluation samples. The weighted statistic averages within-trial ratios and gives each draw the same weight.

## Checks available locally and in CI

Nineteen core and replication tests and four pilot supplement tests passed with the compiled engine. Offline verification additionally checked the pilot's 2,520 rows, nine pilot tables, 1,944 replication rows, retained summaries and generated TeX rows. Numerical figure checks covered 74 plotted estimates, both error endpoints and 36 direction points. The workflow in the repository runs verification on push or pull request. It does not download training data.
