# CapPath: Independent Evaluation Data, Evaluation Protocol Expectations, and Publication Venues

Research date: 2026-12-10. Verified facts carry URLs. Anything marked "(unverified, background knowledge)" comes from memory and was not checked this session. Confirm it before relying on it.

## Q1. Datasets that can be adapted into independent, held-out CapAtlasBench tasks

### Takeaway
DS-1000 is the most direct independent source: its NumPy and SciPy problems come from real Stack Overflow questions and have executable tests. That gives natural-language intents plus gold API usage you can mine from the reference solutions. Stack Exchange posts (SO scipy/numpy/signal-processing tags, DSP.SE, SciComp.SE) are the best source of realistic "requests with conditions" and of abstention cases. They are CC BY-SA and the official dump now sits behind a no-LLM-training agreement. SciCode and BigCodeBench are Apache-2.0 but their tasks are too coarse-grained to map directly to concept->algorithm->API. Use them as a secondary "pipeline" stress set. Every public benchmark carries contamination risk for the LLM baselines (M4/M5) and needs explicit checks.

### Cited Findings
- **DS-1000**: 1,000 problems, distributed as a single list. Per-library counts: NumPy 220, SciPy 106, Pandas 291, Matplotlib 155, Sklearn 115, PyTorch 68, TensorFlow 45. Licence CC-BY-SA-4.0. Fields: `prompt` (question in context), `code_context` (test_execution/test_string, includes the reference solution), and `metadata` (library info). The README admits that "a small amount of errors are to be expected." — [DS-1000 GitHub](https://github.com/xlang-ai/DS-1000)
- **SciCode**: 80 main problems split into 338 subproblems, covering 16 subdomains across 5 domains (Physics, Math, Material Science, Biology, Chemistry). Scientist-annotated gold solutions and test cases, numeric test data in HDF5, evaluation via `inspect_ai`. Licence Apache-2.0. The README does not mention contamination or a held-out split. — [SciCode GitHub](https://github.com/scicode-bench/SciCode)
- **BigCodeBench**: 1,140 tasks, with Complete (docstring) and Instruct (NL instruction) splits. BigCodeBench-Hard has 148 tasks. Licence Apache-2.0. The repo contains a `decontamination` folder but the README does not discuss it. — [BigCodeBench GitHub](https://github.com/bigcode-project/bigcodebench)
- **Gorilla APIBench**: Apache-2.0 on Hugging Face. Built from TorchHub, TensorHub and HuggingFace model cards (925 HF models after filtering). This is ML-model API selection, not scientific-computing APIs. — [APIBench HF](https://huggingface.co/datasets/gorilla-llm/APIBench); [Gorilla paper](https://arxiv.org/pdf/2305.15334)
- **Stack Exchange data dump**:
  - In 2024 Stack Exchange moved the dump behind a login and an agreement not to use it to train LLMs. Users who don't comply can lose access to future downloads. — [heise](https://heise.de/-9823083); [devclass](https://www.devclass.com/development/2024/07/30/stack-exchange-restricts-access-to-dump-of-user-contributed-data-critics-complain-this-contradicts-license/1625192)
  - Stack Exchange says contributed content stays licensed CC BY-SA 4.0. Critics argue the added terms conflict with CC BY-SA's no-additional-restrictions clause. — [Stack Overflow blog](https://stackoverflow.blog/2024/09/30/ongoing-community-data-protection/); [devclass](https://www.devclass.com/development/2024/07/30/stack-exchange-restricts-access-to-dump-of-user-contributed-data-critics-complain-this-contradicts-license/1625192)
  - The licence version depends on the post date: CC BY-SA 4.0 after 2018-05-01, 3.0 and 2.5 for earlier periods. — [HF dataset card example](https://huggingface.co/datasets/flymin/stackexchange_20260331)
  - A 2025-12-31 dump is mirrored on Academic Torrents ("various versions of CC-By-SA", per-entry licences embedded). — [Academic Torrents](https://academictorrents.com/details/0d1d597fa7809f0e85f127b5eb3088219ddbad39)
  - Terms change, so record the date and terms version you relied on. — same sources as above

### Inferences
- **Recommended extraction pipeline from DS-1000 (NumPy + SciPy = 326 problems)**:
  1. Take the NL portion of `prompt` as the intent.
  2. Parse the reference solution's AST to get the called `numpy.*` / `scipy.*` functions as gold APIs.
  3. Hand-label the concept and algorithm.
  4. Mine conditions from the problem text, e.g. "array is sorted", "signal is real-valued", "matrix is symmetric".

  CC BY-SA 4.0 means any derived task set must also be released CC BY-SA with attribution.
- **Stack Exchange (SO tags `scipy`, `numpy`, `signal-processing`; dsp.stackexchange.com; scicomp.stackexchange.com)** is the best source for:
  - (a) realistic paraphrases, which directly targets the lexical-parser weakness (concept accuracy 0.29 on paraphrase probes);
  - (b) condition-bearing requests, e.g. "my signal is non-uniformly sampled" -> Lomb-Scargle rather than FFT;
  - (c) out-of-scope questions for abstention and gap-type gold labels.

  To avoid the dump access agreement, use the Stack Exchange API or the SEDE query interface for small samples. Keep the attribution (post URL, author) per item.
- **SciCode / BigCodeBench**: their tasks are multi-step programs. Best use is a small "pipeline" subset where gold is an ordered API set. Do not make them the main benchmark.
- **Unverified, background knowledge; check each before citing**:
  - CoNaLa: about 2,879 curated SO intent/snippet pairs plus about 600k mined, CC BY-SA.
  - StaQC: about 148k Python and 120k SQL question-code pairs mined from SO, CC BY 4.0.
  - ODEX: 945 NL-code pairs (439 English), execution-based, derived from CoNaLa/MCoNaLa.
  - ClassEval: 100 class-level Python tasks. Not relevant to scientific APIs.
  - NESTFUL: nested API-call sequences for function-calling LLMs, from IBM (2024). Partly relevant to pipeline evaluation.
- **Documentation-derived relations**: the "See also" sections in NumPy/SciPy docs and the SciPy Cookbook (BSD-style licence for SciPy docs) are good for independent relation validation, i.e. checking the 126 atlas relations against docs-derived edges. They are not independent test intents, because the atlas was probably built from the same docs, so there is leakage.
- **MATLAB Answers** content is under MathWorks terms of use, not CC. Treat it as risky to redistribute; at most use it for paraphrase inspiration (unverified).
- **Contamination**:
  - DS-1000, CoNaLa, StaQC and SO posts are almost certainly in strong LLM training data. This inflates M4/M5 baselines relative to the symbolic system.
  - Mitigations: post-cutoff SO questions (e.g. posted after the LLM's knowledge cutoff), DS-1000-style perturbations, and freshly written paraphrases by people outside the project.

### Gaps
- Could not verify the licence or size of StaQC, ODEX, CoNaLa, ClassEval or NESTFUL this session.
- Could not verify the current (2026) wording of the Stack Exchange dump terms. Only 2024 reports and a 2025-12-31 dump listing were found.
- Did not verify the licence of SciPy Cookbook content or the MATLAB Answers terms.
- The DS-1000 README does not confirm that problems come from SO. That claim comes from the DS-1000 paper (background knowledge, not fetched).

## Q2. Evaluation protocol expectations (SE and AI/NLP venues)

### Takeaway
Reviewers will treat a 30-task benchmark written by the same person who built the atlas as the main weakness. The minimum credible protocol is:
- an independently sourced held-out test set (100-300 tasks) labelled by at least 2 annotators, with agreement reported;
- expert review of a sample of atlas relations;
- bootstrap CIs and paired tests (McNemar) between systems;
- strong current LLM baselines with contamination checks;
- a public artifact;
- an explicit threats-to-validity section.

### Cited Findings
- ICSE 2027 runs a dedicated Artifact Evaluation track, which signals that artifact availability and badges are expected at top SE venues. — [ICSE 2027 Artifact Evaluation](https://conf.researchr.org/track/icse-2027/icse-2027-artifact-evaluation)
- NeurIPS renamed the Datasets & Benchmarks track to the "Evaluations & Datasets" track for 2026. Its dates match the main track. — [NeurIPS 2026 E&D CFP](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets); [NeurIPS blog](https://blog.neurips.cc/2026/03/23/introducing-the-evaluations-datasets-track-at-neurips-2026/)
- MSR Data and Tool Showcase uses single-anonymous review; the main track is double-anonymous. — [MSR 2027 DTS track](https://2027.msrconf.org/track/msr-2027-data-and-tool-showcase-track)

### Inferences
These are standard community norms from background knowledge, not verified this session.
- **Inter-annotator agreement**:
  - Report Cohen's kappa for 2 annotators, or Fleiss' kappa / Krippendorff's alpha for 3 or more.
  - Common thresholds: Landis & Koch kappa 0.61-0.80 "substantial" and >0.80 "almost perfect"; Krippendorff alpha >= 0.80 reliable, 0.667-0.80 acceptable for tentative conclusions.
  - Report agreement separately for concept labels, gold APIs, conditions, and abstain/gap type. Resolve disagreements by adjudication and report the adjudication protocol.
- **Splits**:
  - Freeze a dev set (the current 30 pilot tasks and the 8 probes) for development.
  - Use a test set the atlas author never looked at during development. Ideally it is sourced (DS-1000/SO) and labelled by others, then evaluated once.
  - Pre-register or timestamp the frozen test set (e.g. a git tag or Zenodo DOI before evaluation).
- **Statistics**:
  - Small n means wide CIs. Use bootstrap 95% CIs (e.g. 10,000 resamples) on every metric.
  - Use paired McNemar tests (or exact binomial) for M3 vs M0/M4/M5 on binary metrics, with Holm correction across comparisons.
  - Report effect sizes (e.g. odds ratio, Cliff's delta for graded metrics).
  - With n=30, a 10-point accuracy difference is usually not significant. This is a key argument for growing the test set to at least 150 items.
- **LLM baselines**:
  - Reviewers in 2027 will expect at least one frontier closed model and one strong open-weights model, with prompts released, temperature fixed, and multiple seeds where nondeterministic.
  - M5 (LLM front-end + symbolic checking) is the most interesting configuration. It also directly fixes the paraphrase weakness.
- **Contamination checks**:
  - Report whether test items predate model cutoffs.
  - Include a post-cutoff subset.
  - Optionally run n-gram/membership checks or perturbed variants.
- **Metrics validity**:
  - CVR and ATC are novel metrics. Reviewers will ask for a definition, an example, and evidence that they correlate with something users care about. A small expert rating study of trace usefulness would provide that evidence.
- **User studies**: SE developer studies typically use 10-30 participants (within-subjects) for tool evaluations. 8-20 is common for exploratory or think-aloud studies; larger online surveys use 50+. For a student project, a 6-12 participant task-based study with domain users (DSP/numerics students) is plausible for a workshop or SRC paper.
- **Expert review of the atlas**:
  - Have 2-3 domain experts (e.g. faculty in DSP/numerical methods) rate a stratified sample of the 126 relations, or all of them, as correct/incorrect/conditional.
  - Report precision of relations and agreement.
- **Threats to validity**: cover internal (author-written tasks, label bias), construct (do CVR/ATC measure explainability?), external (3 libraries, 4 domains) and conclusion (small n) validity.

### Gaps
- Did not fetch venue-specific reviewer guidelines (ICSE/FSE review criteria, ACL Responsible NLP checklist, NeurIPS E&D datasheet requirements) this session. All three are known to exist (background knowledge).
- Kappa/alpha thresholds and user-study sample sizes above are background knowledge, not cited.

## Q3. Venues and deadlines (2027)

### Takeaway
Most top-tier 2027 SE main-track deadlines have already passed as of Dec 2026: ICSE 2027 (Jun 2026), FSE 2027 (Oct 2026), and MSR 2027 technical papers and DTS (Oct/Nov 2026). The remaining realistic 2027 targets are:
- ICSE 2027 workshops whose deadline is ~20 Nov 2026 (likely closed or closing);
- ICSME 2027 (26 Feb 2027);
- ASE 2027 (10 Mar 2027);
- ACL 2027 via ARR (4 Jan 2027, too soon);
- FSE 2027 workshops (suggested deadline ~11 Feb 2027);
- the ICSE 2028 cycle (expected around mid-2027);
- MSR 2028 DTS (expected around Oct/Nov 2027).

For a student prototype with a small benchmark, the best fits are a workshop paper or SRC first, then MSR DTS or ICSME/ASE with an expanded held-out benchmark.

### Cited Findings
- **ICSE 2027**: 25 Apr to 1 May 2027, Dublin.

  | Track | Deadline | Notes |
  |---|---|---|
  | Research | Abstract 23 Jun 2026, paper 30 Jun 2026 | Notification 20 Oct 2026 |
  | Demonstrations (Tool Demo and Data Showcase), NIER, SEIS | 23 Oct 2026 | |
  | SRC | 13 Nov 2026 | Notification 18 Dec 2026 |
  | Doctoral Symposium | 14 Nov 2026 | |
  | Workshop papers (general) | 13 Nov 2026 | Some workshops (AGENT, HUGS, SE4ALL, ResponsibleSE) listed 20 Nov 2026 |

  The page links ICSE 2028 but gives no dates. — [ICSE 2027 dates](https://conf.researchr.org/dates/icse-2027)
- **ICSE single cycle**: from ICSE 2027 onward the spring research deadline was dropped, leaving only the summer deadline. — [ICSE 2027 research track](https://conf.researchr.org/track/icse-2027/icse-2027-research-track)
- **MSR 2027**: 26-27 Apr 2027, Dublin, co-located with ICSE.

  | Track | Deadline |
  |---|---|
  | Technical papers | Abstract 20 Oct 2026, paper 23 Oct 2026 |
  | Data and Tool Showcase | Abstract 5 Nov 2026, paper 10 Nov 2026 (notification 5 Jan 2027) |
  | Registered Reports | Abstract 13 Nov 2026, report 20 Nov 2026; full paper to EMSE 30 Sep 2027 |
  | Industry | 18 Dec 2026 |
  | Mining Challenge | Paper 23 Dec 2026 |

  — [MSR 2027 dates](https://conf.researchr.org/dates/msr-2027); [MSR 2027 DTS](https://2027.msrconf.org/track/msr-2027-data-and-tool-showcase-track)
- **FSE 2027**: 12-16 Jul 2027, Shenzhen.
  - Research submission was 2 Oct 2026; author response 14-18 Dec 2026.
  - Industry submission 23 Jan 2027.
  - Workshop papers: suggested deadline 11 Feb 2027.

  — [FSE 2027 dates](https://conf.researchr.org/dates/fse-2027); [FSE 2027 workshops](https://conf.researchr.org/track/fse-2027/fse-2027-workshops)
- **ASE 2027**: research paper submission 10 Mar 2027; camera-ready 11 Aug 2027; conference 24-28 Oct 2027, El Paso, Texas. Other tracks are "coming soon". — [ASE 2027 dates](https://conf.researchr.org/dates/ase-2027); [ASE 2027 home](https://conf.researchr.org/home/ase-2027)
- **ICSME 2027**: 7-11 Sep 2027.
  - Research abstract 19 Feb 2027, paper 26 Feb 2027; final notification 25 May 2027.
  - Workshop and panel proposals were due 30 Jan 2027.
  - The search summary reported a 5-page IEEE limit for some track. This is likely a short-paper track, not the research track; verify on the CFP.

  — [ICSME 2027 dates](https://conf.researchr.org/dates/icsme-2027)
- **ICPC 2027**: a researchr dates page exists. Its contents were not fetched. — [ICPC 2027 dates](https://conf.researchr.org/dates/icpc-2027)
- **ACL Rolling Review cycles and conferences**:

  | ARR cycle submission | Venues fed | Commitment deadline |
  |---|---|---|
  | 3 Aug 2026 | EACL 2027 | 11 Oct 2026 |
  | 12 Oct 2026 | NAACL 2027, COLING 2027 | 23 Dec 2026 |
  | 4 Jan 2027 | ACL 2027 | 15 Mar 2027 |

  ACL 2027 is in Kyoto: main conference 20-22 Aug 2027, workshops 18-19 Aug. EMNLP 2027 is not yet listed on the ARR dates page. — [ARR dates](https://aclrollingreview.org/dates); [ACL 2027](https://2027.aclweb.org/)
- **EACL 2027**: one mailing-list CFP says "ARR deadline 3 August 2027". This conflicts with the ARR page (Aug 2026 cycle -> EACL 2027), so it may be a typo. — [ML-news](https://groups.google.com/g/ML-news/c/z3AZp_6nrac); [ARR dates](https://aclrollingreview.org/dates)
- **NeurIPS**: no 2027 dates are published yet.
  - 2026 Evaluations & Datasets track: abstract 4 May 2026, paper ~6 May 2026, same as the main track.
  - 2025 abstract deadline: 11 May 2025.
  - 2024: abstract 29 May, paper 5 Jun.

  — [NeurIPS 2026 dates](https://neurips.cc/Conferences/2026/Dates); [NeurIPS 2026 E&D CFP](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets)
- **ACM SRC format**: the ICSE 2027 SRC call page was not retrievable (404 on the guessed URL).
  - ICSE 2025 SRC: abstracts of at most 800 words and 2 pages. — [ICSE 2025 SRC](https://conf.researchr.org/track/icse-2025/icse-2025-SRC)
  - Other 2027 SRCs allow undergraduates: SIGCSE TS 2027 (2 pages all-inclusive) and Programming 2027 (800 words / 2 pages, undergraduate group projects allowed). — [SIGCSE TS 2027 SRC](https://2027.sigcse-ts.acm.org/track/sigcse-ts-2027-acm-student-research-competition); [Programming 2027 SRC](https://2027.programming-conference.org/track/programming-2027-SRC)
  - ASE also runs an SRC (2026 track page exists). — [ASE 2026 SRC](https://conf.researchr.org/track/ase-2026/ase-2026-student-research-competition)

### Inferences
- **Timeline as of 10 Dec 2026**:
  - ICSE 2027 SRC (13 Nov 2026) and ICSE 2027 workshops (13-20 Nov 2026) have passed.
  - MSR 2027 DTS (10 Nov 2026) has passed.
  - ACL 2027 ARR (4 Jan 2027) is only 3.5 weeks away, which is too soon to build an independent benchmark.
- **Realistic sequence for a final-year student**:
  1. **Feb 2027**: FSE 2027 workshop paper (suggested ~11 Feb 2027). Check LLM4Code/NL4SE-type workshops and AI-for-SE workshops at FSE. Present it as "CapPath + pilot benchmark + paraphrase failure analysis".
  2. **Feb-Mar 2027**: ICSME 2027 research (26 Feb) or ASE 2027 research (10 Mar). Only attempt these if a held-out, multi-annotator benchmark of 150+ items and an LLM-baseline comparison are done by then. ASE's 10 Mar date is more realistic.
  3. **ASE 2027 SRC** (typically mid-year, dates TBD) or **FSE 2027 SRC**. Students present a 2-page abstract and poster, which suits a final-year prototype well. Confirm eligibility for undergraduates.
  4. **Oct-Nov 2027**: MSR 2028 Data and Tool Showcase, inferred from the 2027 pattern (10 Nov 2026). This is the most natural home for CapAtlasBench plus the atlas as a released dataset/tool.
  5. **Mid-2027**: ICSE 2028 Research (single summer deadline, ~late June 2027 by the 2027 pattern) and ICSE 2028 Demonstrations/NIER (~late Oct 2027) and SRC (~mid-Nov 2027).
  6. **NeurIPS 2027 Evaluations & Datasets** (~early-mid May 2027 by pattern). This is a high bar: it expects large, well-documented datasets with datasheets and croissant metadata. It is a poor fit for a 30-150 item benchmark.
  7. **ACL/EMNLP Findings via ARR**: EMNLP 2027 would likely use the ~May 2027 ARR cycle (by the 2026 pattern: May 25 -> EMNLP 2026). The fit is weaker unless the NLP contribution (intent parsing, abstention) is central.
- **Other venues (dates not verified)**:
  - The SciPy Conference proceedings (typically CFP in Feb, conference in July) suit a scientific-Python audience.
  - JOSS has no deadline. It needs open-source software with documentation, tests, a statement of need and evidence of research use. It reviews software, not benchmark results.
  - US-RSE (typically Oct conference with spring CFP) suits research-software engineering framing.
  - NeSy 2027 and ISWC/ESWC workshops (KG/ontology angle; ESWC typically Dec deadline for a May-June conference, ISWC typically May deadline) suit neuro-symbolic/KG framing.
- **Fit ranking for the current state** (prototype, 30-task self-authored pilot, unreviewed atlas):
  1. SRC or workshop;
  2. MSR DTS or ICSE/ASE Demo track (a tool/demo paper needs a working tool and video rather than a large evaluation);
  3. ICSME/ASE research only after independent evaluation;
  4. NeurIPS E&D and ACL main are unlikely fits.

### Gaps
- The ICSE 2027 SRC call text (page limits, undergraduate eligibility) was not retrieved; verify on conf.researchr.org/home/icse-2027.
- No verified 2027 dates for: FSE 2027 SRC, ASE 2027 SRC/demo/NIER, ICPC 2027 (page exists, not fetched), NeurIPS 2027, EMNLP 2027, LLM4Code 2027, NL4SE 2027, NeSy 2027, ISWC/ESWC 2027, SciPy 2027, US-RSE 2027.
- ICSE 2028 dates are not yet published on its page.
- The ICSME 2027 "5 pages" limit is ambiguous; confirm which track it applies to.

## Q4. Priorities for a final-year student to reach a credible submission

### Takeaway
Fix independence and scale of evaluation before anything else: an externally sourced, doubly annotated held-out test set, plus expert review of the atlas relations. Then add a strong LLM front-end (M5) to address the paraphrase failure. Then run statistics and release an artifact. Target a workshop/SRC in early-mid 2027 and MSR DTS or ASE/ICSE-demo later in 2027.

### Cited Findings
- DS-1000 provides 220 NumPy and 106 SciPy problems under CC-BY-SA-4.0 with reference solutions, a ready source of independent intents and gold APIs. — [DS-1000 GitHub](https://github.com/xlang-ai/DS-1000)
- The Stack Exchange dump terms (2024 onward) restrict LLM-training use and require login. Record terms and dates if you use it. — [heise](https://heise.de/-9823083); [Stack Overflow blog](https://stackoverflow.blog/2024/09/30/ongoing-community-data-protection/)
- Artifact evaluation is a formal track at ICSE 2027. — [ICSE 2027 AE](https://conf.researchr.org/track/icse-2027/icse-2027-artifact-evaluation)
- The MSR Data and Tool Showcase is a dedicated venue for datasets and tools, with a Nov deadline (2026 instance: 10 Nov). — [MSR 2027 DTS](https://2027.msrconf.org/track/msr-2027-data-and-tool-showcase-track)

### Inferences
Ordered priority list:
1. **Freeze the current pilot as dev.** Build a held-out test set of 150-300 items:
   - ~100-150 from DS-1000 NumPy/SciPy;
   - ~50-100 from SO/DSP.SE/SciComp.SE, including post-LLM-cutoff questions;
   - ~30-50 deliberately out-of-scope or underspecified requests for abstain and gap-type evaluation.
2. **Two or more annotators who are not the atlas author** (e.g. classmates in DSP/numerics, supervised by a faculty member) label concept, algorithm, gold APIs, conditions and abstain/gap type. Report Cohen's kappa or Krippendorff's alpha per field, aiming for >= 0.7.
3. **Expert review of all 126 relations** by 2-3 domain experts. Report relation precision and agreement, and fix the atlas before the test run. Timestamp the frozen atlas.
4. **Fix the paraphrase weakness honestly.** Report the lexical parser's 0.29 concept accuracy as a finding. Evaluate M5 (LLM front-end + symbolic checking) against M4 (LLM-only) using a frontier and an open model. The core claim becomes "symbolic conditions reduce CVR and improve abstention over LLM-only, at matched concept accuracy."
5. **Statistics**: bootstrap CIs on all metrics, paired McNemar M3/M5 vs baselines, Holm correction. Include a contamination analysis (pre- vs post-cutoff subsets).
6. **Validate CVR/ATC.** A small user or expert study (6-12 participants) rating whether traces help them choose correct APIs or catch condition violations.
7. **Artifact**: public repo, Zenodo DOI, Docker/requirements, scripts that reproduce every table, data licence (CC BY-SA for SO/DS-1000-derived items), datasheet.
8. **Threats to validity**: author-built atlas, limited libraries, LLM nondeterminism, small n.
9. **Venue sequence**:
   - workshop (FSE 2027 workshops, ~Feb 2027) or an SRC with a 2-page abstract;
   - ASE 2027 research (10 Mar 2027) only if items 1-5 are done;
   - otherwise MSR 2028 DTS (~Nov 2027) or ICSE 2028 Demo/NIER (~Oct 2027).

   JOSS is an independent, low-risk outlet for the software itself once tests and docs are mature.

### Gaps
- No sources were consulted on typical acceptance rates for SRC/workshop/DTS tracks, or on whether specific SE SRCs accept undergraduates in 2027.
- Recommended test-set sizes and annotator counts are judgment calls based on community norms, not cited requirements.
