# Independent held-out test set (in progress)

**Status: candidate pool built, NOT yet labelled.** No results on this set exist yet.

| File | Status |
|---|---|
| `pool.jsonl` | built 2026-12-10 by `scripts/build_heldout_pool.py`. 217 unlabelled items: 117 DS-1000 (57 SciPy, 60 NumPy, originals only) and 100 Stack Exchange questions (2009 to Dec 2026) |
| `annotation_sheet.csv` | blank sheet for annotators |
| `ANNOTATION_GUIDE.md` | instructions for annotators |
| `VOCABULARY.md` | atlas ids annotators may use |
| `test.jsonl` | created by `cappath heldout finalize` after double annotation and adjudication |

## Protocol

1. Two annotators who did not build the atlas label `annotation_sheet.csv` independently.
2. `cappath heldout agree A.csv B.csv --adjudicate adjudication.csv`. Report the kappa values.
3. A third person settles the disagreements and records the reasons.
4. `cappath heldout finalize adjudication.csv`, then tag the commit (for example `heldout-v1`). The atlas is frozen
   from that point.
5. Run once: `cappath bench --file bench/heldout/test.jsonl --systems M0,M1,M2,M3,M4,M5 --stats`.
6. For contamination, report Stack Exchange items created after the evaluated model's training cutoff
   separately. Dates are in `pool.jsonl` and in each task's `notes`.

Items were chosen by **source**, never by atlas content. The selection rules are in the docstring of
`scripts/build_heldout_pool.py`. Re-running the script queries Stack Exchange again and gives a different pool.
The committed `pool.jsonl` is the frozen one.

## Licence and attribution

All item text is **CC BY-SA**. DS-1000 is CC BY-SA 4.0 (Lai et al., ICML 2023, https://github.com/xlang-ai/DS-1000,
derived from Stack Overflow). Stack Exchange posts are CC BY-SA 2.5/3.0/4.0 by post date, as recorded per item in
`pool.jsonl`, with the author and link. Anything derived from these files, including labels published with the
text, must be shared under CC BY-SA with this attribution. Stack Exchange items were fetched through the public
API (api.stackexchange.com), not the data dump.
