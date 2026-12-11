# Prior art for CapPath's reasoning mechanisms: constraint diagnosis and relaxation, contracts, three-valued conditions, semantic-type composition, and "LLM proposes, symbolic checker verifies"

Scope note: Facts with a URL were checked against search results or fetched pages in December 2026. Most were checked at the abstract or index level, not the full text. Several 2026 arXiv items were seen only in search snippets, and those findings say so. Anything without a URL is in Inferences or Gaps.

## Q1. Constraint diagnosis and relaxation (MUS/MCS, QuickXplain/FastDiag, consistency-based diagnosis, recommender repairs, query relaxation). How close is CapPath's "smallest relaxation" plus typed gap diagnosis?

### Takeaway
Very close. CapPath's "smallest requirement relaxation" is, formally, a minimal correction set (MCS), also called a minimal diagnosis, over the user's hard requirements. That idea goes back to Reiter (1987), Junker's QuickXplain "preferred relaxations" (2004), Felfernig's FastDiag and repair work (2009–2012), and minimal failing and maximal succeeding subqueries in databases (Godfrey 1997) and SPARQL (Fokou et al. 2015). None of this is novel. The only part with some room left is the *typing* of the failure, that is, the reason no answer exists, and even that has precursors.

### Cited Findings
- Reiter's 1987 *Artificial Intelligence* paper "A theory of diagnosis from first principles" founded model-based diagnosis. In it, diagnoses are minimal hitting sets of conflict sets. — [arXiv 1601.02939 (survey citing Reiter)](https://arxiv.org/pdf/1601.02939)
- MUS/MCS hitting-set duality: each MCS is a hitting set of the MUSes and vice versa, citing Reiter. — [IJCAI 2018](https://ijcai.org/proceedings/2018/188.md)
- MARCO (Liffiton and Malik, CPAIOR 2013; Liffiton et al., *Constraints* 2016) enumerates both the MUSes and the MCSes of infeasible constraint systems. Code is public, and CPMpy ships a MARCO explainer. — [CPAIOR13 PDF](https://www.iwu.edu/~mliffito/publications/cpaior13_liffiton_MARCO.pdf); [Constraints 2016 PDF](https://www.iwu.edu/~mliffito/publications/constraints_liffiton_marco.pdf); [GitHub](https://github.com/liffiton/marco); [CPMpy docs](https://cpmpy.readthedocs.io/en/latest/api/tools/explain/marco.html)
- Junker, "QUICKXPLAIN: Preferred Explanations and Relaxations for Over-Constrained Problems", AAAI-04, pp. 167–172. It defines *preferred* explanations (conflicts) and *relaxations* from user preferences between constraints, computes them generically for any CP/SAT/DL solver, and notes that there can be exponentially many conflicts and relaxations. — [mlanthology](https://mlanthology.org/aaai/2004/junker2004aaai-quickxplain); [dblp](https://dblp.uni-trier.de/rec/conf/aaai/Junker04.html)
- FastDiag (Felfernig, Schubert, Zehentner, *AI EDAM* 26(1):53–62, 2012) is a divide-and-conquer *direct* diagnosis. It finds one preferred minimal diagnosis without first computing conflict sets. Its target use case is customer requirements that are inconsistent with a configuration knowledge base. — [arXiv 2102.09005](https://arxiv.org/abs/2102.09005v1); [Cambridge](https://resolve.cambridge.org/core/journals/ai-edam/article/an-efficient-diagnosis-algorithm-for-inconsistent-constraint-sets/AD7BD6BF3F14815DB88CFF87B4263FAA). Follow-ups include FastDiagP, a parallel version (2023) — [arXiv 2305.06951](https://ar5iv.labs.arxiv.org/html/2305.06951) — and FlexDiag, an anytime version (*JIIS* 2017/18) — [Springer](https://link.springer.com/article/10.1007%2Fs10844-017-0492-1)
- Felfernig et al., "Plausible Repairs for Inconsistent Requirements" (IJCAI 2009), notes that diagnoses and succeeding subqueries "indicate potential areas for changes but do not propose concrete repair actions". It then generates personalized *repair actions* in constraint-based recommenders using model-based diagnosis. — [IJCAI 2009](https://ijcai.org/proceedings/2009/136)
- PersDiag (Felfernig and Schubert 2011) runs a best-first search for diagnoses acceptable to the user. It argues that minimal-cardinality diagnoses are not necessarily the most useful explanations, and that computing all diagnoses is often infeasible at interactive speeds. — [TU Graz PDF](https://ase.ist.tugraz.at/wp-content/uploads/sites/34/2023/05/2011-Felfernig-Personalized-diagnoses-for-inconsistent-user-requirements.pdf); [IJCAI 2013 "Personalized Diagnosis for Over-Constrained Problems"](https://ijcai.org/proceedings/2013/294)
- Databases: Godfrey, "Minimization in Cooperative Response to Failing Database Queries" (*IJCIS* 6(2):95–149, 1997). It defines minimal failing subqueries (MFS), notes they are not unique, and defines maximal succeeding subqueries (XSS) to help users recast queries. — [UMD DRUM](https://drum.lib.umd.edu/handle/1903/663). The cooperative-answering lineage goes back to "How Not to Say 'NIL'" (IJCAI 1979). — [IJCAI 1979](https://ijcai.org/proceedings/1979/94)
- SPARQL/RDF: Fokou, Jean, Hadjali, Baron (ESWC 2015; *KAIS* 2016) compute MFSs and XSSs of failing RDF queries with lattice-based and matrix-based algorithms. The XSSs are the relaxed queries that succeed. A cited study found that about 10% of DBpedia queries (May–July 2010) returned empty results. Extensions cover uncertain KBs (αMFS, DEXA 2017) and a survey of relaxation under RDF reification. — [KAIS 2016](https://link.springer.com/10.1007/s10115-016-0941-0); [LIAS PDF](https://www.lias-lab.fr/publications/21368/KAIS2015.pdf); [HAL](https://hal.archives-ouvertes.fr/hal-02354048); [DEXA 2017](https://www.lias-lab.fr/publications/27034/DEXA_SHORT_2017.pdf); [SWJ survey](https://semantic-web-journal.net/node/3410)
- 2025–2026 LLM plus infeasibility diagnosis:
  - OptiChat (Chen et al., 2025) uses an LLM to explain infeasible optimization models in natural language. It calls solvers to find the IIS (irreducible infeasible subsystem), modify parameters, and add slack variables. Seen in snippets only. — [ResearchGate](https://www.researchgate.net/publication/373364199_Diagnosing_Infeasible_Optimization_Problems_Using_Large_Language_Models)
  - MOID (arXiv 2508.03406) combines LLM agents with multi-objective optimization to offer a *set* of actionable suggestions for infeasible routing problems. This is close to CapPath's Pareto-relevant relaxations. — [arXiv 2508.03406](https://arxiv.org/html/2508.03406)
  - Sarkar, "From Errors to Proofs: Minimal-Core-Guided Repair for Neuro-Symbolic Constraint Solving" (arXiv 2608.14771, Aug 2026). An LLM translates a problem into ASP, and the minimal unsatisfiable core is fed back instead of a bare error. This reportedly cut a weaker model's fabrication of solutions to infeasible problems from 79% to 7%. — [arXiv 2608.14771](https://arxiv.org/abs/2608.14771) (abstract page fetched)
  - arXiv 2610.31119 (2026) passes the constraints in an explanation to an LLM, which writes contrastive explanations for optimisation applications. Seen in snippets only. — [arXiv 2610.31119](https://arxiv.org/pdf/2610.31119)

### Inferences
- **Mapping.** CapPath's hard constraints form the requirement set C, and the atlas, with its conditions and pipelines, forms the background knowledge base B. "No pipeline satisfies C" means C ∪ B is inconsistent. Each "smallest relaxation", such as drop "causal" or drop "zero phase", is a minimal diagnosis/MCS of C with respect to B. Listing several relaxations is MCS enumeration. Pareto-relevant alternatives correspond to set-inclusion-minimal relaxations, which is exactly what MCS enumeration returns. CapPath should use this vocabulary and cite Reiter, Junker, Felfernig, and Liffiton. Claiming "smallest relaxation" as a contribution will be rejected.
- **The causal plus zero-phase example** is a two-element MUS, {causal, zero_phase}, arising from domain knowledge (a domain axiom). Its two MCSes are {causal} and {zero_phase}. It is a textbook MUS/MCS case, and its value is pedagogical, not methodological.
- **Felfernig's 2009 critique** ("diagnoses point to areas, not concrete repairs") is answered in CapPath by pairing each relaxation with a concrete *witness pipeline*, for example drop causal → `sosfiltfilt`. Felfernig's repair actions already do something similar: they compute concrete repair values consistent with the KB. So "relaxation plus witness" is incremental at best.
- **Where typed gap diagnosis differs, modestly.** Classic MCS/MFS output says *which* requirements to drop. It does not classify *why* no solution exists. CapPath distinguishes four reasons:
  - **(a) Requirement conflict.** The MUS involves only requirements plus domain axioms, so it holds for any catalogue.
  - **(b) Missing implementation.** The requirements are jointly consistent with the domain theory, but no catalogued API realises them. This is a catalogue gap.
  - **(c) Evidence gap.** A candidate exists, but some conditions are only "unresolved".
  - **(d) Out of scope.**

  One natural formalisation: compute MUSes against the domain theory alone (giving a), then against domain theory plus catalogue (giving b), and treat unknown-valued conditions separately (giving c). This is a defensible, small twist. Close analogues exist, however:
  - Felfernig's separation between diagnosing *user requirements* and diagnosing (debugging) the *knowledge base* itself.
  - Cooperative answering's "false presupposition" detection, attributed to Kaplan in the 1979 "NIL" lineage. That attribution is from memory and was not verified.
  - The DB distinction between a query failing because the *data* is absent and one failing because it is *inconsistent with the schema or integrity constraints*.

### Gaps
- I did not verify whether any configuration or recommender paper explicitly *types* failures into "requirement-inherent conflict vs. catalogue gap vs. missing evidence". A targeted search of Felfernig's *Knowledge-Based Configuration* book (2014) and the ConfWS workshop proceedings is needed before CapPath claims this typing is new.
- Full texts of OptiChat and arXiv 2610.31119 were not read. Their claims come from snippets.
- No sources were found on "why-not" provenance for *program/API synthesis*, which would be the closest analogue to "missing implementation". Not searched in depth.

## Q2. Requirements engineering (KAOS, i*, obstacle analysis, conflict detection) and assume-guarantee or design-by-contract. How does CapPath's requires/guarantees differ?

### Takeaway
CapPath's requires/guarantees on pipeline steps *is* assume-guarantee or Hoare-style contract reasoning, applied to a library catalogue. Contract meta-theory (Benveniste et al.) and goal-oriented requirements engineering (KAOS obstacles and conflicts) already provide the formal core. The difference is domain and granularity: contracts over scientific-library APIs with signal-processing semantics, not over system components. It is not a new reasoning principle.

### Cited Findings
- Benveniste, Caillaud, Nickovic, Passerone, Raclet, Reinkemeier, Sangiovanni-Vincentelli, Damm, Henzinger, Larsen, "Contracts for System Design", *Foundations and Trends in EDA* 12(2–3):124–400, 2018 (DOI 10.1561/1000000053). It presents a meta-theory of contracts and includes a chapter on contracts for requirements engineering. — [now publishers](https://nowpublishers.com/article/Details/EDA-053)
- The precursor is Benveniste, Caillaud, Passerone, "A Generic Model of Contracts for Embedded Systems" (INRIA RR, 2007), from the SPEEDS project. It is keyworded "assume-guarantee reasoning, contract based design". — [arXiv 0706.1456](https://www.arxiv.org/pdf/0706.1456)
- van Lamsweerde and Letier, "Handling Obstacles in Goal-Oriented Requirements Engineering", *IEEE TSE* 26(10):978–1005, 2000. An obstacle is "a precondition for non-satisfaction of [a] goal". It gives techniques to *generate* obstacles from goals and domain properties and to *generate resolutions*. The precursor is ICSE 1998. A 50th-anniversary TSE retrospective proposes an agenda for obstacle analysis of AI systems. — [TSE PDF](https://webperso.info.ucl.ac.be/%7Eavl/files/TSE-Obstacles.pdf); [ICSE'98 record](https://research.dial.uclouvain.be/entities/publication/6ae8d233-95ff-4a85-8882-84455e06df0f); [Retrospective](https://discovery.ucl.ac.uk/10204032/1/Obstacle-analysis-retrospective.pdf)
- 2026 work on contract-checked tool plans for LLM agents:
  - **Soteria** models each tool as a contract, verifies that every tool call satisfies its precondition, and treats sub-plans compositionally by their contract. — [arXiv 2611.17880](https://arxiv.org/html/2611.17880v1)
  - **ToolGate** uses Hoare-style contracts in which preconditions gate invocation and postconditions gate state updates. — [OpenReview](https://openreview.net/forum?id=BRHv9AUhhD)
  - **Agent JIT** uses pre/postcondition invariants for compile-time verification of tool sequences. — [arXiv 2605.21470](https://arxiv.org/html/2605.21470)
  - A 2026 survey covers specification, verification, and enforcement for LLM agents. — [arXiv 2608.14590](https://arxiv.org/pdf/2608.14590)

  These were seen in search snippets only.

### Inferences
- **Mapping to contracts.** CapPath "requires" is an assumption A, and "guarantees" is a guarantee G. Forward propagation through a pipeline is contract composition. "Violates" corresponds to a guarantee of a negated property. "Does-not-provide" is an explicit non-guarantee, which is useful for open-world reasoning (see Q3). The explicit *does-not-provide* annotation is a modest differentiator. Standard contracts are silent about properties outside G, while CapPath records known non-guarantees so they can be reported as "unresolved, and this step will not fix it".
- **Mapping to KAOS.** The intent contract (goal, hard and soft requirements) resembles a KAOS goal with soft goals. The requirement-conflict diagnosis corresponds to KAOS *divergence/conflict* detection, and relaxations correspond to KAOS *obstacle/conflict resolution tactics* such as goal weakening. "Drop causal" is goal weakening. Reviewers from requirements engineering will draw this link.
- **The 2026 agent-contract papers** (Soteria, ToolGate) are the closest *contemporary* neighbours for "pipelines checked by pre/postconditions". They focus on safety and state, not on scientific-semantic properties, and they do not report diagnosis or relaxation when no plan exists. Snippet-level evidence; verify before citing.

### Gaps
- I did not obtain the full text of Benveniste et al. to check whether it covers three-valued or "unknown" assumption status. Its refinement and conjunction operators may already capture "unresolved".
- i* (Yu) and Tropos were not searched. Their soft-goal "satisficing" labels (satisfied, denied, unknown, conflict) are likely relevant prior art for CapPath's status labels and Pareto soft preferences. The Giorgini et al. goal-label propagation work is a probable close match but was not verified here.

## Q3. Three-valued (Kleene) logic and open-world reasoning for unknown conditions

### Takeaway
Propagating true/false/unknown through action preconditions and effects is long established, in knowledge-state planning, three-valued STRIPS, PKS, and the Kleene strong logic itself. CapPath's established/unresolved/contradicted is a standard Kleene or knowledge-level encoding. The novelty, if any, lies only in surfacing "unresolved = assumed but not stated" to the user as an evidence gap.

### Cited Findings
- Kleene's strong three-valued logic agrees with classical logic on T and F, and the third value represents lack of information (T ∨ U = T; T ∧ U = U). — summarised in [Galois report](https://galois.com/wp-content/uploads/2023/06/10.1.1.23.1492.pdf) and related search results
- Eiter et al., the "K" planning language (knowledge-state planning). Fluents may be true, false, or unknown, and some stay unknown even after sensing. — [arXiv cs/0112006](https://arxiv.org/pdf/cs/0112006)
- "Planning with Incomplete Information" extends STRIPS add and delete lists to true, false, and unknown values. — [arXiv cs/0003049](https://arxiv.org/pdf/cs/0003049)
- Petrick and Bacchus's knowledge-based planner (PKS) plans only from what the agent *knows*, and tracks how its knowledge changes. — [NMSU course copy](https://www.cs.nmsu.edu/~tson/classes/spring04-579/petricbacchus.pdf)
- LLM claim verification against a KG with per-fact multi-valued verdicts: GROVE (IBM, CEUR-WS Vol-4348) labels facts CONFIRMED, CORRECTED, UNVERIFIABLE, or UNKNOWN against Wikidata. It flagged 22.6% of 901 claims as contradicted. — [CEUR-WS](https://ceur-ws.org/Vol-4348/paper45.pdf)
- WSMO separates *preconditions*, which constrain inputs, from *assumptions*, which are world-state conditions that must hold but are not checked on inputs. — [W3C WSMO submission](https://www.w3.org/Submission/WSMO/); [WSMO v1.0 slides](https://www.w3.org/2005/04/FSWS/Submissions/1/wsmo_v10.pdf)

### Inferences
- CapPath's "unresolved = assumed but not stated" is semantically close to WSMO's *assumption*, a condition the service relies on but cannot verify from the request. The three statuses map to Kleene T/U/F under an open-world reading. Calling this "three-valued condition propagation" as a contribution invites the reply "this is Kleene or knowledge-level planning".
- The defensible point is behavioural, not logical. CapPath refuses to treat "unknown" as "satisfied" (no closed-world default), and it turns U-valued conditions into explicit evidence gaps and questions for the user. This "absence of evidence ≠ evidence of absence" stance is standard in open-world semantic web reasoning (OWA in OWL). It is uncommon in *recommendation* UIs, but I found no source to quantify how uncommon.

### Gaps
- No source was found that combines Kleene propagation with *user-facing* evidence-gap reporting in recommendation or API selection. That is absence of evidence from a limited search, not proof of novelty.
- Open-world "absence of evidence" handling in KG completion (e.g. PCA or local-closed-world assumptions in AMIE) was not searched.

## Q4. Semantic types and condition-preserving API and service composition (APIphany, OWL-S IOPE, WSMO)

### Takeaway
This is the strongest prior art. OWL-S IOPE and WSMO capabilities (2003–2008) already composed services by matching typed inputs and outputs *and* preconditions and effects, often via AI planning. APIphany (PLDI 2022) showed that fine-grained semantic types, such as `Channel.id` vs `User.id` instead of strings, are what make API composition search work. CapPath's "amplitude spectrum ≠ correlation-lag array" is the same move as APIphany's semantic types. Its condition propagation is the same move as IOPE and WSMO-based planning.

### Cited Findings
- OWL-S service profiles model Inputs, Outputs, Preconditions, Effects (IOPE). Most matchmakers do "black-box" profile matching, and many use only inputs and outputs. DFKI's OWLS-MX and iSeM combine logical signature (IO) matching with plug-in matching on preconditions and effects. — [Klusch chapter](https://dfki.de/~klusch/i2s/part_I_chap_4.pdf); [iSeM](https://www.dfki.de/~klusch/i2s/iSeM.pdf); [OWLS-MX](https://dfki.de/~makl01/i2s/owlsmx-08-final.pdf)
- The SAM composition-oriented matcher explicitly *ignored* preconditions and effects because "their effectiveness in the matchmaking process is not quite clear". — [Brogi et al., SAM](https://pages.di.unipi.it/brogi/papers/SAM.pdf)
- Composition was framed as AI planning: OWL-S atomic processes encoded as SWRL rules with backward-search planning, state-transition-system planning, and the XPlan and SAPA planners in CASCOM. — [CASCOM ch.](https://www.dfki.de/~klusch/i2s/cascom_book_ch3-4.pdf); [arXiv 1107.1932 survey](https://arxiv.org/pdf/1107.1932)
- A WSMO capability has preconditions (on inputs), assumptions (on world state before execution), postconditions (output relative to input), and effects (world state after). WSMO-Lite collapses these into conditions and effects. — [W3C WSMO](https://www.w3.org/Submission/WSMO/); [WSMO position paper](https://www.w3.org/2005/04/FSWS/Submissions/1/wsmo_position_paper.html)
- APIphany (Guo, Cao, Tjong, Yang, Schlesinger, Polikarpova, PLDI 2022) mines semantic types, e.g. `conversations_members : Channel.id → [User.id]`, from API witnesses, then does type-directed component synthesis. It solved 29/32 tasks within 150 s, but only 4 without semantic type mining. — [arXiv 2203.16697](https://arxiv.org/abs/2203.16697v1); [PLDI'22 page](https://pldi22.sigplan.org/details/pldi-2022-pldi/25/Type-Directed-Program-Synthesis-for-RESTful-APIs)

### Inferences
- **Reviewer framing.** A reviewer from the semantic web or program synthesis will say: "This is OWL-S/WSMO IOPE composition, or APIphany semantic-type synthesis, re-applied to NumPy/SciPy." CapPath has to concede this.
- **Plausible differentiators**, none of which is a new algorithm:
  1. Domain-specific *scientific-property* conditions. Zero phase, causality, linear vs circular convolution, and normalisation conventions are mathematical properties of numerical outputs, not business-state effects. IOPE literature used generic ontologies.
  2. The precondition and effect half of IOPE was historically under-used (SAM ignored it, and most matchmakers were IO-only). CapPath curates and *uses* condition-level annotations for numeric APIs.
  3. Explicit diagnosis when composition fails. The 2000s composition planners mostly returned "no plan".
- **Biggest risk.** Positioning "semantic types plus pre/post-conditions for API pipelines" as novel.

### Gaps
- I did not find a 2000s service-composition paper that does *failure diagnosis or relaxation* when no composition exists. Searches on "service composition failure explanation" were not run, and this needs checking before claiming the combination is new.
- No prior "capability atlas" for scientific-computing libraries, such as an ontology of NumPy/SciPy semantics, was searched in this sub-task. Another researcher may cover it. It is the most important check for the domain-novelty claim.

## Q5. Neuro-symbolic "LLM proposes, symbolic checker verifies" (Logic-LM, SatLM, LINC, LLM-Modulo, KG-constrained decoding)

### Takeaway
The architecture pattern is well established and named. Kambhampati's LLM-Modulo (ICML 2024) is the canonical position. Logic-LM and LINC are the canonical "LLM as semantic parser plus symbolic solver" systems, and Graph-constrained Reasoning (GCR) constrains decoding to valid KG paths. CapPath's M5 rule ("the LLM may only add facts, requirements, or concepts with quoted evidence words; the atlas checks everything") is an instance of LLM-Modulo or Logic-LM-style parsing. The *quoted-evidence admission rule* is a small but specific design choice.

### Cited Findings
- Kambhampati et al., "Position: LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks", ICML 2024, PMLR 235:22895–22907. It argues that autoregressive LLMs cannot plan or self-verify on their own, and should be used as approximate knowledge sources and candidate generators. Candidates are vetted by external model-based critics or verifiers, giving formal guarantees where possible. — [PMLR](https://proceedings.mlr.press/v235/kambhampati24a.html); [arXiv 2402.01817](https://arxiv.org/abs/2402.01817)
- Logic-LM (Pan et al., 2023): an LLM translates to a symbolic formulation, a deterministic solver infers, and a self-refinement step uses solver error messages. It reports +39.2% over standard prompting and +18.4% over CoT. — [arXiv 2305.12295](https://arxiv.org/pdf/2305.12295)
- LINC (Olausson et al., EMNLP 2023): an LLM acts as a semantic parser to first-order logic, and deduction is offloaded to a theorem prover. StarCoder+ with LINC beats GPT-3.5 and GPT-4 with CoT on ProofWriter by 38 and 10 points. — [arXiv 2310.15164](https://arxiv.org/pdf/2310.15164)
- Graph-constrained Reasoning (Luo et al., Oct 2024; ICML 2025): a KG-Trie constrains LLM decoding so that only paths existing in the KG can be emitted. The authors self-report "zero hallucination" on KGQA. — [arXiv 2410.13080](https://arxiv.org/abs/2410.13080); [ICML 2025](https://icml.cc/virtual/2025/poster/45868). Decoding on Graphs (DoG, 2024) uses a similar topology-derived decoding constraint. — [arXiv 2410.18415](https://arxiv.org/html/2410.18415v1)
- Minimal-core-guided repair (arXiv 2608.14771, 2026): solver feedback as a minimal unsat core reduces LLM fabrication on infeasible problems (79% → 7%). — [arXiv 2608.14771](https://arxiv.org/abs/2608.14771)
- SatLM was not returned by search and is not verified here (see Gaps).

### Inferences
- **Closest to "LLM may only propose, atlas decides":**
  1. LLM-Modulo, for the architectural principle of a generate → external critic loop where the critic has authority.
  2. Logic-LM and LINC, for the LLM-as-parser into a formal spec checked by a solver. CapPath's intent contract is the formal spec.
  3. GCR and DoG, for restricting LLM outputs to identifiers that exist in a curated graph. This corresponds to CapPath's rule that LLM-proposed concepts must be atlas ids.
- **Differences from these neighbours:**
  - CapPath's LLM output is *monotone and additive only*. It can add facts and requirements but not remove or override atlas conclusions, and every addition must cite quoted spans of the user's text. This is closer to *attributed or extractive information extraction* than to Logic-LM, which lets the LLM write the whole formalization.
  - The 2026 minimal-core paper suggests a concrete risk in CapPath's favour: LLMs fabricate answers to infeasible requests. A symbolic layer that *diagnoses* infeasibility, rather than letting the LLM answer, is empirically motivated.
- **What CapPath should not claim:** that the neuro-symbolic split is novel. **What it can claim:** a specific *admission policy* (additive-only, evidence-quoted, id-grounded), together with an evaluation of how often the policy blocks unsupported LLM additions, measured with paraphrase probes.

### Gaps
- SatLM (Ye et al., NeurIPS 2023, "satisfiability-aided language models", from memory) was not verified by search.
- The search did not surface a paper with exactly the "LLM additions must carry verbatim quoted evidence from the user request" rule for *requirement elicitation*. Attribution or "cite-the-span" extraction is widespread in QA, but no specific source was retrieved for it here.
- LLM-plus-ontology requirement extraction in requirements engineering (e.g. RE'24–RE'26 LLM papers) was not searched.

## Q6. Explainable recommendation with abstention or selective prediction

### Takeaway
Not well covered by this search. Constraint-based recommender diagnosis (Felfernig, Q1) is the nearest *explainable* precedent for "no item satisfies you, here is why, here is what to relax". Formal selective prediction, or a reject option, is a separate ML literature that CapPath only loosely resembles. CapPath's abstention is logical (a proven conflict or an unresolved condition), not confidence-thresholded.

### Cited Findings
- Constraint-based recommenders return diagnoses and repair actions when user requirements are inconsistent with the product KB, rather than an empty list. — [IJCAI 2009](https://ijcai.org/proceedings/2009/136); [Felfernig and Schubert 2011](https://ase.ist.tugraz.at/wp-content/uploads/sites/34/2023/05/2011-Felfernig-Personalized-diagnoses-for-inconsistent-user-requirements.pdf)
- The cooperative-answering literature treats an empty answer as something to *explain* (MFS) and *recover from* (XSS), not just report as "NIL". — [Godfrey 1997](https://drum.lib.umd.edu/handle/1903/663); [IJCAI 1979](https://ijcai.org/proceedings/1979/94)
- MOID offers a set of multi-objective actionable suggestions for infeasible problems. — [arXiv 2508.03406](https://arxiv.org/html/2508.03406)

### Inferences
- CapPath's abstention is better framed as *cooperative answering* or *constraint-based recommender diagnosis* than as *selective prediction*. Framing it as selective prediction invites the request for coverage-risk curves, which CapPath cannot meaningfully produce.
- Pareto-relevant alternatives instead of one score match multi-criteria and critiquing-based recommenders (e.g. Pu and Chen's critiquing work, whose AAAI 2007 paper appeared in search results but was not read). — [Pu AAAI 2007 PDF](https://infoscience.epfl.ch/record/115284/files/Pu_AAAI_2007.pdf?version=1) (not read; relevance inferred)

### Gaps
- Selective classification and the reject option (e.g. Geifman and El-Yaniv 2017; Chow 1970) were not searched or verified. They are cited from memory only and should be checked before use.
- Explainable recommendation surveys (e.g. Zhang and Chen) were not retrieved.

## Q7. Synthesis: narrowest defensible novelty statement and strongest reviewer objections

### Takeaway
Each individual mechanism has strong prior art:
- MCS/diagnosis relaxation (Reiter, Junker, Felfernig, Liffiton)
- MFS/XSS empty-answer handling (Godfrey, Fokou)
- Assume-guarantee contracts (Benveniste et al.)
- KAOS obstacles and conflicts (van Lamsweerde)
- Three-valued knowledge-state propagation (Kleene, K, PKS)
- Semantic-type and IOPE composition (APIphany, OWL-S, WSMO)
- LLM-proposes / verifier-decides (LLM-Modulo, Logic-LM, LINC, GCR)

The defensible claim is an *integration plus domain plus evaluation* claim, not a mechanism claim.

### Cited Findings
- See the citations in Q1–Q6. Every component named in the takeaway has a cited precedent above.

### Inferences

**Proposed narrowest defensible novelty statement (draft):**

> "To our knowledge, CapPath is the first curated, inspectable capability atlas for scientific-computing libraries (NumPy/SciPy/CMSIS-DSP) whose API steps carry signal-processing-semantic contracts (requires/guarantees/violates/does-not-provide). It uses these contracts to (i) check multi-step pipelines under an open-world, three-valued status, and (ii) when no pipeline exists, return a typed gap diagnosis that separates catalogue-independent requirement conflicts from catalogue gaps and evidence gaps, together with minimal requirement relaxations, each paired with a witness pipeline. The underlying reasoning is standard: assume-guarantee composition, Kleene propagation, MCS-style diagnosis. Our contribution is the domain encoding, the failure typing, and an evaluation showing [X] on [benchmark]. An optional LLM front-end is restricted to additive, quote-grounded, atlas-id-grounded proposals, following the LLM-Modulo pattern."

The "first" claim depends on the domain-atlas search done by other researchers. If any scientific-API ontology with conditions exists, drop "first" and say "a".

**Strongest reviewer objections:**
1. **"This is OWL-S/WSMO IOPE composition (2004–2008) with a new ontology."** The response is domain semantics plus diagnosis on failure. It needs evidence that IOPE planners did not type failures, and that is not yet verified (see Q4 Gaps).
2. **"Smallest relaxation = minimal correction set / minimal diagnosis. Cite Junker 2004, Felfernig 2009/2012, Liffiton 2016."** It must be conceded. Use the standard terms, and ideally a standard algorithm (QuickXplain/FastDiag, or MARCO via CPMpy) instead of an ad-hoc search.
3. **"requires/guarantees is assume-guarantee contracts. Three-valued status is Kleene logic or knowledge-state planning."** Concede. The only differentiators are explicit *does-not-provide* non-guarantees and user-facing evidence gaps.
4. **"The LLM-Modulo / Logic-LM pattern is well known. What is new in M5?"** Only the additive, quote-evidenced admission policy. It needs a measurement such as paraphrase robustness or the rate of rejected unsupported additions, or reviewers will treat it as engineering.
5. **"The atlas is hand-curated, so the evaluation is circular."** The benchmark queries and the atlas's condition annotations come from the same authors. Correctness of "causal + zero phase is impossible except pure gain" is fine, but coverage and recall of the atlas are unmeasured. Expert review and external task sources (e.g. StackOverflow-style tasks, as APIphany used) are mitigations.
6. **"Typed gap diagnosis is a taxonomy, not a technique."** Answer with a formal definition: a conflict is *principled* iff a MUS exists using only requirements and domain axioms, and a gap is a *catalogue gap* iff the requirements are consistent with the domain axioms but not with the catalogue. Then show that the classification is computed, not hand-labelled.
7. **"Scale and generality."** Three libraries and a hand-built condition vocabulary may not transfer. APIphany mined types automatically from witnesses, so reviewers will ask why CapPath cannot.

### Gaps
- Whether any configuration, recommender, or service-composition paper already computes the "domain-inherent vs. catalogue" split of failures is unverified. This is the most important check for the narrow claim.
- Whether an existing ontology or KG of numerical-library semantics with conditions exists was out of this sub-task's scope.
- Benveniste et al.'s full treatment of unknown or partial assumptions was not read.
