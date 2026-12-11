"""Baselines and a uniform output format for evaluation.

    M0  intent -> API              BM25 over API names + summaries (conventional documentation search)
    M1  intent -> concept -> API   concept grounding, then BM25 over APIs of that domain, query expanded
                                   with the concept's vocabulary (no algorithm layer, no conditions)
    M2  intent -> concept -> algorithm -> API pipeline, no condition reasoning   (CP-CAT ablation)
    M3  full CP-CAT
    M4  LLM alone over the same API catalogue                       (optional, see llm.py)
    M5  LLM proposes the intent contract, CP-CAT decides            (optional, see llm.py)
All systems see the same atlas, so differences come from the method, not from the data.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .atlas import Atlas
from .intent import parse_intent
from .model import GapKind
from .text import BM25, content_tokens
from .tracer import trace

TOP_K = 5
CONCEPT_FREE_SYSTEMS = ("M0", "M4")   # systems that never ground concepts: concept accuracy is n/a for them
SYSTEMS = ("M0", "M1", "M2", "M3")
LLM_SYSTEMS = ("M4", "M5")
ALL_SYSTEMS = SYSTEMS + LLM_SYSTEMS


@dataclass
class SystemOutput:
    system: str
    concepts: list[str] = field(default_factory=list)
    traces: list[list[str]] = field(default_factory=list)      # recommended, ranked; each a list of API ids
    cores: list[str] = field(default_factory=list)             # the core API of each recommended trace
    unresolved: list[list[str]] = field(default_factory=list)  # candidates explicitly not recommended
    gap: str = GapKind.NONE.value
    llm_rejected: list[str] = field(default_factory=list)      # M5: proposals refused by the admission policy

    @property
    def abstained(self) -> bool:
        return not self.traces

    @property
    def apis(self) -> list[str]:
        """Ranked distinct API ids across recommended traces."""
        seen: list[str] = []
        for t in self.traces:
            for a in t:
                if a not in seen:
                    seen.append(a)
        return seen


def _api_doc(atlas: Atlas, api_id: str) -> list[str]:
    a = atlas.apis[api_id]
    return content_tokens(f"{a.id.replace('.', ' ').replace('_', ' ')} {a.summary} {a.signature}")


def _bm25_rank(atlas: Atlas, query: str, candidates: list[str], k: int) -> list[str]:
    if not candidates:
        return []
    index = BM25([_api_doc(atlas, c) for c in candidates])
    scores = index.scores(content_tokens(query))
    ranked = sorted(zip(scores, candidates), key=lambda x: (-x[0], x[1]))
    return [c for s, c in ranked[:k] if s > 0]


def run_system(system: str, atlas: Atlas, text: str, facts=None, requirements=None, k: int = TOP_K) -> SystemOutput:
    if system not in ALL_SYSTEMS:
        raise ValueError(f"unknown system '{system}'; choose from {', '.join(ALL_SYSTEMS)}")
    out = SystemOutput(system)
    primary = [a.id for a in atlas.apis.values() if not a.helper]
    if system == "M0":
        out.traces = [[a] for a in _bm25_rank(atlas, text, primary, k)]
        out.cores = [t[0] for t in out.traces]
        return out

    if system == "M4":
        from .llm import m4_recommend
        recs, gap = m4_recommend(atlas, text, k=k)
        out.traces = [[a] for a in recs]
        out.cores = list(recs)
        out.gap = gap
        return out

    if system == "M5":
        from .llm import m5_contract
        contract = m5_contract(atlas, text, facts=facts, requirements=requirements)
    else:
        contract = parse_intent(text, atlas, facts=facts, requirements=requirements)
    out.concepts = [m.concept_id for m in contract.concepts]
    out.llm_rejected = list(contract.rejected)
    if system == "M1":
        if not contract.concepts:
            out.gap = GapKind.COVERAGE.value
            return out
        domains = {atlas.concepts[c].domain for c in out.concepts}
        expanded = text + " " + " ".join(" ".join(atlas.concepts[c].phrases) + " " + atlas.concepts[c].description
                                         for c in out.concepts)
        cands = [a for a in primary if _domain_of_api(atlas, a) & domains]
        out.traces = [[a] for a in _bm25_rank(atlas, expanded, cands, k)]
        out.cores = [t[0] for t in out.traces]
        return out

    report = trace(atlas, contract, check_conditions=(system in ("M3", "M5")))
    out.traces = [t.api_ids for t in report.recommended()]
    out.cores = [t.core_api for t in report.recommended()]
    out.unresolved = [t.api_ids for t in report.traces() if t not in report.recommended()]
    out.gap = report.gap.kind.value
    return out


def _domain_of_api(atlas: Atlas, api_id: str) -> set[str]:
    """Domains an API belongs to, via the algorithms that use it (M1 may use domain metadata, not the algorithm layer)."""
    return {atlas.algorithms[r.source].domain for r in atlas.relations
            if r.relation == "IMPLEMENTED_BY" and r.target == api_id}
