"""Load, validate and index the atlas (JSON files in the atlas/ directory)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from .model import Algorithm, Api, Concept, Evidence, Property, PropertyConflict, Relation, SemanticType

DEFAULT_ATLAS_DIR = Path(os.environ.get("CAPPATH_ATLAS", Path(__file__).resolve().parent.parent / "atlas"))


class AtlasError(ValueError):
    pass


@dataclass
class Atlas:
    properties: dict[str, Property] = field(default_factory=dict)
    types: dict[str, SemanticType] = field(default_factory=dict)
    concepts: dict[str, Concept] = field(default_factory=dict)
    algorithms: dict[str, Algorithm] = field(default_factory=dict)
    apis: dict[str, Api] = field(default_factory=dict)
    relations: list[Relation] = field(default_factory=list)
    evidence: dict[str, Evidence] = field(default_factory=dict)
    conflicts: list[PropertyConflict] = field(default_factory=list)
    claim_status: dict[str, str] = field(default_factory=dict)   # reviewed property claims -> status

    # ---- indexes (built by _index) ----
    def _index(self) -> None:
        self.realized_by: dict[str, list[Relation]] = {}
        self.implemented_by: dict[str, list[Relation]] = {}
        self.by_entity: dict[str, list[Relation]] = {}
        for r in self.relations:
            if r.status == "rejected":          # reviewed and rejected: kept for the record, never reasoned with
                self.by_entity.setdefault(r.source, []).append(r)
                continue
            if r.relation == "REALIZES":
                self.realized_by.setdefault(r.target, []).append(r)
            elif r.relation == "IMPLEMENTED_BY":
                self.implemented_by.setdefault(r.source, []).append(r)
            self.by_entity.setdefault(r.source, []).append(r)
            self.by_entity.setdefault(r.target, []).append(r)
        self._ancestors = {t: self._compute_ancestors(t) for t in self.types}

    def _compute_ancestors(self, t: str) -> set[str]:
        seen, stack = {t}, [t]
        while stack:
            for parent in self.types[stack.pop()].is_a:
                if parent not in seen:
                    seen.add(parent)
                    stack.append(parent)
        return seen

    # ---- queries ----
    def entity(self, eid: str):
        for table in (self.concepts, self.algorithms, self.apis, self.properties, self.types):
            if eid in table:
                return table[eid]
        return None

    def type_satisfies(self, have: str, need: str) -> bool:
        return need in self._ancestors.get(have, {have})

    def has_type(self, available, need: str) -> bool:
        return any(self.type_satisfies(t, need) for t in available)

    def close_facts(self, facts: dict[str, bool]) -> dict[str, bool]:
        """Propagate `implies` forwards (p -> q) and by contrapositive (not q -> not p)."""
        out = dict(facts)
        changed = True
        while changed:
            changed = False
            for p in self.properties.values():
                for q in p.implies:
                    if out.get(p.id) is True and q not in out:
                        out[q] = True
                        changed = True
                    if out.get(q) is False and p.id not in out:
                        out[p.id] = False
                        changed = True
        return out

    def expand_requirements(self, requirements: set[str], facts: dict[str, bool]) -> dict[str, str]:
        """Return {requirement: origin}. Origin explains why it is required (user / implied by X)."""
        out = {r: "stated by user" for r in requirements}
        for f, v in facts.items():
            if v and f in self.properties:
                for r in self.properties[f].requires_when_true:
                    out.setdefault(r, f"implied by fact '{f}'")
        changed = True
        while changed:
            changed = False
            for r in list(out):
                for q in self.properties[r].implies if r in self.properties else []:
                    if q not in out:
                        out[q] = f"implied by requirement '{r}'"
                        changed = True
        return out

    def conflicts_among(self, requirements) -> list[PropertyConflict]:
        req = set(requirements)
        return [c for c in self.conflicts if set(c.properties) <= req]

    def comparative_relations(self, a: str, b: str | None = None) -> list[Relation]:
        rels = [r for r in self.by_entity.get(a, [])
                if r.relation not in ("REALIZES", "IMPLEMENTED_BY") and r.status != "rejected"]
        if b is not None:
            rels = [r for r in rels if {r.source, r.target} == {a, b}]
        return rels


# --------------------------------------------------------------------------------------------- loading

def _build(cls, raw: dict, where: str):
    try:
        return cls(**raw)
    except TypeError as exc:
        raise AtlasError(f"{where}: {exc}") from None


def load_atlas(directory: str | Path = DEFAULT_ATLAS_DIR) -> Atlas:
    directory = Path(directory)
    files = sorted(directory.glob("*.json"))
    if not files:
        raise AtlasError(f"no atlas files found in {directory}")
    atlas = Atlas()
    rel_counter = 0

    def add_rel(**kw):
        nonlocal rel_counter
        rel_counter += 1
        kw.setdefault("id", f"REL-{rel_counter:04d}")
        atlas.relations.append(_build(Relation, kw, f"relation {kw['id']}"))

    seen: dict[tuple[str, str], str] = {}

    def put(table: dict, kind: str, obj, where: str):
        """Insert, refusing a second definition of the same id (it would silently replace the first)."""
        if (kind, obj.id) in seen:
            raise AtlasError(f"{where}: duplicate {kind} id '{obj.id}' (first defined in {seen[(kind, obj.id)]})")
        seen[(kind, obj.id)] = where
        table[obj.id] = obj

    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        domain = data.get("domain", "")
        for raw in data.get("evidence", []):
            put(atlas.evidence, "evidence", _build(Evidence, raw, f"{path.name} evidence"), path.name)
        for raw in data.get("properties", []):
            put(atlas.properties, "property", _build(Property, raw, f"{path.name} property {raw.get('id')}"), path.name)
        for raw in data.get("types", []):
            put(atlas.types, "type", _build(SemanticType, raw, f"{path.name} type {raw.get('id')}"), path.name)
        for raw in data.get("conflicts", []):
            atlas.conflicts.append(_build(PropertyConflict, raw, f"{path.name} conflict"))
        for raw in data.get("concepts", []):
            raw = {"domain": domain, **raw}
            put(atlas.concepts, "entity", _build(Concept, raw, f"{path.name} concept {raw.get('id')}"), path.name)
        for raw in data.get("apis", []):
            put(atlas.apis, "entity", _build(Api, raw, f"{path.name} api {raw.get('id')}"), path.name)
        for raw in data.get("algorithms", []):
            raw = {"domain": domain, **raw}
            realizes = raw.pop("realizes", [])
            impls = raw.pop("implemented_by", [])
            alg = _build(Algorithm, raw, f"{path.name} algorithm {raw.get('id')}")
            put(atlas.algorithms, "entity", alg, path.name)
            for r in realizes:
                r = dict(r)
                add_rel(source=alg.id, relation="REALIZES", target=r.pop("concept"), **r)
            for r in impls:
                r = dict(r)
                add_rel(source=alg.id, relation="IMPLEMENTED_BY", target=r.pop("api"), **r)
        for raw in data.get("relations", []):
            add_rel(**raw)

    # Every API with a documentation URL gets an official-documentation evidence record, and
    # IMPLEMENTED_BY relations without explicit evidence cite it.
    for api in atlas.apis.values():
        if api.doc_url:
            atlas.evidence.setdefault(f"doc:{api.id}", Evidence(f"doc:{api.id}", "official_documentation",
                                                                 f"{api.library} reference: {api.symbol or api.id}", api.doc_url))
    for r in atlas.relations:
        if r.relation == "IMPLEMENTED_BY" and not r.evidence and f"doc:{r.target}" in atlas.evidence:
            r.evidence.append(f"doc:{r.target}")

    errors = validate(atlas)
    if errors:
        raise AtlasError("atlas failed validation:\n  " + "\n  ".join(errors))
    from .review import apply_reviews, load_reviews
    atlas.claim_status = apply_reviews(atlas, load_reviews(directory))
    atlas._index()
    return atlas


def validate(atlas: Atlas) -> list[str]:
    errs: list[str] = []
    P, T = atlas.properties, atlas.types

    def need(kind, ids, table, where):
        for i in ids:
            if i not in table:
                errs.append(f"{where}: unknown {kind} '{i}'")

    for p in P.values():
        if p.role not in ("fact", "requirement"):
            errs.append(f"property {p.id}: role must be fact|requirement")
        need("property", p.implies + p.requires_when_true, P, f"property {p.id}")
        need("concept", p.applies_to or [], atlas.concepts, f"property {p.id}")
    for t in T.values():
        need("type", t.is_a, T, f"type {t.id}")
    for c in atlas.conflicts:
        need("property", c.properties, P, f"conflict {c.id}")
    for c in atlas.concepts.values():
        need("type", c.input_types + c.goal_types, T, f"concept {c.id}")
        if not c.phrases:
            errs.append(f"concept {c.id}: needs at least one phrase")
    for a in atlas.algorithms.values():
        need("property", a.requires + a.guarantees + a.breaks + a.lacks, P, f"algorithm {a.id}")
        if a.cost not in ("low", "medium", "high"):
            errs.append(f"algorithm {a.id}: cost must be low|medium|high")
    for a in atlas.apis.values():
        need("type", a.consumes + a.produces, T, f"api {a.id}")
        need("property", a.requires + a.guarantees + a.breaks + a.lacks + a.establishes, P, f"api {a.id}")
        if a.memory not in ("low", "medium", "high"):
            errs.append(f"api {a.id}: memory must be low|medium|high")
    entities = {**atlas.concepts, **atlas.algorithms, **atlas.apis}
    rel_ids: set[str] = set()
    for r in atlas.relations:
        if r.id in rel_ids:
            errs.append(f"{r.id}: duplicate relation id")
        rel_ids.add(r.id)
        for end in (r.source, r.target):
            if end not in entities:
                errs.append(f"{r.id} ({r.relation}): unknown entity '{end}'")
        need("property", r.conditions, P, r.id)
        need("evidence", r.evidence, atlas.evidence, r.id)
        if r.relation == "REALIZES" and r.fidelity not in ("exact", "approximate", "task_level"):
            errs.append(f"{r.id}: REALIZES needs fidelity exact|approximate|task_level")
    return errs
