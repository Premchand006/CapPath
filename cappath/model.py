"""C3M — the Conditional Computational Capability Model.

Entity layers (from the research spec):
    Concept (problem / computational concept)  -- REALIZES -->  Algorithm  -- IMPLEMENTED_BY -->  Api
plus typed comparative relations (EQUIVALENT_UNDER, APPROXIMATES, ALTERNATIVE_TO) and a property
vocabulary used for guards (preconditions), guarantees, known violations ("breaks") and known
omissions ("lacks": the method simply does not provide the property).

Every relation carries its conditions, what it preserves / does not preserve, limitations, evidence
and a verification status. Relations authored without independent review are status "candidate".
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Truth(str, Enum):
    """Three-valued condition state. UNRESOLVED must never be silently promoted to ESTABLISHED."""
    ESTABLISHED = "established"
    CONTRADICTED = "contradicted"
    UNRESOLVED = "unresolved"


class TraceStatus(str, Enum):
    ESTABLISHED = "established"      # every guard and hard requirement is established
    APPROXIMATE = "approximate"      # valid, but the algorithm only approximates the concept
    CONDITIONAL = "conditional"      # valid if the listed (unresolved) assumptions hold
    UNRESOLVED = "unresolved"        # a hard requirement is neither guaranteed nor violated
    CONTRADICTED = "contradicted"    # a guard or hard requirement is known to be violated
    UNCHECKED = "unchecked"          # baseline modes that do not evaluate conditions


RECOMMENDABLE = {TraceStatus.ESTABLISHED, TraceStatus.APPROXIMATE, TraceStatus.CONDITIONAL, TraceStatus.UNCHECKED}
STATUS_RANK = {TraceStatus.ESTABLISHED: 0, TraceStatus.APPROXIMATE: 1, TraceStatus.CONDITIONAL: 2,
               TraceStatus.UNCHECKED: 3, TraceStatus.UNRESOLVED: 4, TraceStatus.CONTRADICTED: 5}


class GapKind(str, Enum):
    NONE = "none"
    COVERAGE = "coverage_gap"                  # the request is outside what the atlas indexes
    CONFLICT = "requirement_conflict"          # the requirements contradict each other in principle
    IMPLEMENTATION = "implementation_gap"      # concept known, but no indexed realization satisfies all requirements
    EVIDENCE = "evidence_gap"                  # candidates exist but a hard requirement cannot be established


@dataclass(frozen=True)
class Evidence:
    id: str
    kind: str            # official_documentation | theory | source_code | test | symbol_check | curator_note
    source: str
    url: str = ""
    note: str = ""


@dataclass
class Property:
    id: str
    role: str                                   # "fact" (about input/context) | "requirement" (desired behaviour)
    description: str
    phrases_true: list[str] = field(default_factory=list)
    phrases_false: list[str] = field(default_factory=list)
    implies: list[str] = field(default_factory=list)             # p -> q (and not q -> not p)
    requires_when_true: list[str] = field(default_factory=list)  # fact true -> these become hard requirements
    substrates: list[str] | None = None         # if set: every runtime step must run on one of these
    applies_to: list[str] | None = None         # if set: phrases only count when one of these concepts is grounded


@dataclass
class SemanticType:
    id: str
    description: str
    is_a: list[str] = field(default_factory=list)


@dataclass
class Concept:
    id: str
    name: str
    domain: str
    description: str
    phrases: list[str]
    input_types: list[str]
    goal_types: list[str]
    notes: list[str] = field(default_factory=list)


@dataclass
class Algorithm:
    id: str
    name: str
    domain: str
    description: str
    requires: list[str] = field(default_factory=list)
    guarantees: list[str] = field(default_factory=list)
    breaks: list[str] = field(default_factory=list)      # actively violates the property
    lacks: list[str] = field(default_factory=list)       # does not provide the property
    cost: str = "medium"                                 # low | medium | high: rough evaluation cost, used only to break ties
    limitations: list[str] = field(default_factory=list)


@dataclass
class Api:
    id: str
    symbol: str                 # importable/linkable symbol; "" for syntax or formulas
    library: str
    language: str               # python | c | any
    substrate: str              # cpython | cortex_m | any
    signature: str
    summary: str
    consumes: list[str]
    produces: list[str]
    requires: list[str] = field(default_factory=list)
    guarantees: list[str] = field(default_factory=list)
    breaks: list[str] = field(default_factory=list)
    lacks: list[str] = field(default_factory=list)
    establishes: list[str] = field(default_factory=list)  # facts true of its *output*, seen by later steps
    helper: bool = False        # may be used as a glue step inside a pipeline
    design_time: bool = False   # runs offline (e.g. filter design); exempt from substrate rules
    doc_url: str = ""
    memory: str = "medium"      # low | medium | high (coarse, for multi-objective comparison)


@dataclass
class Relation:
    id: str
    source: str
    relation: str               # REALIZES | IMPLEMENTED_BY | EQUIVALENT_UNDER | APPROXIMATES | ALTERNATIVE_TO
    target: str
    fidelity: str | None = None             # exact | approximate | task_level  (REALIZES only)
    equivalence: str | None = None          # mathematical | behavioural | numerical | approximate | task_level
    conditions: list[str] = field(default_factory=list)
    preserved: list[str] = field(default_factory=list)
    non_preserved: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    status: str = "candidate"   # candidate | documentation_cited | symbol_verified | expert_reviewed
    note: str = ""


@dataclass
class PropertyConflict:
    id: str
    properties: list[str]
    scope: str
    evidence: list[str] = field(default_factory=list)
