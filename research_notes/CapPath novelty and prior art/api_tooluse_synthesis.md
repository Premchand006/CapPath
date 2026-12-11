# Prior art overlapping CapPath: API recommendation, multi-step tool-use benchmarks, abstention, and type-directed synthesis

Scope note: a budget of about 18 search/fetch calls. Paper-level facts come from abstracts, ACL Anthology or arXiv pages, and project blogs. I did not read most papers in full, so claims about what a paper does *not* do (e.g. "no semantic types") are marked as inference unless a source says so.

## Q1. API recommendation (APIBench, CQARA, LLM-based recommenders): do any handle API preconditions/constraints or abstain when no API fits?

### Takeaway
Classical and LLM-era API recommendation (APIBench, CAPIR, RAG over API docs) ranks or retrieves APIs for a query. It is scored by retrieval or code-generation accuracy. In the sources I checked, none attaches per-relation preconditions or guarantees with a 3-valued status, and none has a typed "no API fits" outcome. Constraint knowledge does exist, but in a separate line of work on API-misuse detection (KGAMD, DSChecker), which checks code that has already been written rather than recommending APIs.

### Cited Findings
- APIBench: Peng, Li, Gu, Li, Wang, Gao, Lyu (CUHK), "Revisiting, Benchmarking and Exploring API Recommendation: How Far Are We?", IEEE TSE 49(4):1876–1897, 2023, DOI 10.1109/TSE.2022.3197063. It has APIBench-Q (query-based; 6,563 Java and 4,309 Python queries) and APIBench-C (code-based), and evaluates 11 approaches and 4 IDEs. It studies query reformulation, recommendation-point position, and low-resource settings — [arXiv 2112.12653](https://arxiv.org/abs/2112.12653); [GitHub](https://github.com/JohnnyPeng18/APIBench); [Zenodo](https://doi.org/10.5281/zenodo.10066550). The sources disagree on the Python APIBench-C project count: 2,223 in the paper vs 2,361 on Zenodo.
- CAPIR (Feb 2024, "Compositional API Recommendation for Library-Oriented Code Generation"): an LLM Decomposer splits the task into subtasks, an embedding Retriever finds APIs per subtask, and an LLM Reranker filters them. On the Torchdata-Code benchmark, pass@100 rose from 16.0% to 28.0% — [arXiv 2402.19431](https://arxiv.org/abs/2402.19431). This is the closest LLM work to CapPath's "concept -> algorithm -> API" decomposition. It produces API lists for code generation, not a condition-checked pipeline.
- "When LLMs Meet API Documentation: Can Retrieval Augmentation Aid Code Generation…" (2025, HKUST): studies RAG over API docs. Many wrong API uses come from failing to retrieve the correct API's docs or from being misled by highly ranked irrelevant docs — [arXiv 2503.15231](https://arxiv.org/abs/2503.15231).
- Gorilla pairs a fine-tuned LLaMA with a document retriever for API calls (described as such in LibRec) — [arXiv 2508.09791](https://arxiv.org/pdf/2508.09791).
- Constraint knowledge in a neighbouring line of work: KGAMD (FSE 2021) builds an API-constraint knowledge graph with call-order and condition-checking relations, plus return conditions and exception triggers, and uses it to detect misuse. It reached 0.60 precision and 0.28 recall on MuBench — [PDF](https://xin-xia.github.io/publication/fse214.pdf). DSChecker (2025) uses LLMs to detect and fix API misuse in data-science libraries, arguing that static parameter and return types are not enough for Python because constraints depend on runtime data — [arXiv 2509.25378](https://arxiv.org/html/2509.25378v1). "Identifying and Mitigating API Misuse in LLMs" (2025) gives a taxonomy that includes "intent misuse" — [arXiv 2503.22821](https://arxiv.org/abs/2503.22821). Explore-Construct-Filter (2025) builds API knowledge graphs with LLMs — [arXiv 2502.13412](https://arxiv.org/abs/2502.13412).
- A numeric-constraint study covering 28 PyTorch and NumPy APIs found that even GPT-4-Turbo struggles to generate valid parameters under constraints — surfaced via [par.nsf.gov 10580926](https://par.nsf.gov//servlets/purl/10580926). I did not open this source, so the title and venue are unverified.

### Inferences
- CapPath's difference from APIBench, CAPIR, and RAG approaches: they output ranked APIs or code and are scored on hit or pass rates. CapPath outputs an explained, condition-checked pipeline and can abstain with a typed diagnosis. I found no API recommender with "established / unresolved / contradicted" condition status or minimal requirement relaxation.
- The closest work on constraint semantics is the API-constraint knowledge graph (KGAMD). It is used *post hoc* on code to flag misuse, not to choose APIs from natural language. CapPath could position itself as moving constraint knowledge from misuse detection into recommendation, with abstention.
- Where CapPath does not differ: decomposing NL into sub-capabilities and retrieving APIs per step is established (CAPIR). The "concept -> API" mapping alone is not novel.

### Gaps
- CQARA (Ain Shams Eng. J. 2026, DOI 10.1016/j.asej.2026.104354): not verified. DOI resolution redirected to Elsevier, and ScienceDirect returned HTTP 403. A web search for "CQARA" found nothing. Its content, and whether it handles constraints or abstention, is unknown.
- APIGen, ToolCoder, and DocPrompting were not checked individually within the budget. My training knowledge (not re-verified): DocPrompting is ICLR 2023 (Zhou et al.) and retrieves docs for code generation; ToolCoder (2023) teaches code models to call API search tools; APIGen (2024, Salesforce) is a data-generation pipeline for function-calling data. None is known to me to do precondition checking or abstention, but this needs verification.

## Q2. Multi-step API-call benchmarks: which evaluate constraint violations, abstention ("no valid tool"), or semantic type compatibility between steps?

### Takeaway
NESTFUL is the closest benchmark to CapPath's pipelines: nested calls where one call's output feeds the next. Its reported metrics are sequence match and win rate, not type or condition validity. BFCL has explicit irrelevance-detection and missing-function categories, the closest benchmark form of abstention. ToolSandbox tests implicit state dependencies and insufficient information. In what I checked, no benchmark scores semantic type compatibility between steps or gives a typed reason for infeasibility.

### Cited Findings
- NESTFUL: Basu, Abdelaziz, Kate, Agarwal, Crouse, Rizk, Bradford, Munawar, Kumaravel, Goyal, Wang, Lastras, Kapanipathi (IBM Research), EMNLP 2025 main, pp. 33538–33547. It has 1,800+ nested sequences where outputs feed later calls' arguments, and all calls are executable. Best model in v3: GPT-4o, 28% full-sequence match and 60% win rate. It is released under Apache 2.0 — [ACL Anthology](https://aclanthology.org/2025.emnlp-main.1702); [arXiv 2409.03797v3](https://arxiv.org/abs/2409.03797v3). Earlier arXiv versions report different numbers (best ≤25%; first version had 300 human-annotated samples). The arXiv abstract does not mention abstention, constraint violations, or type checks.
- BFCL (Gorilla, UC Berkeley): has a "function relevance detection" category where none of the provided functions should be called, and the expected output is no call — [Gorilla blog](https://gorilla.cs.berkeley.edu/blogs/8_berkeley_function_calling_leaderboard.html). V3 multi-turn adds a "missing function" category: the model must recognise that no available function fits, and the function is supplied in the next turn — [BFCL v3 blog](https://gorilla.cs.berkeley.edu/blogs/13_bfcl_v3_multi_turn.html). Epoch AI gives the v4 weights as 10% irrelevance and 30% multi-turn, rates v4 "Flawed", and found mislabeled items — [Epoch AI review](https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review). CAREFUL-Bench notes that BFCL's multi-turn checker checks only the final state, not the calls that produced it — [arXiv 2611.02978](https://arxiv.org/pdf/2611.02978).
- ToolSandbox (Apple; Findings of NAACL 2025, pp. 1160–1183): stateful, conversational, with implicit state dependencies between tools. State dependency, canonicalization, and insufficient-information scenarios remain hard for strong models — [arXiv 2408.04682](https://arxiv.org/abs/2408.04682); [Apple ML](https://machinelearning.apple.com/research/toolsandbox-stateful-conversational-llm-benchmark); [GitHub](https://github.com/apple/ToolSandbox).
- Python scientific-library code-generation benchmarks (not tool-use): DSCodeBench covers NumPy and SciPy among 10 libraries, built from Stack Overflow; GPT-4o pass@1 is 0.392 in v3 (v1 reports 0.202) — [arXiv 2505.15621](https://arxiv.org/abs/2505.15621). LibEvolutionEval covers SciPy and other libraries and finds version-mismatch errors — [arXiv 2412.04478](https://www.arxiv.org/pdf/2412.04478).

### Inferences
- NESTFUL overlaps CapPath on output-to-input chaining. It differs in that NESTFUL measures whether an LLM *produces* the right call sequence, whereas CapPath *checks and explains* the validity of a sequence over semantic types and conditions, and abstains. CapPath's multi-step benchmark could be framed as complementary: graded on validity and abstention type, not exact sequence match.
- BFCL's irrelevance and missing-function categories are binary (call or don't call). CapPath's four-way gap typing (requirement conflict, missing implementation, evidence gap, out of scope) goes finer, judging from the BFCL category descriptions.
- ToolSandbox's "implicit state dependencies" resemble preconditions, but they are about world state (e.g. cellular on before messaging), not mathematical or semantic data properties.

### Gaps
- ToolBench/ToolLLM, API-Bank, StableToolBench, and tau-bench were not individually re-verified in this session. From training knowledge (unverified here): ToolBench/ToolLLM (ICLR 2024) and StableToolBench (2024) score pass and win rates on RapidAPI tools. API-Bank (EMNLP 2023) covers call, retrieve+call, and plan. tau-bench (2024) checks policy compliance in retail and airline domains, which is the closest to "constraint violations", but those are business-policy rules, not semantic types.
- I could not confirm the API sources NESTFUL uses (math or scientific functions?) from the abstract page alone.

## Q3. LLM tool use with abstention / unanswerable / infeasible requests (2024–2026)

### Takeaway
A clear 2024–2026 line exists: When2Call (NAACL 2025), Fail-TaLMs (2025), the incomplete-conditions benchmark (2024), FeasiGen (2026), and BFCL irrelevance. All treat abstention as a behavioural choice by the LLM (answer, call, ask, or refuse). None I found derives the refusal from a symbolic check or diagnoses *why* the task is infeasible in a typed way.

### Cited Findings
- When2Call: Ross, Mahabaleshwarkar, Suhara (NVIDIA), NAACL 2025 long, pp. 3391–3409. A multiple-choice evaluation over four options: direct answer, tool call, follow-up question, or "unable to answer". All questions require tools, so a direct answer is a hallucination. Benchmark and training data are released — [ACL Anthology](https://aclanthology.org/2025.naacl-long.174); [arXiv 2504.18851](https://arxiv.org/abs/2504.18851); github.com/NVIDIA/When2Call.
- Fail-TaLMs (Mar 2025): tests tool-augmented models under information insufficiency and tool unavailability. It has 1,749 examples, 906 tools, 21 categories, and executable environments — [arXiv 2503.14227](https://arxiv.org/abs/2503.14227).
- "Can Tool-augmented LLMs be Aware of Incomplete Conditions?" (Jun 2024, revised): modifies existing tool-use instances so that no appropriate tool or enough information is available. Larger models recognise tool unavailability fairly well but struggle more with insufficient information — [arXiv 2406.12307](https://arxiv.org/abs/2406.12307).
- "Do Agents Know What They Can't Do? Evaluating Feasibility Awareness in Tool-Using Agents" (FeasiGen, May 2026): masks the tools a task depends on, then measures recognition of infeasibility and stopping. It covers 9 models; multi-agent setups reduce erroneous execution — [arXiv 2605.28532](https://arxiv.org/abs/2605.28532).
- Symbolic constraint checking on agent tool calls: SMT-based policy checking of planned tool calls (Mar 2026) — [arXiv 2603.20449](https://arxiv.org/html/2603.20449). Ontology-to-tools compilation for semantic constraint enforcement (2026) — [arXiv 2602.03439](https://arxiv.org/pdf/2602.03439); only the title was seen, content unverified. λ_A, a typed lambda calculus for LLM agent composition with Coq-mechanised type safety — [arXiv 2604.11767](https://arxiv.org/pdf/2604.11767).

### Inferences
- CapPath's distinguishing points against this line: (a) abstention comes from the symbolic atlas, not from the LLM's judgement; (b) the abstention is *typed*, separating "tool missing" (≈ Fail-TaLMs and FeasiGen "tool unavailability") from "requirements conflict" and "evidence gap"; (c) it proposes minimal relaxations. I found no benchmark that labels infeasibility by cause beyond the "missing tool" vs "missing info" split, which Fail-TaLMs and arXiv 2406.12307 roughly provide. The latter split partially overlaps CapPath's gap taxonomy and should be cited as such.
- The "LLM proposes, symbolic layer checks" architecture has neighbours in 2026 (SMT policy checking, ontology-compiled constraints). CapPath should not claim novelty for the neuro-symbolic gating pattern itself, only for applying it to semantic-type capability pipelines with typed gap diagnosis.

### Gaps
- Venues for Fail-TaLMs, arXiv 2406.12307, and FeasiGen were not confirmed (arXiv only).
- I did not search for "minimal relaxation" or counterfactual-repair proposals in tool-use agents. Related prior art may exist in constraint programming (minimal unsatisfiable cores, MaxSAT relaxation), which is outside this note's scope.

## Q4. Type-directed / component-based synthesis over library APIs (APIphany semantic types, Hoogle+, SyPet, Guo dissertation)

### Takeaway
APIphany (PLDI 2022) is the closest conceptual overlap with CapPath's "semantic types". It infers fine-grained semantic types (e.g. `Channel.id -> [User.id]`) for APIs and uses them to compose multi-call programs. The difference is that APIphany's semantic types are mined data-provenance or identity types for REST APIs, used to *synthesise* programs. CapPath's are domain-meaning types (amplitude spectrum vs correlation lags), with condition status, used to *explain or abstain* without generating code.

### Cited Findings
- APIphany: Zheng Guo, David Cao, Davin Tjong, Jean Yang, Cole Schlesinger, Nadia Polikarpova, "Type-Directed Program Synthesis for RESTful APIs", PLDI 2022. A component-based synthesiser using fine-grained "semantic types". An analysis phase infers semantic type annotations from observed invocations ("witnesses", type mining), and a synthesis phase composes calls. Example: Slack `conversations_members : Channel.id -> [User.id]`, used to solve `Channel.name -> [Profile.email]`. Evaluated on 3 real APIs and 32 tasks; 29 solved, 23 in the top 10 — [arXiv 2203.16697](https://arxiv.org/abs/2203.16697); [PDF](https://cseweb.ucsd.edu/%7Enpolikarpova/publications/pldi22.pdf); [PLDI page](https://pldi22.sigplan.org/details/pldi-2022-pldi/25/Type-Directed-Program-Synthesis-for-RESTful-APIs).
- Zheng Guo, "Type-Directed Program Synthesis for Complex APIs", PhD dissertation, UC San Diego, 2024 (chair: N. Polikarpova). Proposes type-directed synthesis to automate API navigation. Chapters include "Type-Directed Program Synthesis Using Equality-Constrained Tree Automata" and a REST API chapter (APIphany) — [eScholarship](https://escholarship.org/uc/item/95g6s7r1).

### Inferences
- Where CapPath does not differ: propagating fine-grained types over API compositions to find well-typed multi-step pipelines is APIphany's core idea, and SyPet/Hoogle+ before it. CapPath's pipeline search (rfftfreq -> rfft -> abs -> argmax typed as "amplitude spectrum" etc.) is an instance of semantic-type-directed component composition. It must cite APIphany as the closest prior art for "semantic types" and not claim that concept as new.
- Where CapPath differs (based on the APIphany abstract and examples): (1) APIphany's types are entity-field locations (`Channel.id`) mined from JSON witnesses, while CapPath's types encode scientific meaning and come from a curated atlas; (2) APIphany has no requires/guarantees/violates/does-not-provide conditions with a 3-valued status; (3) APIphany ranks synthesised programs and does not abstain with a typed gap diagnosis or propose relaxations; (4) APIphany takes a type query as input, while CapPath starts from natural language via a concept/algorithm layer.
- Equality-constrained tree automata (Guo's dissertation) and Hoogle+/SyPet use Petri nets or tree automata for search. CapPath's search mechanism should be compared to these if it does reachability over types.

### Gaps
- Hoogle+ (POPL 2020), SyPet (POPL 2017), and the "specification-guided component synthesis, PACMPL 2022" paper were not re-verified in this session. I found no 2024–2026 follow-up that applies semantic types to numerical or scientific libraries.

## Q5. Scientific-computing-specific API discovery (NumPy/SciPy/MATLAB), DSP/embedded (CMSIS) mapping, and cross-library API mapping with LLMs

### Takeaway
I found no work on NL-to-API capability mapping specific to NumPy/SciPy/CMSIS with conditions or abstention. Existing work covers code generation on data-science libraries (DSCodeBench, LibEvolutionEval), LLM library migration and API mapping (Islam et al. 2025, PyMigTool, TransLibEval), and rule-based MATLAB-to-CMSIS replacement (MathWorks code replacement libraries). This is the weakest-covered area and the most plausible part of CapPath's novelty claim, with the caveat that I may have missed something.

### Cited Findings
- "Using LLMs for Library Migration" (Islam et al., 2025): most earlier tools stop at API mapping. GPT-4o migrated 94% of code changes correctly, and 64% of full migrations passed tests — [arXiv 2504.13272](https://arxiv.org/abs/2504.13272). PyMigTool builds an end-to-end Python migration tool evaluated on 717 migrations — [arXiv 2510.08810](https://arxiv.org/pdf/2510.08810v1).
- TransLibEval: library-targeted code translation; accuracy drops by over 60% on average compared with library-free tasks, and over 50% of failures are API-related (e.g. calling an irrelevant API) — [arXiv 2509.12087](https://arxiv.org/abs/2509.12087).
- LibRec (2025): a benchmark for retrieval-augmented LLMs recommending library migrations — [arXiv 2508.09791](https://arxiv.org/pdf/2508.09791).
- Deprecated-API usage by LLMs, with API mappings mined from docs and changelogs — [arXiv 2406.09834](https://arxiv.org/abs/2406.09834).
- MathWorks Embedded Coder uses code replacement libraries to map DSP System Toolbox operations to CMSIS-DSP calls. The replacement is conditional, e.g. not applied below an input-length threshold unless overridden — [MathWorks](https://www.mathworks.com/help/dsp/arm-cortex-a-and-m-code-generation.html); [Cortex-A CMSIS functions](https://www.mathworks.com/help/ecoder/armcortexa/ug/supported-cmsis-library-functions-for-arm-cortex-a-processors.html).
- SciPy 2026 talk: LLMs evaluated on scientific code with a SciCode-style benchmark; domain tools (MCP servers, skills) helped — [pretalx](https://pretalx.com/scipy-2026/talk/3GRQ87/).

### Inferences
- MathWorks code replacement libraries are a non-LLM industrial precedent for conditional algorithm-to-CMSIS mapping, with conditions such as size thresholds. CapPath's CMSIS-DSP relations with "requires" conditions resemble them and should acknowledge them.
- LLM API mapping and migration work maps API to API across libraries and is evaluated on code. CapPath maps capability to API via concepts and algorithms, which is a different unit of analysis.

### Gaps
- The "IEICE 2026 systematic evaluation of LLMs in API mapping" paper was not found. Search returned only arXiv migration papers. It needs a direct IEICE Transactions lookup.
- I found no academic LLM work on CMSIS-DSP API recommendation. This absence is a search result, not proof of non-existence.
- I did not locate work on semantic types for signal-processing quantities (e.g. dimension or unit type systems for DSP). Unit-of-measure type systems could be relevant prior art and should be searched separately.
