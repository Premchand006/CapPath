# Contributing to CapPath

Thanks for your interest. CapPath is a research prototype, and its biggest needs are **domain expertise
and independent test data**, not more code. Every kind of contribution below is welcome.

## Ways to help

| Contribution | Who it suits | Where to start |
|---|---|---|
| Review atlas claims | Signal processing / numerical methods experts | [Expert review](#1-expert-review-of-atlas-claims) |
| Write benchmark tasks | Anyone who did **not** build the atlas | [Benchmark tasks](#2-independent-benchmark-tasks) |
| Extend the atlas | Library-savvy users | [Atlas changes](#3-atlas-changes) |
| Fix bugs, improve code | Python developers | [Code changes](#4-code-changes) |
| Report a problem | Everyone | [Open an issue](https://github.com/Premchand006/CapPath/issues/new/choose) |

## Development setup

```bash
git clone https://github.com/Premchand006/CapPath.git
cd CapPath
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m pytest
cappath validate
```

Before opening a pull request, both `python -m pytest` and `cappath validate` must pass. CI runs them on
Python 3.10–3.12.

## 1. Expert review of atlas claims

```bash
cappath review export review.csv
```

This writes one row per claim (relation, requires, guarantees, violates, does-not-provide) as a plain
sentence with a documentation link. Fill in `verdict` (`accept` / `reject` / `revise`) and `notes`, then:

```bash
cappath review import review.csv --reviewer "Your Name"
```

Commit the updated `atlas/reviews/reviews.json` in a pull request, or attach the CSV to an
**Atlas claim review** issue if you prefer not to use git. Partial reviews are useful: review only the
rows in your area.

## 2. Independent benchmark tasks

Results only count as evidence on tasks written by people who did not build the atlas. Please:

- **Do not read** `cappath/intent.py` phrase lists or the existing tasks first. Write from your own experience.
- Describe a real computational problem in plain words, with any facts and requirements you know.
- Include requests that *cannot* be met (conflicting requirements) and ones outside the atlas's coverage.

Submit them through the **Benchmark task** issue template, or as JSON lines in a new file under `bench/`
following the format of `bench/pilot.jsonl`. Do not edit existing task files to make results look better.

## 3. Atlas changes

Atlas data lives in `atlas/*.json`. For every new concept, algorithm, API or relation:

- Give a **documentation link** or theory reference as evidence for each claim.
- Use `status: "candidate"`. Only the review workflow promotes a claim.
- Prefer few, condition-rich relations over many shallow ones.
- Run `cappath validate` and, for NumPy/SciPy symbols, `cappath verify`.

## 4. Code changes

- Keep the core free of runtime dependencies. numpy/scipy are only for `verify` and tests; `anthropic`
  only for `cappath/llm.py`.
- The design rules listed in the README are enforced by tests. A change that weakens one needs
  a discussion in an issue first.
- Add or update tests for behaviour changes.
- Keep pull requests focused: one change per PR, with a clear description.

## Reporting results honestly

When you report benchmark numbers, state which task file and which systems you used, and whether the tasks
were written independently. Never present pilot-set results as evidence that CP-CAT outperforms baselines.

## Code of conduct

Be respectful and constructive. Disagreement about a claim is valuable: record it in a review rather than
arguing it away.
