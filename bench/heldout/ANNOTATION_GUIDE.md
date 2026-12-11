# Annotation guide: CapAtlasBench held-out test set

Thank you for helping. These labels are the test that decides whether CapPath works on requests its author
did not write, so **your independence matters more than your speed.**

## Before you start

- **You must not have helped build the CapPath atlas.** Do not open `atlas/*.json`, `cappath/intent.py`,
  `bench/pilot.jsonl` or `bench/probes.jsonl`.
- **Work alone.** Don't discuss items with the other annotator until you have both finished. Your disagreements
  are data: they are measured and reported.
- **Don't run CapPath or any LLM on the items.** Label from your own knowledge and the official NumPy / SciPy /
  CMSIS-DSP documentation.
- Expect roughly 1–2 minutes per item for clear items and longer for hard ones. Partial batches are fine. Send
  your sheet whenever you stop.

## What you get

| File | What it is |
|---|---|
| `annotation_sheet.csv` | 217 items. Make your own copy named `annotator_<yourname>.csv` and fill in only that copy |
| `VOCABULARY.md` | the ids you can use in labels: concepts, functions, facts, requirements |
| `pool.jsonl` | the source, link, licence and date of each item, for reference only |

Each item is a real question someone asked about numerical computing: either a DS-1000 problem or a Stack
Exchange question. Read it as if a developer had asked: "What should I use to do this?"

## The columns you fill in

| Column | Values | Meaning |
|---|---|---|
| `usable` | `yes` / `no` | `no` if the item is not a request to compute something. Examples: pure plotting, installation errors, "why is my code slow" with no computational goal, or a question you cannot understand. Rows marked `no` are excluded; fill in nothing else for them. |
| `expected` | one of the five values below | What a correct system should answer **using only the functions listed in VOCABULARY.md** |
| `gold_concepts` | concept ids from VOCABULARY.md, separated by `;` | The concept(s) the request is about. Leave empty if none fits |
| `acceptable_apis` | function ids, `;` | Listed functions that would be a correct core choice. Required when `expected = realizable` |
| `negative_apis` | function ids, `;` | Listed functions that look relevant but would **violate** something the request states (e.g. a zero-phase filter for a real-time stream) |
| `facts` | `name=true` / `name=false`, `;` | Only facts the request **states or clearly implies** (e.g. `real_input=true`). Don't add assumptions |
| `requirements` | requirement ids, `;` | Only requirements the asker **demands** (e.g. `causal` for "in real time"). Don't add preferences |
| `true_apis` | free text | The functions you would really use, from any library, even if they are not listed. Always useful, especially for `coverage_gap` items |
| `notes` | free text | Anything unclear, and how you decided |

### The five values of `expected`

Decide in this order:

1. **`coverage_gap`**: none of the listed concepts covers the request (e.g. a two-sample KS test, a deep copy
   of arrays, sorting). This will be the most common label, which is expected and fine.
2. **`requirement_conflict`**: the asker's requirements contradict each other in principle, whatever library is
   used. Example: exactly zero phase *and* causal/real-time filtering.
3. **`realizable`**: at least one listed function, possibly with ordinary helper steps, correctly does what is
   asked under every stated requirement.
4. **`implementation_gap`**: the concept is listed, and the requirements are not contradictory in principle, but
   no listed function satisfies all of them. Example: the method exists, but not for the required platform.
5. **`evidence_gap`**: a listed function might satisfy everything, but you cannot confirm a stated requirement from
   its documentation.

If you hesitate between two labels, pick one and explain in `notes`.

## Worked examples

These are invented, so they do not appear in the sheet.

| Request | usable | expected | gold_concepts | acceptable_apis | negative_apis | requirements |
|---|---|---|---|---|---|---|
| "How do I get the power spectrum of my accelerometer data with less noise than a plain FFT?" | yes | realizable | c.psd_estimation | scipy.signal.welch | | |
| "Filter my microphone stream live, with no phase distortion at all" | yes | requirement_conflict | c.lowpass_filtering | | scipy.signal.sosfiltfilt | causal; zero_phase |
| "How do I do a two-sample KS test?" | yes | coverage_gap | | | | |
| "matplotlib legend overlaps my plot" | no | | | | | |

(Check the ids against VOCABULARY.md. The examples only show the format.)

## When you finish

Send `annotator_<yourname>.csv` back. The maintainer runs:

```bash
cappath heldout agree annotator_A.csv annotator_B.csv --adjudicate adjudication.csv
```

This reports agreement for each field (Cohen's kappa). Disagreements are then settled by a third person, or by
discussion between you, with the reason recorded. Finally:

```bash
cappath heldout finalize adjudication.csv      # writes bench/heldout/test.jsonl
```

The test set is frozen (git tag) and evaluated **once**. Nobody may change the atlas to fit these items
afterwards; any atlas change after the freeze needs a new test set.
