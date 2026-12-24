# Feasibility and analysis decisions

Recorded before computing the outcomes on 24 December 2026. The [original plan](PLAN.md) remains unchanged.

- The final manifest uses Gutenberg #122 in place of #27, a second edition of #107. A preliminary size check led to using Abseil and SQLAlchemy in place of LevelDB and Flask. No model was fitted on these candidates. We used public releases distinct from the pilot.
- For each of the six combinations of panel and stage in Europarl use 24 whole dates with translations in all six files, in SHA-256 order of the original date keys. Use at most 512 windows per language and date, in SHA-256 order. Match dates across translations within a role. Do not treat translations or windows as independent replications.
- Code uses the declared path and filename filters, a header screen, and a stable per-project file split. These are production-oriented heuristics. They cannot certify the purpose of every line. Prose units are paragraphs and Europarl units are XML sentences. Every retained window belongs to one group and one source bank. Discard a byte window if it occurs in two different groups, including within roles. The deduplication step uses all partitions for equality checks only.
- Add a secondary stress test with 4,096 continuation rules after the main prefix on the same first 12 draws per panel. Greater data volume can push pair counts above the Guard5 threshold throughout a short continuation. Report how often the constraint changes the learned list at both lengths. Keep the threshold fixed and do not use this check to select a policy. Report any underfilled lists and their actual lengths.
- Report test outcomes for A. A rule's survival credit is its presence as an ordered operand pair. For a matched rule, score presence in P minus presence in S. For frequency weighting, count test emissions of each reference continuation output. The sum of these counts is the denominator. Pool matched comparisons only across observed pairs and disclose coverage. Report the prespecified direction-balanced estimates for complete contrasts.

## Feasibility exception during the run

The first execution stopped at the 8,192-rule sensitivity check in Books I. With the two-occurrence floor, its 12 anchors exhausted eligible pairs at 7,988–8,162 merges. No result CSV had been written. We retained every draw, kept the floor, recorded the actual length, and report this setting as **up to 8,192**. We also added an exploratory common 7,680-rule setting on the same 72 draws to make an equal-length comparison possible. This addition followed the failed run. No primary setting changed.

## Nested draw correction

An invariance test written during execution found that the first implementation of the 270-window sensitivity check drew its retained donor rows from the full set of 450 removals. The small A was nested but its P and S were not. The corrected sampler uses zero-based offsets 0–44 and 451–495 in the donor for small A. It replaces 0–44 from the corresponding spare bank for small P and S. The offset parity keeps interleaved bank contributions balanced. This affects only the pilot-sized sensitivity check. Discard the earlier version of this check. All results are regenerated from the corrected code.

## Post hoc influence check

After the main estimates were available, we summarized the effect of excluding each panel or both panels from one domain. This is a descriptive reweighting of the same trial records. No result was dropped from the planned analysis.
