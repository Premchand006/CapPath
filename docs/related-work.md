# Related work and novelty claim

This is the paper-ready positioning of CapPath. It comes from a prior-art screen done in December 2026,
recorded in `reports/CapPath novelty and prior art.md` with full notes under `research_notes/`.
**The screen was not a systematic review.** See [What has not been checked](#what-has-not-been-checked) before
claiming "first" anywhere.

## Position in one paragraph

None of CapPath's reasoning mechanisms is new, and the paper should say so first:

| CapPath mechanism | What it is in the literature |
|---|---|
| requires / guarantees | assume-guarantee contracts |
| established / unresolved / contradicted | Kleene three-valued propagation |
| pipeline search over semantic types | OWL-S/WSMO-style and APIphany-style composition |
| "smallest relaxation" | a minimum-cardinality correction set |
| M5, where the LLM proposes and the atlas decides | an instance of LLM-Modulo |

What CapPath adds is a **domain encoding** and a **failure typing**, and its value has to come from an
**independently built evaluation**. The domain encoding is contract-annotated algorithm-to-API edges for
scientific-computing libraries, plus conditional equivalence between algorithms. The failure typing is a
computed label for why a request has no valid answer.

## Closest work, by component

| CapPath component | Closest work | What CapPath adds (our reading) |
|---|---|---|
| Layers: request → concept → algorithm → API | **MaRDI MathAlgoDB** links Algorithm, Algorithmic Problem/Task and Software (solves, implemented by) [1]. **EDAM / bio.tools** maps operations to tools, about 33k tools [2]. **OntoDM / ML-Schema** separate algorithm specification, implementation and run [3]. **CAPIR** has an LLM split a task into subtasks and retrieves APIs per subtask [4] | Goes down to individual library functions and multi-step pipelines. MathAlgoDB's "software" is a whole package. EDAM deliberately leaves out the algorithm layer |
| requires / violates conditions | **MathAlgoDB** `requires` / `recommends` / `precludes`, e.g. "CG requires a symmetric positive-definite matrix" and "Forward Euler precludes stiffness" [1] | MathAlgoDB attaches conditions to *tasks*. CapPath attaches them to *algorithm→API edges* and to each API step |
| guarantees / does-not-provide | Assume-guarantee contracts [5]. OWL-S inputs/outputs/preconditions/effects and WSMO pre/post-conditions [6]. 2026 agent tool contracts: Soteria, ToolGate [7] (seen only in search snippets) | The properties are mathematical properties of numerical outputs (zero phase, causality, linear vs circular convolution), not world state or safety. It also records *does not provide* as distinct from *violates* |
| Three-valued status | Kleene strong logic. Planning with unknown fluents (the K language) [8]. WSMO "assumptions" | Its effect on behaviour: unknown is never counted as satisfied, and the user sees it as an evidence gap |
| Semantic types over pipelines | **APIphany** (PLDI 2022) mines semantic types to compose API calls; 29 of 32 tasks solved, 4 without types [9] | Types are curated for scientific meaning (amplitude spectrum vs correlation lags), not mined field types. It explains or abstains instead of synthesising code |
| Minimal requirement relaxation | QuickXplain [10], FastDiag [11], plausible repairs [12], MARCO MUS/MCS enumeration [13], failing-subquery analysis in databases and SPARQL [14], MOID [15] | Each relaxation comes with the pipelines it makes valid (witness pipelines). Incremental at best |
| Typed gap diagnosis | Patent **CN122363691B** (granted 2026-09-18): capability graph with pre/post-states, evidence credibility and typed *post-execution* failure diagnosis [16]. **Fail-TaLMs** separates "tool unavailable" from "information insufficient" [17] | *Pre-execution* infeasibility of a request, split into four kinds: a conflict that holds whatever the library offers, a catalogue gap, an evidence gap, and out of scope |
| Conditional equivalence between algorithms | **None found.** MathAlgoDB's "equivalent to" links a computational task to an algorithmic task. OWL equivalence is unconditional | Our most defensible contribution to representation. Not yet checked against linear-algebra compilers (Linnea, FLAME) |
| Expert review of each claim | MaRDI topic-level community review. bio.tools machine-assisted curator triage. ORKG versioning [18] | A review state on each relation and each claim (candidate / expert_reviewed / disputed / needs_revision / rejected). Disagreement is kept, not averaged away. Wikibase statement ranks are a near analogue |
| Abstention | When2Call [19], BFCL irrelevance and missing-function categories [20], FeasiGen [21] | Those treat abstaining as the LLM's choice. Here it is derived symbolically, and the cause is typed |
| LLM front-end checked by the atlas | LLM-Modulo [22], Logic-LM [23], LINC [24], graph-constrained reasoning [25]. Feeding a minimal unsatisfiable core back to an LLM cut fabricated answers to infeasible problems from 79% to 7% [26] | Admission policy: the LLM may only *add* facts, requirements and concepts. Each needs a quote from the request and an atlas id. It can never remove a requirement or decide validity |
| Benchmark | **NESTFUL**: 1,800+ nested API sequences, GPT-4o at 28% full match [27]. APIBench [28] | Scores condition validity (CVR), coverage of the abstraction trace (ATC) and the gap type, instead of exact sequence match |
| CMSIS-DSP mapping | MathWorks Embedded Coder code-replacement libraries map DSP operations to CMSIS calls under conditions [29] | An academic, explainable atlas spanning several libraries. No academic work found on recommending CMSIS-DSP functions |

## Novelty statement (draft for the paper)

> CapPath is a curated capability atlas for scientific-computing libraries (NumPy, SciPy, CMSIS-DSP). It has three
> parts. (i) **Algorithm-to-API edges** carry contracts about the mathematical meaning of signals and results:
> requires, guarantees, violates, does not provide. (ii) Algorithms are linked by **conditional-equivalence**
> relations that state when one may replace another. (iii) A request that cannot be met gets a **computed, typed
> diagnosis**. It separates requirement conflicts that hold for any catalogue from catalogue gaps and from
> evidence gaps, and gives minimum-cardinality correction sets, each paired with the pipelines it makes valid.
> The reasoning is standard: assume-guarantee composition, Kleene propagation, correction-set diagnosis and
> LLM-Modulo-style gating. Our contributions are the domain encoding, the failure typing, an LLM admission policy
> restricted to additive, quote-grounded proposals that use atlas ids, and an independently annotated benchmark
> showing [RESULT — fill only from the held-out test set].

Use "to our knowledge, the first …" only after the items under
[What has not been checked](#what-has-not-been-checked) come back clean. Until then write "a".

## Formal definitions of the gap types (as implemented)

The definitions below describe what `cappath/tracer.py::_diagnose` computes; they are not hand labels.

| Symbol | Meaning |
|---|---|
| R | the hard requirements: stated ones plus those they imply (`Atlas.expand_requirements`) |
| F | the facts about the user's data |
| K | the conflict axioms. Each is a set of requirement properties that cannot hold together, whatever the implementation (`atlas/00_vocabulary.json` → `conflicts`) |
| Π(R, F) | the candidate traces found by CP-CAT for the grounded concepts |
| valid(π) | trace π has no condition marked contradicted and no requirement left unresolved, so it can be recommended |

Each request gets one label, checked in this order:

1. **Out of scope** (`coverage_gap`): no concept is grounded, or a grounded concept has no linked algorithm.
2. **Requirement conflict** (`requirement_conflict`): some κ ∈ K satisfies κ ⊆ R. The requirements are
   inconsistent with the domain axioms alone, so the catalogue does not matter. Each relaxation drops one
   member of κ.
3. **None**: some π ∈ Π is valid.
4. **Evidence gap** (`evidence_gap`): no π is valid, but some π composes and has no contradicted condition. It
   fails only because a requirement is *unresolved*: nothing indexed shows the requirement holds.
5. **Missing implementation** (`implementation_gap`): every π is contradicted or fails to compose. R is consistent
   with K but not with the catalogue.

**Relaxations** (cases 4 and 5) are the smallest sets D ⊆ R, with |D| ≤ 3, such that re-tracing with R \ D
(implications re-derived) yields a valid trace. They are found by enumerating sizes in increasing order and
stopping at the first size with any result. In correction-set terms they are **minimum-cardinality correction
sets** over R, not every minimal correction set. Larger catalogues should use MARCO or FastDiag.

**Honest limits to state in the paper:**
- K currently holds **one** axiom (causal + zero phase). Conflict detection is only as complete as K. A conflict
  missing from K is reported as a missing implementation, which is the more conservative wrong answer.
- Conflict detection is a subset test against declared axioms, not a satisfiability check over a logical theory.

## Likely reviewer objections and our answers

1. **"This is OWL-S/WSMO composition with a new ontology."** Concede the lineage. The differences are the
   domain semantics of the conditions and the typed diagnosis when composition fails. The SAM matcher ignored
   preconditions and effects, considering their usefulness unclear [6]. Do not claim that earlier composition
   planners never typed their failures until that is checked.
2. **"Smallest relaxation is a minimal correction set."** Concede, and use the correction-set vocabulary (done
   above).
3. **"Contracts and Kleene logic are old."** Concede. The differentiators are the recorded non-guarantee and the
   evidence gap shown to the user.
4. **"LLM-Modulo already exists; M5 is just engineering."** Answer only with numbers: how often the admission
   policy rejects LLM additions, and M5 vs M4 on CVR at comparable concept accuracy.
5. **"The evaluation is circular."** This is fatal for the pilot. It is answered only by the held-out set in
   `bench/heldout/`, labelled by people who did not build the atlas.
6. **"The gap types are a taxonomy, not a technique."** Answered by the definitions above, which the code
   computes.
7. **"Hand-curated, three libraries, won't scale."** State it as a limitation. A possible follow-up: mine
   candidate conditions from docstrings with an LLM, and measure how much expert review is needed to accept
   them.

## What has not been checked

Any of these could undercut "first". Check them before submission:
- **CQARA** (Ain Shams Eng. J. 2026, DOI 10.1016/j.asej.2026.104354): could not be accessed.
- **Linnea, FLAME** (linear-algebra compilers): conditional algorithm variants. Most relevant to conditional
  equivalence.
- **Felfernig et al., *Knowledge-Based Configuration* (2014)**: may already type failures as inherent conflict
  vs catalogue gap.
- **i\*/Tropos** goal-label propagation.
- **SWO, OntoMathPRO, DLMF-related ontologies**: numerical-method ontologies.
- **Unit-of-measure / dimensional type systems**: related work for semantic types.
- **CN122363691B, US20240054034A1, WO2025117845A1**: full claim sets (only summaries were read). This is
  technical positioning, not a legal opinion.

## References

1. Schembera et al., MathAlgoDB (MaRDI). arXiv:2408.10003v2, 2025. https://arxiv.org/html/2408.10003v2
2. EDAM: https://pmc.ncbi.nlm.nih.gov/articles/PMC3654706/ ; bio.tools, NAR 2026, DOI 10.1093/nar/gkag420
3. ML-Schema: arXiv:1807.05351
4. CAPIR: arXiv:2402.19431
5. Benveniste et al., *Contracts for System Design*, Foundations and Trends in EDA, 2018
6. W3C WSMO submission: https://www.w3.org/Submission/WSMO/ ; Brogi et al., SAM: https://pages.di.unipi.it/brogi/papers/SAM.pdf
7. Soteria: arXiv:2611.17880 ; ToolGate: https://openreview.net/forum?id=BRHv9AUhhD (snippet-level)
8. Eiter et al., the K planning language: arXiv:cs/0112006
9. Guo et al., APIphany, PLDI 2022: arXiv:2203.16697
10. Junker, QuickXplain, AAAI 2004
11. Felfernig et al., FastDiag, AI EDAM 2012: arXiv:2102.09005
12. Felfernig et al., Plausible repairs for inconsistent requirements, IJCAI 2009
13. Liffiton et al., MARCO, Constraints 2016: https://github.com/liffiton/marco
14. Godfrey 1997 ; Fokou et al., KAIS 2016, DOI 10.1007/s10115-016-0941-0
15. MOID: arXiv:2508.03406
16. CN122363691B: https://patents.google.com/patent/CN122363691A/en
17. Fail-TaLMs: arXiv:2503.14227
18. ORKG: arXiv:1901.10816
19. Ross et al., When2Call, NAACL 2025: https://aclanthology.org/2025.naacl-long.174
20. BFCL v3: https://gorilla.cs.berkeley.edu/blogs/13_bfcl_v3_multi_turn.html
21. FeasiGen: arXiv:2605.28532
22. Kambhampati et al., LLM-Modulo, ICML 2024
23. Logic-LM: arXiv:2305.12295
24. LINC: arXiv:2310.15164
25. Graph-constrained Reasoning, ICML 2025: arXiv:2410.13080
26. arXiv:2608.14771 (minimal-core-guided repair)
27. Basu et al., NESTFUL, EMNLP 2025: https://aclanthology.org/2025.emnlp-main.1702
28. Peng et al., APIBench, TSE 2023: arXiv:2112.12653
29. MathWorks, ARM Cortex code generation: https://www.mathworks.com/help/dsp/arm-cortex-a-and-m-code-generation.html
