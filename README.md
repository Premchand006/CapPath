# CapPath — explainable computational capability atlas (research prototype)

Describe a computational problem in your own words. CapPath traces it through
**concept → algorithm → library API → pipeline**, carries every assumption and guarantee
along the way, and tells you plainly when a request can't be met. It never writes your program for you.

This repository is the first build of the design in `Me.docx`: the **C3M** knowledge model, the
**CP-CAT** reasoning method, and a pilot of **CapAtlasBench**. It is a research prototype for testing
the hypotheses, not a product.

## Quick start

No runtime dependencies (Python ≥ 3.10). numpy/scipy are only needed for `verify` and the tests.

```bash
python -m cappath query "Estimate the dominant frequency of a real-valued signal sampled at 1 kHz"
python -m cappath query "Filter a streaming signal in real time with zero phase shift"
python -m cappath query "Solve Ax = b" --fact matrix_spd=true --require exact_solution
python -m cappath compare alg.lu alg.cholesky
python -m cappath explore c.lowpass_filtering
python -m cappath bench --details
python -m cappath verify          # check atlas API symbols against installed numpy/scipy
python -m cappath props           # list the fact/requirement vocabulary
python -m pytest
```

`pip install -e .` also installs a `cappath` command.

## What a result looks like

For *"Filter a streaming signal in real time with zero phase shift"* CapPath recommends nothing.
Instead it reports:

- **Gap: requirement_conflict.** A causal filter can only have exactly zero phase if it is a pure gain.
- **Smallest relaxations:** drop *causal/streaming* → `scipy.signal.sosfiltfilt`; or drop *zero_phase*
  → linear-phase FIR (`lfilter`, `arm_fir_f32`) or causal IIR (`sosfilt`, `arm_biquad_cascade_df1_f32`).

For a request it *can* meet, each pathway shows why that algorithm and why that API, the full pipeline
(e.g. `rfftfreq → rfft → abs → argmax → freqs[k]`), every condition marked established, unresolved
(an assumption you didn't state) or contradicted (with the step responsible), the limitations, and
the evidence links.

## How the code maps to the research spec

| Spec | Code |
|---|---|
| C3M entities (Concept, Algorithm, API, Evidence, typed relations with conditions / preserved / non-preserved / status) | `cappath/model.py`, `atlas/*.json` |
| Stage 1–2: intent contract I=(G,X,Y,C,H) and concept grounding | `cappath/intent.py` |
| Stages 3–6: algorithm expansion and implementation binding | `tracer._trace_all` |
| Stages 7–10: bidirectional realization tracing over **semantic** types | `tracer.complete_pipeline` (backward relevance pass + forward composition) |
| Forward condition propagation through a pipeline | `Api.establishes` (e.g. forming AᵀA makes the system square for the next step) |
| Stages 11–12: three-valued checks, trace classification | `tracer._evaluate` (`Truth`, `TraceStatus`) |
| Stage 14: gap diagnosis (coverage / conflict / implementation / evidence) + minimal relaxations | `tracer._diagnose` |
| Stage 15: Pareto-relevant alternatives instead of one opaque score | `tracer._pareto` |
| Stage 16–17: evidence-associated explanation trace | `cappath/report.py` |
| Baselines M0 (BM25 intent→API), M1 (intent→concept→API), M2 (CP-CAT without conditions) | `cappath/baselines.py` |
| CapAtlasBench metrics incl. CVR and ATC | `cappath/bench.py`, `bench/pilot.jsonl` |

Design rules that are enforced in code:

- An **unresolved** condition is never promoted to established. A trace whose hard requirement can't be
  shown to hold is listed under *not recommended*, not silently ranked lower.
- **Same array type ≠ same meaning.** Pipelines chain on semantic types. A cross-correlation peak cannot
  become a "dominant frequency", even though both are arrays (`test_semantic_types_block_meaning_mismatch`).
- **Conflict ≠ gap ≠ out of scope.** These are reported differently, and an implementation gap is never
  presented as proof of impossibility.
- **No LLM in the reasoning path.** The parser is lexical and shows which phrase triggered each fact or
  requirement. An LLM front-end could later *propose* an intent contract, but the atlas still decides validity.

## The atlas

`atlas/00_vocabulary.json` holds the properties (facts about the input and requirements on behaviour),
the semantic types, the principled conflicts and the theory references. Each domain file
(`10_signal`, `20_numerics`, `25_data_analysis`, `30_optimization`) holds its concepts, APIs, and
algorithms with `realizes` / `implemented_by`, plus comparative relations
(`EQUIVALENT_UNDER`, `APPROXIMATES`, `ALTERNATIVE_TO`).

The current coverage is 15 concepts, 48 algorithms and 76 APIs across NumPy, SciPy and CMSIS-DSP.
Loading fails with a precise message if any reference dangles. `cappath verify` confirms that all
61 Python symbols exist in the installed numpy 1.26 / scipy 1.15. CMSIS-DSP symbols can't be checked
this way.

**Every relation has status `candidate`.** They were curated with AI assistance and have not been
independently reviewed. Following the spec's rule that generated knowledge must not become trusted
knowledge until validated, the next step is expert review: move each relation to `documentation_cited`
or `expert_reviewed`, and correct it where needed.

## Pilot benchmark — read this before quoting numbers

`python -m cappath bench` on the 25 pilot tasks:

| System | Concept acc | Success@3 | CVR ↓ | ATC | Abstain acc | Gap-type acc |
|---|---|---|---|---|---|---|
| M0 BM25 intent→API | n/a | 0.74 | 0.25 | 0.68 | 0.33 | 0.00 |
| M1 + concept layer | 1.00 | 0.68 | 0.28 | 0.59 | 0.33 | 0.33 |
| M2 + algorithm layer, no conditions | 1.00 | 0.84 | 0.51 | 0.54 | 0.33 | 0.33 |
| M3 full CP-CAT | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 |

**These numbers are not evidence that CP-CAT works.** The same process wrote the atlas and the tasks
(`annotation: author_draft`), so M3 scoring perfectly mainly shows the code does what it was designed to do.
Two things are still informative:

- **The M2 → M3 ablation.** With the same atlas, the algorithm layer alone recommends condition-violating
  pathways about half the time and never detects a conflict or gap. The condition reasoning is what removes those.
- **CVR must be read with Success@k.** M0's violation rate is lower than M2's only because many of its results
  are irrelevant, so they aren't counted as violations.

Evidence would need tasks written and labelled by people who did not build the atlas, held out from atlas
construction. The spec's contamination rules apply: concept-family splits, held-out library bindings, and
unseen paraphrases.

## Known limitations

- The intent parser is lexical. Paraphrases outside the phrase lists won't ground. Cross-domain words can
  collide: "monotonic" means shape-preserving for interpolation but monotonic association for correlation.
- Ties between equally valid pathways are broken alphabetically. There is no cost/performance model yet.
- `breaks` currently means both "violates" and "does not provide" (e.g. `least_squares` and parameter covariance).
  The spec's distinction between these may need two relation types.
- Coverage is deliberately small. The aim is correct, condition-rich relations, not many indexed functions.

## Next steps (from the research plan)

1. Expert review of the 126 candidate relations. Record disagreements; don't hide them.
2. Independently annotated tasks: grow the pilot to the planned 300, with held-out splits.
3. Add the spec's own hard cases: FFT vs Welch resolution, dense vs sparse, offline vs streaming, exact vs approximate.
4. A real M-baseline built on an LLM with documentation retrieval, to answer
   "why can't an LLM + KG + search do this?"
5. Only then: the product surfaces (Capability Explorer, Realization Explorer, Comparison), with an MCP interface for assistants.
