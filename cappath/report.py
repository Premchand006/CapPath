"""Render discovery reports (stage 16-17: evidence-associated explanation traces) as text or JSON."""
from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from enum import Enum

from .atlas import Atlas
from .model import GapKind, Truth
from .tracer import DiscoveryReport, Trace

_MARK = {Truth.ESTABLISHED: "[ok]", Truth.CONTRADICTED: "[X] ", Truth.UNRESOLVED: "[?] "}


def _ev(atlas: Atlas, ids: list[str]) -> str:
    if not ids:
        return "no evidence recorded"
    parts = []
    for i in ids:
        e = atlas.evidence.get(i)
        parts.append(f"{i}" + (f" <{e.url}>" if e and e.url else ""))
    return "; ".join(parts)


def _trace_block(atlas: Atlas, t: Trace, n: int, detail: bool) -> list[str]:
    alg, core, concept = atlas.algorithms[t.algorithm_id], atlas.apis[t.core_api], atlas.concepts[t.concept_id]
    flag = "  (Pareto-relevant)" if t.pareto else ""
    out = [f"[{n}] {t.status.value.upper():<12} {alg.name}  ->  {core.id}  [{core.library}, {core.language}]{flag}"]
    if not detail:
        bad = t.by_truth(Truth.CONTRADICTED) or t.by_truth(Truth.UNRESOLVED, "requirement")
        if bad:
            why = "; ".join(f"{c.prop} {c.truth.value}" + (f" by {', '.join(c.sources)}" if c.sources else "") for c in bad)
            out.append(f"      because: {why}")
        return out
    out.append(f"    Why this algorithm: {alg.id} REALIZES {concept.id} (fidelity: {t.realizes.fidelity}; "
               f"status: {t.realizes.status}; evidence: {_ev(atlas, t.realizes.evidence)})")
    out.append(f"      {alg.description}")
    out.append(f"    Why this API: {alg.id} IMPLEMENTED_BY {core.id} (status: {t.implements.status}; "
               f"evidence: {_ev(atlas, t.implements.evidence)})")
    out.append(f"      {core.summary}")
    out.append("    Pipeline:")
    for i, s in enumerate(t.steps, 1):
        api = atlas.apis[s.api_id]
        tag = "core" if s.role == "core" else ("design-time" if api.design_time else "glue")
        out.append(f"      {i}. {api.signature}")
        out.append(f"         {s.bridges}   [{tag}]")
    out.append("    Conditions:")
    for c in sorted(t.checks, key=lambda c: (c.truth is Truth.ESTABLISHED, c.kind, c.prop)):
        src = f" <- {', '.join(c.sources)}" if c.sources else ""
        extra = f"  ({c.detail})" if c.detail else ""
        out.append(f"      {_MARK[c.truth]} {c.kind:<11} {c.prop}{src}{extra}")
    if t.limitations:
        out.append("    Limitations:")
        out.extend(f"      - {l}" for l in t.limitations)
    return out


def render_text(report: DiscoveryReport, atlas: Atlas, detail_all: bool = False, max_detail: int = 3) -> str:
    c = report.contract
    L = [f'CapPath discovery report  (mode {report.mode})', f'Request: "{c.text}"', "", "Understood as"]
    if c.concepts:
        for m in c.concepts:
            L.append(f"  Goal:        {atlas.concepts[m.concept_id].name}  (matched \"{m.phrase}\", score {m.score})")
    else:
        L.append("  Goal:        (no indexed concept matched)")
    for k, v in sorted(c.facts.items()):
        trig = c.triggers.get(k)
        L.append(f"  Fact:        {k} = {str(v).lower()}" + (f'   ("{trig}")' if trig else "   (inferred)"))
    for k, origin in sorted(c.requirements.items()):
        trig = c.triggers.get(k)
        L.append(f"  Requirement: {k}   ({origin}" + (f': "{trig}"' if trig and origin == "stated by user" else "") + ")")
    for p in sorted(c.preferences):
        L.append(f"  Preference:  {p}")
    for r in c.rejected:
        L.append(f"  Refused:     LLM proposal {r}")
    if c.ambiguous:
        L.append("  [!] The request matches concepts in different domains; each interpretation is traced separately.")

    rec = report.recommended()
    rest = [t for t in report.traces() if t not in rec]
    if rec:
        L += ["", "Recommended realization pathways"]
        for i, t in enumerate(rec, 1):
            L += [""] + _trace_block(atlas, t, i, detail_all or i <= max_detail)
    if rest:
        L += ["", "Not recommended (kept visible so you can see why)"]
        for i, t in enumerate(rest, len(rec) + 1):
            L += _trace_block(atlas, t, i, detail_all)

    g = report.gap
    if g.kind is not GapKind.NONE:
        L += ["", f"Gap diagnosis: {g.kind.value}", f"  {g.summary}"]
        for conf in g.conflicts:
            L.append(f"  Conflict: {conf}")
        for label, props in g.blocking:
            L.append(f"  Blocked:  {label}: {', '.join(props)}")
        if g.relaxations:
            L.append("  Smallest relaxations that make an indexed pathway valid:")
            for r in g.relaxations:
                L.append(f"    drop {{{', '.join(r.drop)}}} -> " + ("; ".join(r.enables) if r.enables else "still nothing"))
    L += ["", _status_note(report)]
    return "\n".join(L)


def _status_note(report: DiscoveryReport) -> str:
    """Say what review status the shown relations actually have, instead of assuming 'candidate'."""
    counts: dict[str, int] = {}
    for t in report.traces():
        for r in (t.realizes, t.implements):
            counts[r.status] = counts.get(r.status, 0) + 1
    if not counts:
        return "Note: check the cited documentation before relying on a claim."
    if set(counts) == {"expert_reviewed"}:
        return "Note: every atlas relation shown has been accepted by expert review."
    parts = ", ".join(f"{n} {st}" for st, n in sorted(counts.items()))
    return (f"Note: review status of the atlas relations shown: {parts}. 'candidate' means curated but not yet "
            "independently reviewed. Check the cited documentation before relying on a claim.")


def _plain(obj):
    if isinstance(obj, Enum):
        return obj.value
    if is_dataclass(obj):
        return {k: _plain(v) for k, v in asdict(obj).items()}
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_plain(v) for v in obj]
    return obj


def render_json(report: DiscoveryReport) -> str:
    c = report.contract
    data = {
        "mode": report.mode,
        "request": c.text,
        "contract": {"facts": c.facts, "requirements": c.requirements, "preferences": sorted(c.preferences),
                     "concepts": _plain(c.concepts), "triggers": c.triggers, "ambiguous": c.ambiguous,
                     "llm_rejected": c.rejected},
        "traces": [{"concept": t.concept_id, "algorithm": t.algorithm_id, "core_api": t.core_api,
                    "status": t.status.value, "pareto": t.pareto, "steps": _plain(t.steps),
                    "checks": _plain(t.checks), "limitations": t.limitations,
                    "realizes_relation": t.realizes.id, "implements_relation": t.implements.id}
                   for t in report.traces()],
        "gap": _plain(report.gap),
        "search_expansions": report.expansions,
    }
    return json.dumps(data, indent=2)
