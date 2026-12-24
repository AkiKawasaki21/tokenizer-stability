# Reproduce the six-panel study

Run commands from the repository root. The [pilot](../PILOT.md) uses a different manifest. Use separate data directories for the two studies. The replication works directly from a source checkout.

## Verify retained results without downloading corpora

```sh
python3 -m replication.verify
python3 -m replication.example --panel lang1 --draw 0
```

`verify` checks the [release digests](checksums.json), nine original tables, allocation, sample counts, all expected condition identities, reference-list pairing, retention and usage bounds, the independent Python output, the primary identity and the generated replication summaries and tables. This step checks the saved evidence. A full replication also retrains the tokenizers.

## Install the measured environment

The recorded run used CPython 3.12.13. For local builds use a C++17 compiler on macOS or Linux and Python development headers. The in-place build uses pybind11 and writes a platform-specific extension inside `replication/`. Rebuild it after changing Python or the C++ source.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m replication.build
python -m unittest discover -s tests -v
python -m unittest -v review.test_checks
python -m replication.verify --plots
```

The [GitHub Actions workflow](../.github/workflows/verify.yml) runs these checks after installing dependencies. Synthetic tests exercise overlapping pairs, reversed ties, support, nested sampling, production-file filters and matching. The plot check reads the generated Matplotlib artists and compares point locations and error segments to the saved tables. It also checks the 36 direction points. Rendered file digests are pinned separately.

## Fetch and partition

```sh
export DATA_DIR="$PWD/data/replication"
export OUT="$PWD/results/replay-replication"
python -m replication.prepare --fetch
```

The 48 files total 915,279,020 bytes. Reserve about 1.5 GB for data and prepared banks, plus space for the environment. The loader verifies sizes and SHA-256, reads archives in place, never executes upstream code and refuses to overwrite altered input files. Omitting `--fetch` works offline once the files are present. An upstream revision can change a book or generated release archive. In that case obtain the matching historical bytes. Replacing hashes changes the experiment.

The [preparation code](prepare.py) verifies the inventory before training. The group map assigns whole sitting dates, repository files and books to roles. Each prepared record contains a four-byte group index and its 128-byte window. Training projects or continuation works within a label are interleaved in equal numbers. The hash of every prepared bank is checked again when loaded. The test data only inform the cross-partition equality screen before evaluation. A separate [decision log](DECISIONS.md) records pre-training choices and two later corrections.

## Train, compare and regenerate

```sh
python -m replication.validate --workers 2 --out "$OUT"
python -m replication.run --workers 4 --out "$OUT"
python -m replication.reference --workers 4 --out "$OUT"
python -m replication.report --out "$OUT"
python -m replication.tables --out "$OUT"
python -m replication.figures --out "$OUT"
for f in trials.csv samples.csv reference.csv parity.json summary.csv directions.csv matching.csv influence.csv panels.tex budgets.tex usage.tex; do
  cmp "results/replication/$f" "$OUT/$f" || exit 1
done
```

For a smoke test, use `python -m replication.run --smoke --workers 2 --out results/smoke`. This performs the first draw in all six panels, including sensitivity conditions. The summary requires the full design. Set `--workers 1` for a smaller memory footprint. The Python replay usually takes longest.

The compiled run produces 360 × 3 main policy comparisons and 72 × 12 extra comparisons. Each row contains three continuation fits. The Python replay independently fits all three main policies for each draw with the pilot trainer. Both use the same draws and normalization. The six-draw parity check additionally compares the literal rule lists, selection counts and held-out token sequences in memory. This agreement cannot detect a shared preprocessing error.

## Reading the records

All files below are in [results/replication](../results/replication). Each trial has a panel, a zero-based draw number, seed and ordered pair. The seed is 410000 + 1000 × panel index + draw. Every six draws cycle through the ordered pairs of label indices (0,1), (0,2), (1,0), (1,2), (2,0), (2,1). The [analysis plan](PLAN.md) specifies the estimator and uncertainty.

| File | Unit and interpretation |
|---|---|
| `inventory.json` | Eligible bank counts, role assignments, SHA-256 and the disjoint sitting dates |
| `samples.csv` | One row per draw, label and role. Groups count contributing dates, files or works in the sampled reference or test. Digests include replacement reserves where available. |
| `trials.csv` | One row per paired condition. A is the reference, P replaces rows within source and S switches source. `kept_p` and `kept_s` count surviving ordered pairs. `prefix_p` and `prefix_s` count additional reference continuation rules found in a changed comparison prefix. |
| `reference.csv` · `parity.json` | Python counts and continuation digests for 1,080 rows, plus six full-size checks of both engines |
| `summary.csv` | Panel and pooled means. `half95`, `low` and `high` use direction-stratified conditional Monte Carlo uncertainty. A blank trial field means the metric was inapplicable or outside that scenario. |
| `directions.csv` · `matching.csv` | Means per donor and receiver, then greedy matched counts, coverage, mean gap and bridge-minus-control score in points |
| `influence.csv` | Post hoc mean excluding each named panel or domain. `lang` is both parliamentary panels. |

`hash_a`, `hash_p` and `hash_s` digest continuation operands in rank order, each preceded by a four-byte big-endian length. `weight` counts occurrences emitted as final reference continuation tokens. `weighted_score` sums those occurrences times the presence difference. The weighted outcome is 100 times this numerator divided by `weight` **within each trial**. `emitted` counts all final test tokens. Bytes per token equal 138,240 divided by `emitted`. Cost is 100 times one minus the candidate-to-Relaxed ratio of bytes per token. `absent` counts bridge strings missing literally. `unused` counts all continuation outputs never emitted as final tokens.

| Scenario | Comparison |
|---|---|
| `main` | Fixed disjoint 4,096-rule prefix and 1,024 continuation rules. Tight, Relaxed and Guard5. |
| `prefix2k`, `prefix7680`, `prefix8k`, `reverse` | Alternative prefix budgets or reversed byte-order ties in both stages. `learned_prefix` records actual length. |
| `pilot_small`, `pilot_large` | Nested 270 and 2,700 windows per stage with 1,024 + 256 rules |
| `long` | 4,096 + 4,096 rules under Relaxed and Guard5 |
| `moving`, `reuse`, `reuse_moving` | Together with the first 12 `main` draws per panel, a two-by-two comparison of prefix changes and text reuse |
| `joint` | Each prefix fits its own continuation corpus. `joint_any` also credits survival in the comparison prefix. |

## Rebuild the paper

The tracked TeX sources read the retained table rows and vector plots. To avoid changing the pinned PDF copies in your checkout, compile in a temporary directory. This command needs Tectonic (tested with 0.17.0) and may fetch TeX dependencies on first use.

```sh
mkdir -p output/tex
(cd paper && tectonic -o ../output/tex main.tex && tectonic -o ../output/tex pilot.tex)
```

Typesetting and figure encoders can produce different binary files across platforms. Compare numerical content separately from byte identity. The reference inventory and saved PDF checksums describe the included release.
