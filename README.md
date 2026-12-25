# Training mixtures and the stability of two-stage BPE

[![Verify tokenizer experiments](https://github.com/AkiKawasaki21/tokenizer-stability/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/AkiKawasaki21/tokenizer-stability/actions/workflows/verify.yml) · [Download the paper](https://github.com/AkiKawasaki21/tokenizer-stability/releases/download/v1.0.0/Tokenizer-Stability-Replication.pdf) · [Version 1.0.0](https://github.com/AkiKawasaki21/tokenizer-stability/releases/tag/v1.0.0)

**How much does switching sources change a tokenizer beyond ordinary resampling?** In 360 paired trials, replacing one-sixth of the continuation training windows with fresh text from the same source displaced **16.56%** of continuation rules. Switching sources displaced **26.62%**. The difference was **10.05 percentage points** (conditional 95% Monte Carlo interval **9.91–10.20**).

[Try it in the browser](https://aleksav.tech/papers/tokenizer-stability) · [Read the paper on GitHub](paper/main.pdf) · [Inspect the study plan](replication/PLAN.md) · [Reproduce the results](replication/README.md) · [See all trial records](results/replication/trials.csv)

![Mean excess displacement ranged from 3.65 and 4.42 points in books to 13.28 and 16.76 points in parliamentary text. Code panels measured 10.23 and 11.98 points.](results/replication/primary.png)

## Try one comparison

Run these commands from the repository root with Python 3.12. They use the included measurements and require no packages or downloads.

```sh
python3 -m replication.example
python3 -m replication.example --panel books1 --draw 43
python3 -m replication.verify
```

The first draw switches from Spanish to Italian. Of 1,024 reference rules, the same-source control retained 877 and the switch retained 700. That gives 100 × (877 − 700) / 1,024 = **17.29 points**. The second command shows the one negative draw, **−1.27 points**. All [36 direction means](results/replication/directions.csv) were positive.

## Experimental design

Each trial trains 4,096 byte-pair encoding rules on a separate, balanced anchor sample. We freeze those rules, then train three continuations of 1,024 rules each. Only the source of the 450 replacement windows differs between the control and the switch. Every window has 128 normalized bytes.

| Continuation | Donor | Receiver | Third source |
|---|---:|---:|---:|
| Reference | 900 | 900 | 900 |
| Same-source control | 450 retained + 450 fresh | 900 | 900 |
| Source switch | 450 retained | 900 retained + 450 fresh | 900 |

The six panels use six Europarl languages, 18 software repositories and 24 books. We separated whole sitting dates, files and works before windowing and reserved six whole projects for code evaluation. The [inventory](results/replication/inventory.json) contains **880,291 eligible windows** across all roles. Each model uses a sample from these pools. A draw can reuse windows from earlier draws.

## What changes the interpretation

- **Usage matters.** Weighting reference rules by their final-token frequency on held-out text lowered excess to **6.47 points**. The unweighted result counts each rule once.
- **The training protocol matters.** On 72 exploratory trials, changing the prefix increased excess by 1.97 points with disjoint stages and reduced it by 3.32 points with five-sixths data reuse. [Interaction figure](results/replication/factorial.pdf)
- **A vocabulary filter has costs.** With 4,096 continuation slots, a five-window support requirement reduced the share of missing cross-space strings by 15.54 points. Across all slots, an average of 84 more outputs went unused on the test sample. [Full estimates](results/replication/summary.csv)
- **The matched comparison was inconclusive.** Only 8.26% of eligible cross-space rules had a qualifying match. No panel reached the planned 50% threshold for interpretation. [Matching coverage](results/replication/matching.csv)

The intervals describe repeated draws from fixed pools. Source choice affects the magnitude. These experiments measure a response to a known change, with no claim of recovering hidden training data, protecting privacy or improving a language model.

## Implementation and verification

A [C++17 trainer](replication/engine.cpp) maintains occurrence lists and replays merges in rank order. A [Python reference](superword_leak/bpe.py) retrained all 3,240 main continuations. Ordered-list digests, retention counts and test token totals agreed. The engines share the preprocessing and sample assignments. A second complete run reproduced all 1,944 paired condition rows byte for byte. [Run record](results/replication/RUN.md)

| Start here | Contents |
|---|---|
| [Replication guide](replication/README.md) | Environment, commands, metrics and results dictionary |
| [Source ledger](SOURCES.md) · [Manifest](replication/sources.json) | Input provenance, release tags, file sizes and digests |
| [Plan](replication/PLAN.md) · [Changes](replication/DECISIONS.md) | Primary endpoint, sample design, budget exception and sampler correction |
| [Analysis](replication/report.py) · [Verification](replication/verify.py) | Paired contrasts, uncertainty, integrity and figure checks |
| [Pilot](PILOT.md) · [Pilot paper](paper/pilot.pdf) · [Supplement](review/README.md) | Earlier development experiments and public-tokenizer audit |
| [Related research](RELATED_WORK.md) · [Citation](CITATION.cff) | Context and author information |

This is a working paper by [Aleksa Vujosevic](https://aleksav.tech). OpenAI tools assisted with study design, literature review, software, execution, analysis, figures and writing. The repository contains code and aggregate measurements. Corpus text and learned merge strings are excluded.
