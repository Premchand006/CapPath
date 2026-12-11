<div align="center">

# CapPath

**Explainable computational capability atlas.**
Describe a computing problem in plain words. CapPath traces it through
**concept → algorithm → library API → pipeline**, carries every assumption and guarantee along the way,
and tells you plainly when a request cannot be met.

[![CI](https://github.com/Premchand006/CapPath/actions/workflows/ci.yml/badge.svg)](https://github.com/Premchand006/CapPath/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies](https://img.shields.io/badge/runtime%20deps-none-brightgreen)
![Status](https://img.shields.io/badge/status-research%20prototype-orange)
[![Contributions welcome](https://img.shields.io/badge/contributions-welcome-blueviolet)](CONTRIBUTING.md)

</div>

---

## Contents

- [Why CapPath](#why-cappath)
- [Quick start](#quick-start)
- [What a result looks like](#what-a-result-looks-like)
- [Command reference](#command-reference)
- [The web explorer](#the-web-explorer)
- [How it works](#how-it-works)
- [Related work and what is new](#related-work-and-what-is-new)
- [The atlas and expert review](#the-atlas-and-expert-review)
- [Benchmark: read this before quoting numbers](#benchmark-read-this-before-quoting-numbers)
- [Known limitations](#known-limitations)
- [Contributing](#contributing)
- [Project layout](#project-layout)

## Why CapPath

Search tools map a question to an API name. That breaks down when the *conditions* matter:
an FFT is not a Welch estimate, a Cholesky solve needs a symmetric positive-definite matrix,
a zero-phase filter cannot also be causal. CapPath is not an API finder and not a code generator.

- **Condition-preserving tracing.** Every pathway carries its requirements and guarantees, each marked
  *established*, *unresolved* (an assumption you didn't state) or *contradicted*, with the step responsible.
- **Gap diagnosis.** It separates a *requirement conflict* from a *missing implementation*, an *evidence gap*
  and *out of scope*, and never presents a gap as proof of impossibility.
- **Smallest relaxations.** When nothing fits, it shows which requirement to drop and what that unlocks
  (minimum-cardinality correction sets, each paired with the pipelines it makes valid).
- **Semantic types, not array types.** A cross-correlation peak never becomes a "dominant frequency",
  even though both are arrays.
- **No opaque score.** Alternatives are Pareto-relevant, and the reasons come with them.

Domain coverage today: scientific computing with **NumPy, SciPy and CMSIS-DSP**: signal processing,
numerical linear algebra, data analysis and optimization.

## Quick start

Python ≥ 3.10. The core has **no runtime dependencies**.

```bash
git clone https://github.com/Premchand006/CapPath.git
cd CapPath
pip install -e ".[dev]"          # pytest + numpy/scipy for verify and the tests

cappath query "Filter a streaming signal in real time with zero phase shift"
cappath serve                    # web explorer on http://127.0.0.1:8765
python -m pytest
```

Not installing? Every command also runs as `python -m cappath ...` from the repo root.

| Extra | Installs | Needed for |
|---|---|---|
| `.[verify]` | numpy, scipy | `cappath verify` |
| `.[dev]` | pytest, numpy, scipy | running the tests |
| `.[llm]` | anthropic | the optional LLM systems M4/M5 |

## What a result looks like

For *"Filter a streaming signal in real time with zero phase shift"* CapPath recommends nothing.
Instead it reports:

- **Requirement conflict.** A causal filter can only have exactly zero phase if it is a pure gain.
- **Smallest relaxations:** drop *causal/streaming* → `scipy.signal.sosfiltfilt`; or drop *zero_phase*
  → linear-phase FIR (`lfilter`, `arm_fir_f32`) or causal IIR (`sosfilt`, `arm_biquad_cascade_df1_f32`).

For a request it *can* meet, each pathway shows why that algorithm and why that API, the full pipeline
(e.g. `rfftfreq → rfft → abs → argmax → freqs[k]`), and every condition with its status, naming the step
responsible and whether it *violates* the requirement or simply *does not provide* it.
Limitations and documentation links come with it.

## Command reference

```bash
cappath query "Solve Ax = b" --fact matrix_spd=true --require exact_solution
cappath query "..." --prefer prefer_low_memory --all --json  # full detail, JSON
cappath explore c.lowpass_filtering                  # an entity and its relations
cappath compare alg.lu alg.cholesky                  # conditional equivalence
cappath props                                        # property vocabulary
cappath validate                                     # atlas + benchmark integrity
cappath verify                                       # API symbols vs installed numpy/scipy
cappath bench --details                              # pilot set, systems M0–M3
cappath bench --file bench/probes.jsonl              # untuned paraphrase probes
cappath review export review.csv                     # hand claims to a domain expert
cappath review import review.csv --reviewer NAME     # record their verdicts
cappath bench --stats                                # + bootstrap CIs and paired McNemar tests (Holm)
cappath heldout agree A.csv B.csv --adjudicate adj.csv  # annotator agreement (Cohen's kappa)
cappath heldout finalize adj.csv                     # adjudicated labels -> bench/heldout/test.jsonl
cappath serve --port 8765                            # local web explorer
python scripts/run_experiments.py                    # every system x every task file -> results/<date>/
python scripts/build_heldout_pool.py                 # rebuild the held-out candidate pool (network)
```

## The web explorer

`cappath serve` binds to `127.0.0.1` only and has three views:

- **Trace a request:** what was understood (and from which words), the gap diagnosis, then every pathway
  as one row: concept, algorithm, pipeline steps and conditions. A filled dot means established, a hollow
  ring means assumed but not proven, a struck dot means contradicted.
- **Browse the atlas:** any concept, algorithm or function, with its relations and their review status.
- **Compare two methods:** what the atlas records about whether they are equivalent, and under which conditions.

## How it works

The knowledge model is **C3M** (concepts, algorithms, APIs and typed relations with conditions, evidence
and review status). The reasoning method is **CP-CAT** (condition-preserving cross-abstraction tracing).

| Stage | What happens | Code |
|---|---|---|
| 1–2 | Intent contract *I = (G, X, Y, C, H)*, concept grounding | `cappath/intent.py` |
| 3–6 | Algorithm expansion, implementation binding | `tracer._trace_all` |
| 7–10 | Bidirectional realization tracing over **semantic** types | `tracer.complete_pipeline` |
| — | Forward condition propagation through a pipeline | `Api.establishes` |
| 11–12 | Three-valued checks, trace classification | `tracer._evaluate` |
| 14 | Gap diagnosis + minimal relaxations | `tracer._diagnose` |
| 15 | Pareto-relevant alternatives, no opaque score | `tracer._pareto`, `tracer._sort_key` |
| 16–17 | Evidence-associated explanation | `cappath/report.py`, `cappath/static/index.html` |
| — | Expert validation of atlas claims | `cappath/review.py` |
| — | Baselines M0–M2, LLM systems M4–M5 | `cappath/baselines.py`, `cappath/llm.py` |
| — | CapAtlasBench metrics incl. CVR and ATC | `cappath/bench.py`, `bench/*.jsonl` |

**Design rules enforced in code, each with a test:**

- An **unresolved** condition is never promoted to established.
- **Same array type ≠ same meaning.** The same function can play different semantic roles
  (`numpy.argmax` vs `numpy.argmax[correlation]`).
- **Conflict ≠ implementation gap ≠ evidence gap ≠ out of scope.**
- **Violates ≠ does not provide.** `breaks` and `lacks` are separate.
- **Vocabulary is concept-scoped where words are ambiguous.** "Monotonic" means shape preservation for
  interpolation and monotonic association for correlation.
- **The LLM never decides validity.** In M5 it may only add facts and requirements (each backed by a quote from the request) and concepts
  (by atlas id); the atlas still checks everything, and a requirement conflict still wins.

## Related work and what is new

None of CapPath's reasoning mechanisms is new, and we say so:

| CapPath mechanism | What it is in the literature |
|---|---|
| requires / guarantees | assume-guarantee contracts |
| established / unresolved / contradicted | Kleene three-valued propagation |
| pipeline search over semantic types | OWL-S/WSMO-style and APIphany-style composition |
| smallest relaxation | a minimum-cardinality correction set (QuickXplain, FastDiag, MARCO) |
| the M5 front-end | an instance of LLM-Modulo |

The closest system is **MaRDI MathAlgoDB**, which already attaches requires/precludes conditions to numerical
algorithms. What a prior-art screen (December 2026) did not find elsewhere:

1. contracts on the **algorithm-to-API edge** for NumPy/SciPy/CMSIS-DSP;
2. **conditional equivalence** between algorithms;
3. a **computed, typed diagnosis** of why a request has no valid answer.

The full comparison, a draft novelty statement, formal definitions of the gap types and likely reviewer objections
are in **[docs/related-work.md](docs/related-work.md)**. The screen was not exhaustive, so don't claim "first" until
the items listed there have been checked.

## The atlas and expert review

| File | Holds |
|---|---|
| `atlas/00_vocabulary.json` | properties, semantic types, principled conflicts, theory references |
| `atlas/10_signal.json` | signal processing |
| `atlas/20_numerics.json` | numerical linear algebra |
| `atlas/25_data_analysis.json` | data analysis |
| `atlas/30_optimization.json` | optimization |

**Coverage:** 15 concepts, 48 algorithms, 76 APIs (NumPy, SciPy, CMSIS-DSP), 126 relations,
46 properties, 85 evidence records. `cappath verify` confirms all 61 Python symbols exist in
numpy 1.26 / scipy 1.15; CMSIS-DSP symbols can't be checked that way.

**Every relation is `candidate` until a domain expert reviews it.** None has been reviewed yet.
A ready-to-send packet is in [review/](review/): `atlas_claims.csv`, with 326 claims, 132 of which have no
documentation link and need the expert's judgement, plus `EXPERT_REVIEW_GUIDE.md`.

1. `cappath review export review.csv` writes 326 rows: every relation and every requires / guarantees /
   violates / does-not-provide claim, as a sentence with its documentation link.
2. The expert fills `verdict` (`accept` / `reject` / `revise`) and `notes`.
3. `cappath review import review.csv --reviewer NAME` records it in `atlas/reviews/reviews.json`.

Accepted items become `expert_reviewed`; rejected ones stop being used for reasoning; `revise` flags them;
reviewers who disagree produce `disputed`, which stays visible rather than being averaged away.
Reviews are keyed by content, so editing the atlas files does not detach them.

## Benchmark: read this before quoting numbers

**Pilot set** (`bench/pilot.jsonl`, 30 tasks incl. hard cases: FFT vs Welch, exact vs approximate,
dense vs sparse, offline vs streaming):

| System | Concept acc | Success@3 | CVR ↓ | ATC | Abstain acc | Gap-type acc |
|---|---|---|---|---|---|---|
| M0 BM25 intent→API | n/a | 0.78 | 0.27 | 0.74 | 0.29 | 0.00 |
| M1 + concept layer | 1.00 | 0.74 | 0.31 | 0.66 | 0.29 | 0.29 |
| M2 + algorithm layer, no conditions | 1.00 | 0.87 | 0.57 | 0.58 | 0.29 | 0.29 |
| M3 full CP-CAT | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 |

**Paraphrase probes** (`bench/probes.jsonl`, 8 tasks written without consulting the phrase lists, not tuned afterwards):

| System | Concept acc | Success@3 | False abstain ↓ |
|---|---|---|---|
| M0 BM25 | n/a | 0.43 | 0.14 |
| M3 full CP-CAT | 0.29 | 0.29 | 0.71 |

- **The pilot is not evidence that CP-CAT works.** The same process wrote the atlas and the tasks, so M3's
  perfect score mostly shows the code does what it was designed to do.
- **The M2 → M3 ablation is informative.** Same atlas, same pipelines: without condition checks, over half
  the recommendations violate a stated condition, and no conflict or gap is ever detected.
- **The probes show the real bottleneck: understanding the request.** On plain-language paraphrases the
  lexical parser grounds 2 of 7 realizable requests and plain search beats it. M5 (an LLM front-end
  whose proposals CP-CAT still checks) is the system built to test whether that can be fixed.
- **CVR must be read with Success@k.** A system returning irrelevant results gets a low violation rate for free.
- **Nothing is statistically significant yet.** With `--stats`, no M3 difference on the pilot survives Holm
  correction (smallest p_holm = 0.09, M3 vs M0 on gap type, n = 7). Thirty tasks are too few. That is one reason for
  the held-out set.

**Independent held-out set** ([bench/heldout/](bench/heldout/)): 217 unlabelled candidates, chosen by source and
never by atlas content: 117 DS-1000 originals and 100 Stack Exchange questions from 2009 to Dec 2026. They come
with an annotation guide and the agreement/adjudication tooling. **They are waiting for two annotators who did not
build the atlas.** Only results on that set count as evidence.

<details>
<summary><b>Running the LLM systems (M4, M5)</b></summary>

```bash
pip install -e ".[llm]"
ant auth login                       # or: export ANTHROPIC_API_KEY=...
cappath bench --systems M0,M3,M4,M5
cappath bench --file bench/probes.jsonl --systems M0,M3,M4,M5
cappath query "Line up two microphone recordings in time" --mode M5
```

They use `claude-opus-5-5` with JSON-schema output restricted to atlas ids. M5's admission policy accepts an LLM
fact or requirement only if its supporting quote occurs in the request. Refusals are recorded and reported.
`python scripts/run_experiments.py` runs everything and records which model answered each request. Responses are cached in
`bench/.llm_cache.json` (git-ignored), so reruns are free and outputs can be inspected. One pass over both
sets is about 76 requests. **These systems have only been tested against a fake backend; no live run has
been made.**

</details>

## Known limitations

- The lexical parser misses most paraphrases (see probes). M5 addresses this but is unmeasured.
- Conflict detection is only as complete as the conflict axioms, and there is one so far (causal + zero phase).
  A missing axiom shows up as a missing implementation instead.
- Ranking among equally valid pathways uses a coarse rule (preconditions established, then low/medium/high
  cost); there is no measured performance model.
- Coverage is deliberately small: correct, condition-rich relations over a few indexed functions.
- CMSIS-DSP claims cannot be checked against an installed library.

## Contributing

The project needs people more than code. See **[CONTRIBUTING.md](CONTRIBUTING.md)**. The most valuable help:

1. **Expert review** of the 326 exported atlas claims (signal processing, numerical methods).
2. **Independently written benchmark tasks**, toward the planned 300 with held-out concept families and
   library bindings, by people who did not build the atlas. Only results on those count as evidence.
3. **A live run of M4/M5** on both task sets.
4. **New atlas domains or libraries**, with documentation links for every claim.

## Project layout

```
cappath/            core package (no runtime dependencies)
  model.py          C3M entities and relations
  atlas.py          loading + validation
  intent.py         request → intent contract
  tracer.py         CP-CAT tracing, checks, gap diagnosis
  report.py         text / JSON explanations
  baselines.py      M0–M5 systems
  llm.py            optional LLM front-end (M4/M5)
  bench.py          CapAtlasBench metrics
  stats.py          bootstrap CIs, exact McNemar, Holm correction
  heldout.py        annotator agreement, adjudication, finalisation
  review.py         expert review export/import
  verify.py         API symbol checks
  server.py         local web explorer
  static/           explorer UI
atlas/              the knowledge atlas (JSON)
bench/              pilot tasks and paraphrase probes; heldout/ = independent test set (in progress)
review/             expert-review packet for the 326 atlas claims
docs/               related work, novelty claim, formal gap definitions
scripts/            held-out pool builder, experiment runner
tests/              pytest suite
```
