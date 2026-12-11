# Prior art for CapPath: ontologies, method knowledge graphs, algorithm selection and capability-graph patents

Scope: how closely existing work already covers CapPath's C3M representation in four areas: (a) layers from concept to algorithm to implementation to API, (b) conditional equivalence between methods, (c) preconditions and guarantees on method-to-implementation links, (d) provenance and expert-review status on claims. Research date: 2026-12-10. This is technical prior-art screening, not a legal opinion. Patent legal statuses come from Google Patents, which labels them as assumptions.

## Q1. EDAM ontology and bio.tools (including the 2026 NAR update)

### Takeaway
EDAM annotates tools with abstract *operations* (functions), linked by has_input/has_output to Data, Format and Topic. It deliberately leaves the algorithm inside an operation unmodelled ("may vary between different implementations"). It has no condition-bearing relations and no equivalence between methods. bio.tools is a curated tool registry, not a method KG. It covers only part of (a), as operation -> tool, and none of (b), (c) or (d) at the claim level.

### Cited Findings
- EDAM has four main sub-ontologies: Operation, Data, Topic and Format. Identifier sits under Data. The relations it maintains are has_input/has_output (Operation->Data), has_topic, has_format/is_format_of and has_identifier, plus is_a. "has function" is reserved for tools, not EDAM concepts. Relations are defined in one direction only. — [Ison et al., EDAM, Bioinformatics 2013 (PMC3654706)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3654706/)
- Operation is defined as "A function that processes a set of inputs and results in a set of outputs". "Operation concepts denote what function a tool provides or how a piece of data was created." — [PMC3654706](https://pmc.ncbi.nlm.nih.gov/articles/PMC3654706/)
- EDAM does not model the algorithm inside an operation: "What particular computational steps are done inside an operation is defined by a particular algorithm or a workflow", which "may vary between different implementations of the same operation". It has no has_part aggregation. Computing aspects that are not specific to bioinformatics are left to SWO and WSIO. — [PMC3654706](https://pmc.ncbi.nlm.nih.gov/articles/PMC3654706/)
- The original EDAM publication reports more than 2,200 concepts. This figure is outdated. — [PMC3654706](https://pmc.ncbi.nlm.nih.gov/articles/PMC3654706/)
- 2026 NAR paper "bio.tools: an expanded web service for research software in the life sciences" (DOI 10.1093/nar/gkag420). It reports almost 33,000 annotated tools, machine-assisted scoring to prioritise curator review, and a consolidated standards stack. Tools are annotated with EDAM topics, operations, data types and formats, plus other controlled vocabularies. — [Masaryk University publication record](https://www.muni.cz/en/research/publications/2580938)

### Inferences
- EDAM/bio.tools support "find a tool that performs operation X on data Y in format Z". That is the closest analogue to CapPath's concept -> API step, but it skips the algorithm layer. Two tools annotated with the same operation are implicitly interchangeable with no stated conditions. CapPath's explicit algorithm layer and its EQUIVALENT_UNDER relation therefore go beyond EDAM.
- The 2026 bio.tools work uses machine-assisted scoring to triage curator review. This resembles CapPath's candidate -> expert_reviewed workflow, but it applies to whole tool records, not to individual typed relations with conditions. I have not verified the details beyond the abstract.

### Gaps
- I could not retrieve the current EDAM release number or concept count. The edamontology.org pages returned only navigation. I also could not retrieve the full text of the 2026 bio.tools NAR paper, so whether "machine-assisted scoring" assigns per-annotation status is unconfirmed.

## Q2. Algorithm and method knowledge graphs (MaRDI/MathAlgoDB, ORKG, Papers with Code, OntoDM/DMOP/Exposé/ML Schema/MEX, SWO, CSO, Wikidata, OntoMathPRO)

### Takeaway
**MaRDI's MathAlgoDB is the closest prior art found.** It has an algorithm layer (Algorithm, Algorithmic Problem/Task, Software, Benchmark, Publication) with solves and implemented-by relations. It has condition-bearing relations `requires`, `recommends` and `precludes` between algorithmic tasks and mathematical properties. Its canonical example is "Conjugate Gradient requires a symmetric positive definite matrix", which is nearly CapPath's own LU/Cholesky SPD example. It also links to publications (invented in, studied in, surveyed in) and has community review. It has **no formal equivalence notion, no guarantees, no 3-valued condition status, and no per-claim review status** in what I could verify. The ML-schema family (OntoDM, DMOP, Exposé, ML-Schema) already separates algorithm (specification) from implementation from run. DMOP models algorithm assumptions.

### Cited Findings
**MaRDI MathAlgoDB (formerly "AlgoData")**
- Schembera et al., "Towards a Knowledge Graph for Models and Algorithms in Applied Mathematics", arXiv:2408.10003 (v2 26 Feb 2025). Classes: Algorithm, Algorithmic Problem, Algorithmic Task, Software, Benchmark, Publication. A bridge class, Computational Task, links model-side tasks to algorithmic tasks. — [arXiv 2408.10003v2](https://arxiv.org/html/2408.10003v2)
- Named relations: solves / is solved by (algorithm -> problem); implements / is implemented by (algorithm -> software); tests / is tested by (benchmark -> algorithm); instantiates; "equivalent to" (Computational Task <-> Algorithmic Task, which the text describes as "complementary" rather than a formal equivalence); used in, documented in, invented in, surveyed in, studied in (-> Publication). — [arXiv 2408.10003v2](https://arxiv.org/html/2408.10003v2)
- Condition qualifiers between Algorithmic Tasks and Mathematical Formulations or properties:
  - `requires` means all listed properties are required. Example: CG requires a symmetric positive definite matrix.
  - `recommends` means the algorithm is preferred when the property holds.
  - `precludes` means the algorithm cannot be used if the property is present. Example: Forward Euler precludes stiffness.
  - Property sets are community-defined. The paper says recommendations do not guarantee suitability because of runtime or precision.
  — [arXiv 2408.10003v2](https://arxiv.org/html/2408.10003v2)
- The paper has no formal equivalence between algorithms and no formalized guarantees. Curation is manual, and the paper lists manual ingest as a limitation. — [arXiv 2408.10003v2](https://arxiv.org/html/2408.10003v2)
- MathAlgoDB links algorithms to problems, software, benchmarks and publications. It aims to cover classical numerical methods through AI-based solvers. AlgoData was renamed MathAlgoDB. MathModDB and MathAlgoDB are subgraphs of the MaRDI KG. Data can be contributed via the MaRDMO plugin for RDMO. — [MaRDI portal service page](https://portal.mardi4nfdi.de/wiki/Service:6534228); [MathAlgoDB item Q6830558](https://portal.mardi4nfdi.de/wiki/Item:Q6830558); [MaRDMO paper arXiv 2609.11931](https://arxiv.org/pdf/2609.11931); [MathModDB arXiv 2606.27933](https://arxiv.org/pdf/2606.27933)
- Review process: users suggest a topic with a key reference, the team builds a starter graph, and the community reviews, corrects and extends it. This is a process at the level of whole topics. The page names no per-statement review status. — [MaRDI portal service page](https://portal.mardi4nfdi.de/wiki/Service:6534228)

**ML-Schema family**
- ML-Schema (Publio et al., 2018) aligns OntoDM-core, DMOP, Exposé and MEX. Its core terms include Task, Algorithm, Implementation, Run, Model and EvaluationProcedure. OntoDM-core has three layers: specification (tasks, algorithms), implementation (parameters, implementations) and application (process/execution). DMOP describes algorithms' "underlying assumptions, cost functions, and optimization strategies". MEX reuses PROV-O for provenance. ML-Schema maps "Implementation" to DMOP's "DM-Operator" and Exposé's "Algorithm implementation". The mapping table is a vocabulary alignment, not equivalence between methods. — [ML-Schema arXiv 1807.05351](https://arxiv.org/html/1807.05351)
- DMOP was built for meta-mining (meta-learning over whole DM processes). Exposé describes ML experiments and is built on OntoDM. — [ML-Schema arXiv 1807.05351](https://arxiv.org/pdf/1807.05351); [Keet et al., JWS 2015 (DMOP)](https://ricerca.uniba.it/retrieve/dd9e0c6c-8d5c-1e9c-e053-3a05fe0a45ef/pre%20print%20-%20DOI%20%20KeetEtAl-JWS2015-DataMiningOptOntologuy.pdf)

**Papers with Code**
- Meta retired Papers with Code on 24 July 2025, with an HTTP 302 redirect to Hugging Face Trending Papers. The historical dataset, including the methods taxonomy, remains on GitHub and Hugging Face. Secondary sources say the successor lacks the full task/SOTA structure. These sources are secondary, so treat the details with caution. — [Codesota shutdown record](https://www.codesota.com/papers-with-code/shutdown); [hyper.ai](https://hyper.ai/en/news/42900)

**ORKG**
- ORKG represents papers as structured contributions and "Comparisons", with versioning and provenance tracking in its architecture. A 2025 paper (John, Auer, Karras) proposes quality metrics for Comparisons and finds recurring issues such as empty cells. — [ORKG arXiv 1901.10816](https://arxiv.org/pdf/1901.10816); [CEUR Vol-4322 paper 9](https://ceur-ws.org/Vol-4322/paper_9.pdf)

### Inferences
- **Overlap by CapPath area:**
  - (a) Layering: MathAlgoDB covers problem/task -> algorithm -> software. ML-Schema/OntoDM covers algorithm specification -> implementation -> run. Neither goes down to individual **API functions in a library** (e.g. `scipy.linalg.cho_solve`) with signatures and pipelines. MathAlgoDB's "Software" is package-level as far as I could see. CapPath's API granularity and pipeline tracing look differentiating, but the layering idea is not novel by itself.
  - (b) Conditional equivalence: not found in MathAlgoDB, ML-Schema or EDAM. MathAlgoDB's "equivalent to" links a computational task to an algorithmic task, so it is not equivalence between algorithms. This remains CapPath's most defensible contribution. However, it can be partly derived in MathAlgoDB: two algorithms that solve the same problem with different `requires` sets imply a conditional-substitutability relation, so reviewers may see EQUIVALENT_UNDER as a reification of that pattern.
  - (c) Preconditions: MathAlgoDB's requires/precludes is directly analogous to CapPath's requires/violates. MathAlgoDB has "recommends", which CapPath lacks. CapPath's guarantees and does-not-provide have no counterpart there, and the paper explicitly disclaims guarantees. MathAlgoDB attaches conditions to algorithmic tasks, not to algorithm -> implementation links. Whether a specific implementation adds or drops preconditions is therefore not modelled. CapPath attaching conditions to IMPLEMENTED_BY edges looks like a real difference. Confirm this against the live MathAlgoDB schema.
  - (d) Provenance and review: MathAlgoDB and ORKG both have publication provenance or versioning, plus community curation. Neither shows a per-edge candidate/expert_reviewed/disputed/rejected status in what I read. Wikidata-style statement ranks and references, on which MaRDI is built (Wikibase), are a related mechanism. That last point is an inference about Wikibase, not something verified for MathAlgoDB.
- CapPath should cite MathAlgoDB/MaRDI prominently and position itself against it. Not doing so would be a credibility risk, because the SPD/CG example is almost identical.

### Gaps
- I could not see the live MathAlgoDB schema (mathalgodb.mardi4nfdi.de), the current counts of algorithms and software, or whether it uses Wikibase qualifiers or ranks for review status. The MaRDMO 2026 paper PDF exceeded fetch limits.
- Not investigated this session for lack of budget: SWO (Software Ontology), Computer Science Ontology (CSO), Wikidata algorithm items/properties, OntoMathPRO, and DLMF-related numerical-method ontologies. From background knowledge (unverified here), none is known to model conditional equivalence or per-edge preconditions, but this needs confirmation.
- I did not find any primary publication describing Papers with Code's methods taxonomy schema, such as whether method-to-method relations existed.

## Q3. Automated algorithm selection (SATzilla, AutoFolio, ASlib) and LLM-based algorithm selection

### Takeaway
Algorithm selection picks, per problem instance, the best-performing algorithm from a portfolio using instance features and performance data. LLM-based variants (2024–2025) do the same or generate algorithms. Both optimise for performance over a fixed portfolio. Neither builds explainable, condition-annotated capability maps or gap diagnoses, which differs from CapPath's goal of discovery and explanation.

### Cited Findings
- A 2025 survey on LLMs for evolutionary optimisation separates "high-level LLMs for algorithm selection and generation" (examples: AS-LLM, InstSpecHH) from classical portfolio-based selection. It also notes systems that select mathematical solvers inside modelling workflows. — [arXiv 2509.08269](https://arxiv.org/html/2509.08269v4)
- A survey of LLMs for algorithm design gives a taxonomy of LLM roles: as optimizer, predictor, extractor and designer. — [arXiv 2410.14716](https://arxiv.org/html/2410.14716v5)

### Inferences
- Differences from CapPath:
  - Algorithm selection assumes the candidate set and the problem class are fixed and known. It learns empirical performance models.
  - CapPath maps a natural-language need to concepts, algorithms and APIs. It reasons symbolically about whether conditions hold, and it reports why no path exists (conflict, missing implementation, evidence gap, out of scope).
  - The two are complementary. Selection could rank among the paths CapPath admits.
- MathAlgoDB's "recommends" sits between the two: a symbolic hint at preference.

### Gaps
- I did not retrieve primary sources this session for SATzilla, AutoFolio or ASlib, which are well-established background. Cite their original papers directly if they are needed. I did not check for 2026 LLM algorithm-selection work specific to numerical linear algebra.

## Q4. Work on "conditional equivalence" or "equivalent under assumptions" between algorithms in a KG or ontology

### Takeaway
I found no KG or ontology that represents equivalence between algorithms or numerical methods that holds only under stated conditions. Related ideas exist: OWL equivalence is unconditional; context-dependent KG matching exists; MathAlgoDB has requires/precludes.

### Cited Findings
- A targeted search returned only general ontology-equivalence material: OWL equivalence as necessary-and-sufficient conditions, weaker SKOS mappings, and a 2025 paper that defines context as "the conditions under which data are valid" for KG matching. — [arXiv 2507.22914](https://arxiv.org/html/2507.22914v1); [Knowledge Graphs survey, arXiv 2003.02320](https://arxiv.org/pdf/2003.02320)
- MathAlgoDB has no formal notion of equivalence between algorithms. — [arXiv 2408.10003v2](https://arxiv.org/html/2408.10003v2)

### Inferences
- Conditional equivalence (EQUIVALENT_UNDER with conditions) appears unclaimed in the method-KG literature I reviewed. This is a negative result from a limited search, not proof of absence. Program-equivalence and compiler-rewrite literature (rewrite rules with side conditions, e.g. in BLAS/linear-algebra compilers such as Linnea) is an adjacent area I did not cover, and it may be cited against the claim.

### Gaps
- Not searched: the linear-algebra compiler literature (Linnea, FLAME/FLAME derivations, which encode algorithm variants under matrix-property assumptions); term-rewriting and e-graph systems with conditional rewrites; Wikidata properties such as "said to be the same as" with qualifiers.

## Q5. Patents (US20240054034A1, US20160026710A1, WO2025117845A1, CN122363691A)

### Takeaway
None of the four patents claims a multi-layer scientific-method KG with conditional equivalence or per-relation review status. The Microsoft and IBM filings cover semantic or ontology-based discovery of functions/APIs under constraints. The Pythius WO filing covers LLM-driven API discovery and orchestration. The Chinese patent, now granted, is closest in mechanism: capability graph, pre/post-states, evidence credibility, diagnosis and repair. Its domain is agent tool-wrapping of heterogeneous software, not scientific algorithm semantics.

### Cited Findings
- **US20240054034A1 (Microsoft):** "Capability proxy for semantic function discovery and provisioning of application-requested capabilities".
  - Inventors Haishi Bai and Boris Markus Scholl. Priority 2022-08-15, filed 2022-12-27, published 2024-02-15.
  - Status per Google Patents: **Pending** (an assumption, not a legal conclusion). No grant was found.
  - Claim 1: a capability proxy receives a semantic description of a requested function capability and determines an execution constraint. It queries a function registry, selects a function whose execution characteristic satisfies the constraint, executes it and returns the output.
  - "Execution constraints" are queryable function or provider characteristics (local vs cloud, latency, cost, power, accuracy, vendor). If no candidate meets every constraint, the proxy may pick the one that satisfies the most.
  — [Google Patents](https://patents.google.com/patent/US20240054034A1/en)
- **US20160026710A1 (IBM):** "Using ontology to discover API requirements". Granted as **US9836534B2** on 2017-12-05.
  - Inventors Laredo, Rajagopal and Vukovic. Filed 2014-07-25.
  - Status: **Expired – Fee Related**, per Google Patents.
  - Claim 1: generate a search statement for an API service capability, build a data structure of characteristic nodes organised by API service ontologies, then search it and match against the ontological data.
  - Matching is lexical or thesaurus-based (e.g. "salary" ~ "payroll"). There is no formal precondition model and no formal equivalence.
  — [Google Patents](https://patents.google.com/patent/US20160026710A1/en)
- **WO2025117845A1 (Pythius Labs LLC):** "AI-based API and content discovery, understanding and interaction orchestration platform".
  - Priority 2023-11-29, filed 2024-11-27, published 2025-06-05.
  - Status: "Ceased" for the PCT, per Google Patents. A related US application, 19/692,957, is listed.
  - The description covers grouping APIs into "capabilities", compiling multi-step "recipes" of tasks with dependencies, inferring required parameters and authentication, and confidence scores plus provenance of ingested documentation (URL and eTag).
  - I could not read the claims because the page was truncated.
  — [Google Patents](https://patents.google.com/patent/WO2025117845A1/en)
- **CN122363691A (Tianjin Zhilin Tianhe Technology Co., Ltd.):** "面向异构软件的智能体可调用工具构建方法及存储介质" (method for building agent-callable tools for heterogeneous software).
  - Filed 2026-06-10, published 2026-07-10. **Granted as CN122363691B, published 2026-09-18.** Status: active, per Google Patents.
  - Claim 1: acquire software description information (source, interface docs, logs, GUI trees). Identify atomic capabilities and build a software capability graph. Generate a callable tool contract. Score candidate adapters and select one with a fallback chain. Execute on an agent's request. Claim 10 is a storage medium.
  - The graph links capabilities to parameters, pre-states, post-states, adapters and check rules. Capabilities are weighted by multi-source evidence credibility, low-credibility ones are pruned, and near-duplicates are merged.
  - After execution, the system compares the collected evidence with the contract's expected evidence to score success. Failures are diagnosed by type (parameter, state, locating, authority, version drift) and the graph is repaired.
  — [Google Patents](https://patents.google.com/patent/CN122363691A/en)

### Inferences
- **US20240054034A1:** overlaps with CapPath's "natural-language request -> select implementation satisfying constraints". Its constraints are non-functional (QoS, cost, location), not mathematical preconditions or guarantees. It has no algorithm layer, no equivalence and no review status. Moderate conceptual overlap, low representational overlap.
- **US9836534B2:** ontology-based API capability discovery is old (2014) and the patent has expired. It is useful to cite as background showing that "ontology for API capability discovery" is not new.
- **WO2025117845A1:** LLM-driven API capability discovery with confidence scores. Overlap is in the NL -> capability -> API mapping and the confidence/provenance idea. There is no scientific-method semantics. Its claims were not verified.
- **CN122363691B** is mechanistically the closest patent:
  - pre/post-states correspond to CapPath's requires and guarantees;
  - evidence credibility weighting corresponds to evidence/provenance;
  - failure-type diagnosis corresponds to gap diagnosis;
  - merging of near-identical capabilities is a crude, unconditional equivalence.
  It differs in domain (GUI/legacy software tool-wrapping), in having no concept or algorithm layers, in having no conditional equivalence, and in using automatic credibility thresholds rather than an expert-review state machine. Its 2026 dates make it contemporaneous prior art. CapPath publications should acknowledge it if they claim generic "capability graph with preconditions and evidence".
- Across all four: no patent found claims (b) conditional equivalence between algorithms or (d) a per-relation expert-review lifecycle.

### Gaps
- I did not read the full claim sets: Microsoft's dependent claims, the WO claims, and the CN text beyond about 100k characters. I did not check prosecution history on USPTO Patent Center or Espacenet. "Pending" and "Ceased" statuses come from Google Patents only.
- I did not run a broader patent search (e.g. "conditional equivalence algorithm knowledge graph", "numerical library recommendation ontology"). Other relevant filings may exist.
