"""CP-CAT — Condition-Preserving Cross-Abstraction Tracing.

For each grounded concept:
    3-5  expand algorithms that REALIZE the concept and the APIs that implement them,
    7-10 complete a realization pipeline around the core API by *bidirectional* search over semantic
         types: a backward pass from the goal types marks which helper APIs are relevant, a forward
         pass from the available input types composes them. Types are semantic ("magnitude_spectrum"),
         not language types ("ndarray"), so a step whose output *means* something else cannot be chained.
    11-12 evaluate every guard (precondition) and every hard requirement in three-valued logic and
         classify the trace,
    15   mark Pareto-relevant alternatives instead of hiding trade-offs in one score,
    14   if nothing is recommendable, diagnose *why*: coverage gap, requirement conflict,
         implementation gap (with minimal relaxations) or evidence gap.
"""
from __future__ import annotations

import copy
from collections import deque
from dataclasses import dataclass, field
from itertools import combinations

from .atlas import Atlas
from .intent import ConceptMatch, IntentContract
from .model import RECOMMENDABLE, STATUS_RANK, Api, GapKind, Relation, TraceStatus, Truth

MAX_STEPS = 6
MAX_RELAXATION = 3
_MEM = {"low": 0, "medium": 1, "high": 2}
_FID = {"exact": 0, "task_level": 1, "approximate": 2}


@dataclass
class Step:
    api_id: str
    role: str                 # core | helper
    bridges: str              # human-readable "consumes -> produces"


@dataclass
class Check:
    prop: str
    kind: str                 # guard | requirement
    truth: Truth
    sources: list[str]
    detail: str = ""


@dataclass
class Trace:
    concept_id: str
    algorithm_id: str
    core_api: str
    steps: list[Step]
    status: TraceStatus
    checks: list[Check]
    realizes: Relation
    implements: Relation
    limitations: list[str] = field(default_factory=list)
    pareto: bool = False
    composition_found: bool = True

    @property
    def label(self) -> str:
        return f"{self.algorithm_id} via {self.core_api}"

    @property
    def api_ids(self) -> list[str]:
        return [s.api_id for s in self.steps] or [self.core_api]

    def by_truth(self, truth: Truth, kind: str | None = None) -> list[Check]:
        return [c for c in self.checks if c.truth is truth and (kind is None or c.kind == kind)]


@dataclass
class Relaxation:
    drop: tuple[str, ...]
    enables: list[str]


@dataclass
class GapReport:
    kind: GapKind
    summary: str
    blocking: list[tuple[str, list[str]]] = field(default_factory=list)
    relaxations: list[Relaxation] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)


@dataclass
class Interpretation:
    match: ConceptMatch
    traces: list[Trace]


@dataclass
class DiscoveryReport:
    contract: IntentContract
    interpretations: list[Interpretation]
    gap: GapReport
    mode: str
    expansions: int = 0

    def traces(self) -> list[Trace]:
        return [t for i in self.interpretations for t in i.traces]

    def recommended(self) -> list[Trace]:
        return [t for t in self.traces() if t.status in RECOMMENDABLE]


# ------------------------------------------------------------------------------------------- helpers

def _effective_breaks(api: Api, requirements, atlas: Atlas) -> set[str]:
    out = set(api.breaks)
    for r in requirements:
        subs = atlas.properties[r].substrates
        if subs is not None and not api.design_time and api.substrate != "any" and api.substrate not in subs:
            out.add(r)
    return out


def _language_ok(helper: Api, core: Api) -> bool:
    return helper.design_time or helper.language == "any" or helper.language == core.language


def complete_pipeline(atlas: Atlas, core: Api, available: list[str], goal: list[str], requirements,
                      facts: dict[str, bool], filter_helpers: bool, counter: list[int]) -> list[Api] | None:
    helpers = [a for a in atlas.apis.values() if a.helper and a.id != core.id and _language_ok(a, core)]
    if filter_helpers:   # constraint-aware pruning: never pick glue that is already known to violate something
        helpers = [h for h in helpers
                   if not (_effective_breaks(h, requirements, atlas) & set(requirements))
                   and not any(facts.get(g) is False for g in h.requires)]
    helpers.sort(key=lambda a: a.id)

    # Backward pass: which helpers can contribute (transitively) to the goal or to the core's inputs?
    needed = set(goal) | set(core.consumes)
    relevant: list[Api] = []
    changed = True
    while changed:
        changed = False
        for h in helpers:
            if h not in relevant and any(atlas.type_satisfies(p, n) for p in h.produces for n in needed):
                relevant.append(h)
                needed |= set(h.consumes)
                changed = True

    # Forward pass: breadth-first composition, shortest pipeline that uses the core API and reaches the goal.
    actions = sorted(relevant, key=lambda a: a.id) + [core]
    start = (frozenset(available), False)
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        (have, used_core), path = queue.popleft()
        counter[0] += 1
        if used_core and all(atlas.has_type(have, g) for g in goal):
            return path
        if len(path) >= MAX_STEPS:
            continue
        for a in actions:
            if (a is core and used_core) or a in path:
                continue
            if not all(atlas.has_type(have, c) for c in a.consumes):
                continue
            new = have | frozenset(a.produces)
            if new == have and a is not core:
                continue
            state = (new, used_core or a is core)
            if state not in seen:
                seen.add(state)
                queue.append((state, path + [a]))
    return None


def _evaluate(atlas: Atlas, contract: IntentContract, requirements, concept_id: str, realizes: Relation,
              implements: Relation, pipeline: list[Api] | None, check_conditions: bool) -> Trace:
    alg = atlas.algorithms[realizes.source]
    core = atlas.apis[implements.target]
    apis = pipeline if pipeline else [core]
    steps = [Step(a.id, "core" if a.id == core.id else "helper",
                  f"{', '.join(a.consumes) or '(design-time)'} -> {', '.join(a.produces)}") for a in apis]
    limitations = list(alg.limitations) + realizes.limitations + implements.limitations
    trace = Trace(concept_id, alg.id, core.id, steps, TraceStatus.UNCHECKED, [], realizes, implements,
                  limitations, composition_found=pipeline is not None)
    if not check_conditions:
        return trace

    facts = contract.facts
    # Guards: preconditions imposed by the relations and the algorithm (checked against the user's
    # facts) and by every step (checked against the facts *as they stand at that step*: forward
    # propagation, e.g. forming A^T A establishes a square matrix for the solver that follows).
    guards: dict[str, tuple[list[str], bool | None]] = {}

    def add_guard(prop: str, source: str, value: bool | None) -> None:
        sources, prev = guards.get(prop, ([], value))
        # keep the most pessimistic value: False beats None beats True
        worst = False if False in (prev, value) else None if None in (prev, value) else True
        guards[prop] = (sources + [source], worst)

    for prop in realizes.conditions:
        add_guard(prop, f"{realizes.id} ({alg.id} realizes {concept_id})", facts.get(prop))
    for prop in alg.requires:
        add_guard(prop, f"algorithm {alg.id}", facts.get(prop))
    for prop in implements.conditions:
        add_guard(prop, f"{implements.id} ({alg.id} implemented by {core.id})", facts.get(prop))
    local = dict(facts)
    for a in apis:
        for prop in a.requires:
            add_guard(prop, f"api {a.id}", local.get(prop))
        if a.establishes:
            local.update({p: True for p in a.establishes})
            local = atlas.close_facts(local)
    for prop, (sources, v) in guards.items():
        truth = Truth.ESTABLISHED if v is True else Truth.CONTRADICTED if v is False else Truth.UNRESOLVED
        trace.checks.append(Check(prop, "guard", truth, sources,
                                  "" if truth is not Truth.UNRESOLVED else "assumption: not stated in the request"))

    # Hard requirements: contradicted by any step that breaks them, established if guaranteed, else unresolved.
    for r in sorted(requirements):
        prop = atlas.properties[r]
        if prop.substrates is not None:
            offenders = [a.id for a in apis if r in _effective_breaks(a, [r], atlas)]
            if offenders:
                trace.checks.append(Check(r, "requirement", Truth.CONTRADICTED, offenders,
                                          f"runs outside {', '.join(prop.substrates)}"))
            else:
                trace.checks.append(Check(r, "requirement", Truth.ESTABLISHED, [a.id for a in apis],
                                          f"every runtime step runs on {', '.join(prop.substrates)}"))
            continue
        breakers = ([f"algorithm {alg.id}"] if r in alg.breaks else []) + [f"api {a.id}" for a in apis if r in a.breaks]
        guarantors = ([f"algorithm {alg.id}"] if r in alg.guarantees else []) + \
                     [f"api {a.id}" for a in apis if r in a.guarantees]
        lackers = ([f"algorithm {alg.id}"] if r in alg.lacks else []) + [f"api {a.id}" for a in apis if r in a.lacks]
        if breakers:
            trace.checks.append(Check(r, "requirement", Truth.CONTRADICTED, breakers, "violates it"))
        elif guarantors:
            trace.checks.append(Check(r, "requirement", Truth.ESTABLISHED, guarantors))
        elif lackers:
            trace.checks.append(Check(r, "requirement", Truth.CONTRADICTED, lackers, "does not provide it"))
        else:
            trace.checks.append(Check(r, "requirement", Truth.UNRESOLVED, [],
                                      "no indexed evidence that this pipeline guarantees it"))

    if pipeline is None:
        trace.status = TraceStatus.UNRESOLVED
        trace.limitations.append("no type-compatible pipeline could be composed around this API from the stated inputs")
    elif trace.by_truth(Truth.CONTRADICTED):
        trace.status = TraceStatus.CONTRADICTED
    elif trace.by_truth(Truth.UNRESOLVED, "requirement"):
        trace.status = TraceStatus.UNRESOLVED
    elif realizes.fidelity == "approximate":
        trace.status = TraceStatus.APPROXIMATE
    elif trace.by_truth(Truth.UNRESOLVED, "guard"):
        trace.status = TraceStatus.CONDITIONAL
    else:
        trace.status = TraceStatus.ESTABLISHED
    return trace


def _pareto(traces: list[Trace], atlas: Atlas) -> None:
    def vec(t: Trace):
        core_mem = _MEM[atlas.apis[t.core_api].memory]
        mem = max((_MEM[atlas.apis[s.api_id].memory] for s in t.steps if not atlas.apis[s.api_id].design_time),
                  default=core_mem)
        return (STATUS_RANK[t.status], _FID.get(t.realizes.fidelity, 1), mem,
                len(t.by_truth(Truth.UNRESOLVED)), len(t.steps))
    cands = [t for t in traces if t.status in RECOMMENDABLE]
    vecs = {id(t): vec(t) for t in cands}
    for t in cands:
        v = vecs[id(t)]
        t.pareto = not any(all(a <= b for a, b in zip(vecs[id(o)], v)) and vecs[id(o)] != v for o in cands)


def _sort_key(t: Trace, contract: IntentContract, atlas: Atlas):
    core = atlas.apis[t.core_api]
    pref = sum(1 for p in contract.preferences if p == f"prefer_language:{core.language}")
    mem = _MEM[core.memory] if "prefer_low_memory" in contract.preferences else 0
    # Specificity: an algorithm whose own preconditions are established by the user's facts exploits
    # structure the user told us about (Cholesky for an SPD matrix ranks above general LU).
    alg = atlas.algorithms[t.algorithm_id]
    specific = sum(1 for p in alg.requires + t.realizes.conditions if contract.facts.get(p) is True)
    return (STATUS_RANK[t.status], -pref, mem, len(t.by_truth(Truth.UNRESOLVED)), -specific,
            _MEM[alg.cost], len(t.steps), t.label)


# ------------------------------------------------------------------------------------------- tracing

def _trace_all(atlas: Atlas, contract: IntentContract, requirements, check_conditions: bool,
               counter: list[int]) -> list[Interpretation]:
    interps = []
    for match in contract.concepts:
        concept = atlas.concepts[match.concept_id]
        traces = []
        for realizes in atlas.realized_by.get(concept.id, []):
            for implements in atlas.implemented_by.get(realizes.source, []):
                core = atlas.apis[implements.target]
                pipeline = complete_pipeline(atlas, core, concept.input_types, concept.goal_types, requirements,
                                             contract.facts, filter_helpers=check_conditions, counter=counter)
                if pipeline is None and check_conditions:   # retry unpruned so the violation can be explained
                    pipeline = complete_pipeline(atlas, core, concept.input_types, concept.goal_types, requirements,
                                                 contract.facts, filter_helpers=False, counter=counter)
                traces.append(_evaluate(atlas, contract, requirements, concept.id, realizes, implements,
                                        pipeline, check_conditions))
        traces.sort(key=lambda t: _sort_key(t, contract, atlas))
        if check_conditions:
            _pareto(traces, atlas)
        interps.append(Interpretation(match, traces))
    return interps


def _diagnose(atlas: Atlas, contract: IntentContract, interps: list[Interpretation], counter) -> GapReport:
    reqs = contract.requirements
    if not interps:
        return GapReport(GapKind.COVERAGE,
                         "The request did not match any computational concept indexed in this atlas. This says "
                         "nothing about whether the capability exists elsewhere; it is outside current coverage.")
    traces = [t for i in interps for t in i.traces]
    if not traces:
        return GapReport(GapKind.COVERAGE, "The concept is indexed, but no algorithms or implementations are linked "
                                           "to it yet (atlas coverage gap).")

    stated = {r for r, origin in reqs.items() if not origin.startswith("implied")}

    def relax(drop: tuple[str, ...]) -> Relaxation:
        """Drop requirements consistently: also drop stated requirements that imply a dropped one
        (dropping 'causal' drops 'streaming'), and re-derive implications from what remains
        (dropping 'zero_phase' also drops the 'linear_phase' it implied)."""
        full = set(drop) | {r for r in stated if set(atlas.expand_requirements({r}, {})) & set(drop)}
        kept = {r: o for r, o in atlas.expand_requirements(stated - full, contract.facts).items() if r not in full}
        reduced = copy.copy(contract)
        reduced.requirements = kept
        again = _trace_all(atlas, reduced, kept, True, counter)
        return Relaxation(tuple(sorted(full)), [t.label for i in again for t in i.traces if t.status in RECOMMENDABLE])

    conflicts = atlas.conflicts_among(reqs)
    if conflicts:
        rels = [relax((p,)) for c in conflicts for p in c.properties]
        return GapReport(GapKind.CONFLICT,
                         "The stated requirements conflict with each other in principle, independent of any library.",
                         relaxations=rels, conflicts=[f"{' + '.join(c.properties)}: {c.scope}" for c in conflicts])

    if any(t.status in RECOMMENDABLE for t in traces):
        return GapReport(GapKind.NONE, "")

    blocking = [(t.label, [c.prop for c in t.by_truth(Truth.CONTRADICTED)] or
                 [f"{c.prop}?" for c in t.by_truth(Truth.UNRESOLVED, "requirement")]) for t in traces]
    # Smallest sets of requirements whose relaxation makes some indexed trace valid.
    relaxations: list[Relaxation] = []
    for k in range(1, min(MAX_RELAXATION, len(reqs)) + 1):
        for drop in combinations(sorted(reqs), k):
            r = relax(drop)
            if r.enables and all(set(r.drop) != set(x.drop) for x in relaxations):
                relaxations.append(r)
        if relaxations:
            break
    if any(t.composition_found and not t.by_truth(Truth.CONTRADICTED) for t in traces):
        return GapReport(GapKind.EVIDENCE,
                         "Candidates exist, but none can be shown to satisfy every hard requirement with the indexed "
                         "evidence. They are listed as unresolved, not as recommendations.", blocking=blocking,
                         relaxations=relaxations)
    return GapReport(GapKind.IMPLEMENTATION,
                     "No indexed realization satisfies all requirements together, and the atlas records no "
                     "principled conflict between them. A suitable implementation may exist outside current "
                     "coverage; this is not a proof of impossibility.", blocking=blocking, relaxations=relaxations)


def trace(atlas: Atlas, contract: IntentContract, check_conditions: bool = True, diagnose: bool = True) -> DiscoveryReport:
    """Run CP-CAT (M3). With check_conditions=False it degrades to the M2 ablation
    (intent -> concept -> algorithm -> API pipeline, no condition reasoning, no gap diagnosis)."""
    counter = [0]
    interps = _trace_all(atlas, contract, contract.requirements, check_conditions, counter)
    if check_conditions and diagnose:
        gap = _diagnose(atlas, contract, interps, counter)
    elif not interps:
        gap = GapReport(GapKind.COVERAGE, "no concept grounded")
    else:
        gap = GapReport(GapKind.NONE, "")
    return DiscoveryReport(contract, interps, gap, "M3" if check_conditions else "M2", counter[0])
