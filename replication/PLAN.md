# Replication plan · 24 December 2026

This local analysis plan precedes outcome computation on the new sources. It is a design record, not a public preregistration. The earlier pilot and its review informed the hypotheses and the choice of Guard5. Record any feasibility amendments in a separate log before examining outcomes. Keep all panels and report null or reversed estimates.

## Primary question

When we replace 450 of 2,700 continuation windows, does switching sources displace more of the reference merge rules than replacing the same windows from the original source? Use a fixed 4,096-rule Tight prefix and a 1,024-rule Relaxed continuation with a four-run cap, minimum count two and ascending byte-pair tie breaks. Keep the normalized 128-byte window and ordered operands as rule identity. No merge crosses a window.

Each panel has three labeled sources. In one trial, draw 900 distinct windows per source for the anchor, 900 per source for the reference and up to 450 spares per source for each stage. Draw 360 test windows per source. Keep groups disjoint across anchor, continuation and evaluation before making windows. Require no exact byte-window overlap across those roles or labels. Balance contributions across the two training repositories or books within a label where two are used. Replace the first 450 donor rows in the reference with fresh donor or fresh receiver rows, leaving the other 2,250 unchanged. These samples are A, P and S. Hold the anchor and test draw fixed across paired comparisons.

Use six panels with two distinct trios per domain. Dates for the parliamentary panels must be disjoint across panels and roles, including translations. For production code, use two training repositories per language, separating files between stages, and a third repository reserved for evaluation. Exclude tests, examples, generated and third-party paths using declared heuristics. For prose, allocate a separate anchor work, two continuation works and a fourth test work per author. Treat names as edition labels. Freeze input hashes, inclusion filters, split assignment and panel inventories before training. Only raw feasibility, size and formatting inspections may precede that freeze.

| Panel | Labels, in order |
|---|---|
| lang1 | Spanish, Italian, Portuguese |
| lang2 | Dutch, Swedish, Finnish |
| code1 | C++, Java, Python |
| code2 | C++, Java, Python using six other training projects and three other test projects |
| books1 | Dickens, Twain, Doyle |
| books2 | Hardy, Wells, Eliot |

The single primary endpoint is the equally weighted mean over the six panels of 100 times the difference between the number of reference rules retained in P and in S, divided by 1,024. A positive value indicates excess displacement. Require 1,024 distinct rules in each primary list. Use 60 draws per panel, cycling through the six ordered source pairs in lexicographic index order. Seeds are 410000 + 1000 × zero-based panel index + draw index (0–59). Compute contrasts within draws. Average the ten draws in each direction, then average directions and panels equally. Sum the within-stratum sample variances divided by ten, take the square root and divide by 36 to estimate the Monte Carlo standard error. Report a two-sided nominal 95% interval using 1.96 standard errors. Call the pooled direction replicated if the lower bound exceeds zero. Report panel means and their analogous conditional half-widths separately, including direction reversals. These intervals only quantify sampling error for fixed pools. Panel selection was purposive, so no inference to a population of corpora is warranted.

## Secondary checks

- Compare Tight, Relaxed and Guard5 at the primary budget for all 360 trials. No threshold search on these sources. Report per-trial mean BPT cost relative to Relaxed, counts and fractions of absent bridge outputs, final-token non-use over all continuation slots and paired change in excess. Count literal matches within each test window only. Use occurrence frequencies as final emitted tokens to weight the reference rules in an alternate retention score. Report its weight denominator.
- In Relaxed, attempt to match the first 64 bridge-producing rules in each reference against unused nonbridges with equal adjacent-pair count at selection and at most 20 ranks' difference. Greedy in rank order, earlier tie first. Report coverage and matched differences together. Give no within-panel interpretation below 50% coverage. Report unmatched or unavailable outcomes explicitly.
- For the first 12 draws per panel (two per direction), compare 2,048 and 8,192 prefix rules with the main budget. Reverse lexicographic ties in both stages in another check. Keep the other settings fixed. Include the original 1,024 + 256 rule budgets at both 270 and 2,700 windows per stage. The smaller condition uses nested draws and 45 replacements.
- In those same 72 draws, cross shared versus changing prefixes with zero versus five-sixths data reuse. Construct prefix samples from a common 2,250-window block and 450 donor slots. With no reuse the block comes from the anchor. With reuse it is the unchanged portion of A. In both designs the 450 slots come from the independent anchor. For shared prefixes keep these slots fixed. For changing prefixes mirror the continuation intervention using independent anchor spares. The interaction is the change caused by moving the prefix under reuse minus that change without reuse. This holds baseline composition and reuse fixed within each pair. It avoids the logical impossibility of sharing a prefix trained on exactly all three different samples at once.
- Separately, fit each prefix on its own entire continuation corpus and compare survival within the continuation or anywhere across both stages, keeping the reference set and denominator fixed.
- Check an independently implemented training engine against the original Python engine on real, full-size examples in all six panels. Compare rules, pair counts and held-out encoding. Fail fast on disagreement. Reproducibility checks cannot establish downstream utility, privacy, authorship or the recovery of unknown proportions.

The secondary analyses are exploratory. Use the same conditional interval formula with the actual number of repetitions per direction where estimable. Do not count related conditions as independent observations.
