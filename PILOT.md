# Pilot study of two-stage byte-pair encoding

This page records the development study. [Go to the larger replication](README.md).

**How much does a tokenizer change when we change where the text comes from?** Even a fresh sample with unchanged source proportions displaced about a quarter of the final 256 merge rules. We measured how much more changed when the replacement came from a different source.

[Read the working paper](paper/pilot.pdf) · [Walk through one trial](EXPLAINER.md) · [Review the additional tests](review/README.md) · [Data and credits](SOURCES.md) · [Related work](RELATED_WORK.md)

## Main result

We trained a compact, SuperBPE-style byte-pair tokenizer. Each trial used a fixed 1,024-rule prefix trained on a separate balanced sample. We replaced the same 45 of 270 second-stage windows in two ways, retaining the donor source or switching to another source. Each window held 128 normalized bytes. The continuation could learn merges across spaces.

| Source pool | Same source | Different source | Extra displacement | New seeds |
|---|---:|---:|---:|---:|
| English, German and French treebanks | 23.89% | 33.93% | 10.03 ± 0.71 pp | 10.67 ± 0.70 pp |
| C++, Java and Python in Protocol Buffers | 24.62% | 31.48% | 6.86 ± 0.89 pp | 6.17 ± 0.81 pp |
| Three English book editions | 23.70% | 27.68% | 3.97 ± 0.61 pp | 4.26 ± 0.75 pp |

The first two percentages are fractions of the 256 reference continuation rules that disappeared. Differences use unrounded values. Each estimate averages 60 paired trials per pool, ten in each direction. The ± values are nominal 95% Monte Carlo half-widths conditional on the pools. The [original estimates](results/table2.csv) and [additional seeds](review/checks.csv) use the same inputs and implementation. See the separate [replication](README.md) for new repositories, works and languages.

## What changes the interpretation

- **Changing sources and allowing spaces are different comparisons.** Under a fixed prefix, allowing cross-space merges changed the mean excess by +0.96, +0.56 and −0.70 points. When both stages retrained, a rule could move into the prefix. Crediting it there changed two of the three policy rankings by point estimate. [Policy comparison](results/table4.csv) · [Stage movement](review/joint.csv)
- **A five-window threshold reduced missing cross-space outputs.** Mean losses in held-out bytes per token were 0.006%, 0.027% and 0.144%. The first two intervals include zero. A stricter holdout still showed fewer missing cross-space outputs. The threshold did not consistently reduce the number of outputs never emitted across all 256 rules. [Usage checks](review/checks.csv)
- **The public UW comparison is descriptive.** The t180k file has 14,136 merge outputs containing the ASCII-letter, encoded-space, ASCII-letter pattern. Its first 140,252 serialized rules agree with BPE in order. The [audit](results/uw_public.csv) cannot reveal a hidden mixture. This study evaluates a simplified trainer and makes no claims about privacy protection or downstream model quality.

## Check the included results offline

Run the following commands from the project root using Python 3.10 or later. No installation is required. The verifier checks aggregate consistency, including nine original tables. It only checks PDF headers for the three figures.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m unittest -v review.test_checks
python3 -B -m superword_leak verify
```

## Reproduce the experiment

The [manifest](superword_leak/sources.json) specifies 11 public inputs totaling 125,669,412 bytes. Only the package's fetch command accesses the network. It checks file sizes and SHA-256 and refuses to overwrite an unverified file. If an upstream file changes, use a byte-identical archived copy. No model weights or corpus text are bundled. The trainer uses the Python standard library.

```sh
export DATA_DIR="$PWD/data"
python3 -B -m superword_leak fetch
python3 -B -m superword_leak --out results/replay study
python3 -B -m superword_leak --out results/replay audit
cmp results/cells.csv results/replay/cells.csv
cmp results/uw_public.csv results/replay/uw_public.csv
```

For a shorter run, `python3 -B -m superword_leak smoke` uses one seed per suite. To regenerate the nine original tables and three figures in the replay directory, install Matplotlib in a virtual environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install 'matplotlib==3.10.8'
.venv/bin/python -B -m superword_leak --out results/replay report
python3 -B -m superword_leak --out results/replay verify
```

To regenerate a single original table or figure, replace `report` with `table 2` or `figure 1` and choose the relevant number. The [supplement](review/README.md) gives separate commands for Tables 10 and 11 and their underlying checks. Build the included paper from its source with `(cd paper && tectonic pilot.tex)` using Tectonic 0.17.0. Installing dependencies and building TeX for the first time may require network access.

## Research artifacts

| Resource | Contents |
|---|---|
| [Data loader](superword_leak/data.py) and [trainer](superword_leak/bpe.py) | Hash checking, filtering, indexed pair counts, merge selection and encoding |
| [Study](superword_leak/study.py) and [reports](superword_leak/report.py) | Paired sampling, six policies, rule comparisons and Monte Carlo intervals |
| [Release audit](superword_leak/audit.py) | Structural counts from four public tokenizer files |
| [Original trial rows](results/cells.csv), [protocol](results/protocol.json) and [run record](results/RUN.md) | 3 suites × 60 trials × 14 related conditions = 2,520 rows |
| [Supplementary checks](review/README.md) | New seeds, overlap audit, alternative holdout, matching and survival across stages |

This exploratory working paper uses a custom two-column layout. OpenAI tools assisted with literature searches, software, experiments, analysis, figures and writing.
