"""Expert review workflow for atlas knowledge.

    cappath review export review.csv            # one row per relation and per property claim
    (a domain expert fills in verdict = accept | reject | revise, plus notes)
    cappath review import review.csv --reviewer alice

Verdicts are stored per reviewer in atlas/reviews/reviews.json and applied every time the atlas loads:

    every reviewer accepts   -> status expert_reviewed
    every reviewer rejects   -> status rejected; the relation/claim is no longer used for reasoning
    any 'revise'             -> status needs_revision (still used, flagged)
    reviewers disagree       -> status disputed (still used, flagged; disagreement is recorded, not hidden)

Keys are content-based ("alg.welch REALIZES c.psd_estimation"), so editing or reordering atlas
files does not detach a review from what was reviewed.
"""
from __future__ import annotations

import csv
import datetime as _dt
import json
from pathlib import Path

REVIEW_FILE = "reviews/reviews.json"
VERDICTS = ("accept", "reject", "revise")
CLAIM_FIELDS = ("requires", "guarantees", "breaks", "lacks")
_CLAIM_WORDS = {"requires": "requires (precondition)", "guarantees": "guarantees", "breaks": "violates",
                "lacks": "does not provide"}


def relation_key(r) -> str:
    return f"{r.source} {r.relation} {r.target}"


def claim_key(entity_id: str, field: str, prop: str) -> str:
    return f"{entity_id} {field} {prop}"


def load_reviews(atlas_dir: Path) -> dict:
    p = Path(atlas_dir) / REVIEW_FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def status_from(verdicts: dict[str, dict]) -> str:
    kinds = {v["verdict"] for v in verdicts.values()}
    if not kinds:
        return "candidate"
    if "revise" in kinds:
        return "needs_revision"
    if kinds == {"accept"}:
        return "expert_reviewed"
    if kinds == {"reject"}:
        return "rejected"
    return "disputed"


def apply_reviews(atlas, reviews: dict) -> dict[str, str]:
    """Mutates the atlas in place. Returns {key: status} for claims (relations carry .status)."""
    for r in atlas.relations:
        v = reviews.get(relation_key(r))
        if v:
            r.status = status_from(v)
    claim_status: dict[str, str] = {}
    for table in (atlas.algorithms, atlas.apis):
        for e in table.values():
            for field in CLAIM_FIELDS:
                values = getattr(e, field)
                for prop in list(values):
                    v = reviews.get(claim_key(e.id, field, prop))
                    if not v:
                        continue
                    st = status_from(v)
                    claim_status[claim_key(e.id, field, prop)] = st
                    if st == "rejected":
                        values.remove(prop)
    return claim_status


def _rejected_claims(atlas) -> set[str]:
    """Claims present in the atlas files that reviews rejected (apply_reviews removed them from the live lists)."""
    return {k for k, st in getattr(atlas, "claim_status", {}).items() if st == "rejected"}


def _describe_relation(atlas, r) -> str:
    bits = [f"{r.source} {r.relation} {r.target}"]
    if r.fidelity:
        bits.append(f"fidelity={r.fidelity}")
    if r.equivalence:
        bits.append(f"equivalence={r.equivalence}")
    if r.conditions:
        bits.append(f"only if {', '.join(r.conditions)}")
    if r.preserved:
        bits.append(f"preserves: {'; '.join(r.preserved)}")
    if r.non_preserved:
        bits.append(f"does NOT preserve: {'; '.join(r.non_preserved)}")
    if r.limitations:
        bits.append(f"limitations: {'; '.join(r.limitations)}")
    return " | ".join(bits)


def _evidence(atlas, ids) -> str:
    out = []
    for i in ids:
        e = atlas.evidence.get(i)
        out.append(f"{i}: {e.url or e.source}" if e else i)
    return " ; ".join(out)


def export_csv(atlas, path: str | Path) -> int:
    rows = []
    for r in atlas.relations:
        rows.append({"kind": "relation", "key": relation_key(r), "statement": _describe_relation(atlas, r),
                     "evidence": _evidence(atlas, r.evidence), "current_status": r.status})
    for table, kind in ((atlas.algorithms, "algorithm"), (atlas.apis, "api")):
        for e in sorted(table.values(), key=lambda e: e.id):
            doc = _evidence(atlas, [f"doc:{e.id}"]) if f"doc:{e.id}" in atlas.evidence else ""
            for field in CLAIM_FIELDS:
                # Rejected claims are removed from the live lists but must stay reviewable, so a later
                # reviewer can still disagree (-> disputed) instead of the rejection becoming permanent.
                rejected = [k.split(" ", 2)[2] for k in _rejected_claims(atlas)
                            if k.startswith(f"{e.id} {field} ")]
                for prop in list(getattr(e, field)) + rejected:
                    key = claim_key(e.id, field, prop)
                    desc = atlas.properties[prop].description
                    rows.append({"kind": f"{kind} claim", "key": key,
                                 "statement": f"{e.id} {_CLAIM_WORDS[field]} {prop} ({desc})",
                                 "evidence": doc,
                                 "current_status": getattr(atlas, "claim_status", {}).get(key, "candidate")})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kind", "key", "statement", "evidence", "current_status",
                                          "verdict", "notes"])
        w.writeheader()
        for row in rows:
            w.writerow({**row, "verdict": "", "notes": ""})
    return len(rows)


def import_csv(atlas, atlas_dir: str | Path, path: str | Path, reviewer: str) -> tuple[int, list[str]]:
    """Record a reviewer's verdicts. Returns (rows recorded, problems)."""
    valid = {relation_key(r) for r in atlas.relations} | _rejected_claims(atlas)
    for table in (atlas.algorithms, atlas.apis):
        for e in table.values():
            valid |= {claim_key(e.id, f, p) for f in CLAIM_FIELDS for p in getattr(e, f)}
    reviews = load_reviews(Path(atlas_dir))
    problems, n = [], 0
    today = _dt.date.today().isoformat()
    with open(path, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            verdict = (row.get("verdict") or "").strip().lower()
            if not verdict:
                continue
            key = (row.get("key") or "").strip()
            if verdict not in VERDICTS:
                problems.append(f"line {i}: verdict must be one of {VERDICTS}, got '{verdict}'")
                continue
            if key not in valid:
                problems.append(f"line {i}: '{key}' is not in the current atlas (renamed or already rejected?)")
                continue
            reviews.setdefault(key, {})[reviewer] = {"verdict": verdict, "notes": (row.get("notes") or "").strip(),
                                                     "date": today}
            n += 1
    out = Path(atlas_dir) / REVIEW_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(reviews, indent=1, sort_keys=True), encoding="utf-8")
    return n, problems
