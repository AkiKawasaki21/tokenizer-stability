# Run record • 17 December 2026

The two original full runs used the same hash-pinned public inputs, CPython 3.12.16 on Linux x86_64, and a single Python process. Figure rendering used Matplotlib 3.10.8. The release data are the final protocol including the full-list/early-selection control.

| Check | Observation |
|---|---|
| Download inventory | 11 files, 125,669,412 bytes. No training inputs bundled. |
| Main training | 3 suites × 60 trials × 14 paired rows = 2,520 records. Trial seeds 73000 through 73059. |
| Repeat with another hash seed | PYTHONHASHSEED=0 vs 3276. Byte-for-byte equality of cells.csv and uw_public.csv. This checks determinism under the chosen inputs. |
| Repeat duration | 154.65 seconds training, 2.73 seconds audit; excludes fetch, plotting and typesetting. |
| Peak resident set | 219,780 KiB (about 215 MiB) from Linux getrusage(RUSAGE_SELF) over the repeated training and audit process. |
| Unit tests | 12 passed. The independent recount uses nine small random fixtures across six policies. |
| Saved-result verification | All 2,520 condition identities, paired displacement arithmetic, bridge-count bounds, nine recomputed CSV/TeX tables, three figure PDF headers and four public release rows passed. |
| cells.csv SHA-256 | `cc3b829e205481bc590c34035b9b984a0298fe9b5c0142f533e12694eda4bb68` |
| uw_public.csv SHA-256 | `619098af93c6b278f4362437d02a41873dd07d6d77a3d3423494359d645533e7` |

The table/figure commands and DATA_DIR setup are in the [pilot guide](../PILOT.md). To repeat the byte comparison from the project root after fetching inputs:

```sh
for h in 0 3276; do
  PYTHONHASHSEED="$h" python3 -B -m superword_leak --out "results/replay-$h" study
  PYTHONHASHSEED="$h" python3 -B -m superword_leak --out "results/replay-$h" audit
done
cmp results/replay-0/cells.csv results/replay-3276/cells.csv
cmp results/replay-0/uw_public.csv results/replay-3276/uw_public.csv
```

The two repetitions use the same pseudorandom sample seeds. Python-version changes to sampling or floating-point aggregation may change output bytes; use the recorded runtime for exact comparison. Passing the offline verifier does not by itself reproduce training or prove figure content, data provenance, novelty, generalization or privacy.


## Reproduction check on 24 December 2026

Two complete macOS arm64 runs used CPython 3.12.13 with PYTHONHASHSEED=0 and CPython 3.14.6 with PYTHONHASHSEED=3276. Both reproduced the original cells.csv and uw_public.csv byte for byte. The nine pool hashes matched and only the Python version changed in protocol.json. All nine CSV and LaTeX tables matched on regeneration. The three plotted PDFs differed at the file level but produced identical pixel values when rendered at 160 dpi. The study code and original measurements have been retained. Four UW URLs now specify verified fixed revisions.

The [supplementary checks](../review/README.md) were run after the original study. They include fresh seeds, a stricter holdout and checks of cross-stage survival. Their summaries remain separate from the 2,520 original rows. The 12 tests above refer to the original suite.
