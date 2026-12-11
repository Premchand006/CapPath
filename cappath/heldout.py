"""Independent held-out test set: inter-annotator agreement, adjudication and finalisation.

    cappath heldout agree A.csv B.csv [--adjudicate adjudication.csv]
    cappath heldout finalize adjudication.csv [--out bench/heldout/test.jsonl]

A.csv and B.csv are copies of bench/heldout/annotation_sheet.csv, each filled in alone by one annotator who did
not build the atlas. `agree` reports agreement per label field. It also writes an adjudication sheet: fields where
both agree are pre-filled, and the rest are left blank with both answers shown. `finalize` turns the adjudicated
sheet into benchmark tasks and refuses unknown atlas ids, so a typo cannot quietly change a score.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .atlas import Atlas
from .model import GapKind

EXPECTED = ("realizable",) + tuple(g.value for g in GapKind if g is not GapKind.NONE)
SET_FIELDS = ("gold_concepts", "acceptable_apis", "negative_apis", "requirements", "facts")
CATEGORICAL = ("usable", "expected")
ANNOTATION = "independent_double_annotated"


def _split(v: str) -> frozenset[str]:
    return frozenset(x.strip() for x in (v or "").replace(",", ";").split(";") if x.strip())


def _norm(field: str, v: str):
    v = (v or "").strip()
    if field in SET_FIELDS:
        return _split(v.lower() if field == "facts" else v)
    return v.lower()


def read_sheet(path: str | Path) -> dict[str, dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["item_id"].strip(): r for r in csv.DictReader(f) if (r.get("item_id") or "").strip()}


def cohen_kappa(a: list, b: list) -> float | None:
    """Cohen's kappa for two raters on nominal labels. None when undefined (fewer than 2 items)."""
    n = len(a)
    if n < 2:
        return None
    labels = set(a) | set(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def jaccard(x: frozenset, y: frozenset) -> float:
    return 1.0 if not x and not y else len(x & y) / len(x | y)


def agreement(a: dict[str, dict], b: dict[str, dict]) -> dict:
    """Per-field agreement over items both annotators labelled. Set fields: exact match and mean Jaccard,
    computed over items both marked usable."""
    both = sorted(i for i in a.keys() & b.keys() if a[i].get("usable", "").strip() and b[i].get("usable", "").strip())
    out: dict = {"items_both_labelled": len(both), "only_in_a": sorted(a.keys() - b.keys()),
                 "only_in_b": sorted(b.keys() - a.keys())}
    ua = [_norm("usable", a[i]["usable"]) for i in both]
    ub = [_norm("usable", b[i]["usable"]) for i in both]
    out["usable"] = {"n": len(both), "agreement": _mean([x == y for x, y in zip(ua, ub)]), "kappa": cohen_kappa(ua, ub)}
    usable = [i for i in both if _norm("usable", a[i]["usable"]) == "yes" == _norm("usable", b[i]["usable"])]
    ea = [_norm("expected", a[i]["expected"]) for i in usable]
    eb = [_norm("expected", b[i]["expected"]) for i in usable]
    out["expected"] = {"n": len(usable), "agreement": _mean([x == y for x, y in zip(ea, eb)]),
                       "kappa": cohen_kappa(ea, eb)}
    sa = [x != "coverage_gap" for x in ea]
    sb = [x != "coverage_gap" for x in eb]
    out["in_scope"] = {"n": len(usable), "agreement": _mean([x == y for x, y in zip(sa, sb)]),
                       "kappa": cohen_kappa(sa, sb)}
    for f in SET_FIELDS:
        pairs = [(_norm(f, a[i].get(f, "")), _norm(f, b[i].get(f, ""))) for i in usable]
        out[f] = {"n": len(pairs), "exact": _mean([x == y for x, y in pairs]),
                  "mean_jaccard": _mean([jaccard(x, y) for x, y in pairs])}
    return out


def _mean(xs) -> float | None:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def write_adjudication(a: dict[str, dict], b: dict[str, dict], path: str | Path) -> int:
    """Pre-fill fields both annotators agree on; leave the rest blank with both answers shown."""
    fields = list(CATEGORICAL) + list(SET_FIELDS)
    disagreements = 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "url", "text", "needs_adjudication"] + fields + [f"{x}_A" for x in fields]
                   + [f"{x}_B" for x in fields] + ["notes_A", "notes_B", "true_apis_A", "true_apis_B", "notes"])
        for i in sorted(a.keys() & b.keys()):
            ra, rb = a[i], b[i]
            agreed, conflict = [], False
            for x in fields:
                same = _norm(x, ra.get(x, "")) == _norm(x, rb.get(x, ""))
                agreed.append(ra.get(x, "") if same else "")
                conflict |= not same
            disagreements += conflict
            w.writerow([i, ra.get("url", ""), ra.get("text", ""), "yes" if conflict else "no"] + agreed
                       + [ra.get(x, "") for x in fields] + [rb.get(x, "") for x in fields]
                       + [ra.get("notes", ""), rb.get("notes", ""), ra.get("true_apis", ""), rb.get("true_apis", ""), ""])
    return disagreements


def finalize(atlas: Atlas, adjudicated: str | Path, out: str | Path, pool: str | Path | None = None) -> tuple[int, list[str]]:
    """Adjudicated sheet -> benchmark tasks. Returns (tasks written, problems). Writes nothing if any problem."""
    rows = read_sheet(adjudicated)
    meta = {}
    if pool and Path(pool).exists():
        for line in Path(pool).read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            if "item_id" in d:
                meta[d["item_id"]] = d
    problems, tasks = [], []
    for i, r in sorted(rows.items()):
        if (r.get("needs_adjudication") or "").strip().lower() == "yes" and not (r.get("expected") or "").strip():
            problems.append(f"{i}: still needs adjudication")
            continue
        usable = _norm("usable", r.get("usable", ""))
        if usable not in ("yes", "no"):
            problems.append(f"{i}: usable must be yes or no, got '{r.get('usable', '')}'")
            continue
        if usable == "no":
            continue
        expected = _norm("expected", r.get("expected", ""))
        if expected not in EXPECTED:
            problems.append(f"{i}: expected must be one of {', '.join(EXPECTED)}, got '{expected}'")
            continue
        concepts, ok, bad = sorted(_split(r.get("gold_concepts"))), sorted(_split(r.get("acceptable_apis"))), \
            sorted(_split(r.get("negative_apis")))
        reqs = sorted(_split(r.get("requirements")))
        facts: dict[str, bool] = {}
        for item in _split(r.get("facts")):
            k, _, v = item.partition("=")
            if v.strip().lower() not in ("true", "false"):
                problems.append(f"{i}: fact '{item}' must be name=true|false")
            facts[k.strip()] = v.strip().lower() == "true"
        for c in concepts:
            if c not in atlas.concepts:
                problems.append(f"{i}: unknown concept '{c}'")
        for api in ok + bad:
            if api not in atlas.apis:
                problems.append(f"{i}: unknown api '{api}'")
        for p in reqs + list(facts):
            if p not in atlas.properties:
                problems.append(f"{i}: unknown property '{p}'")
        if expected == "realizable" and not ok:
            problems.append(f"{i}: realizable items need at least one acceptable_api")
        m = meta.get(i, {})
        text = m.get("text") or r.get("text", "")
        tasks.append({"id": i, "category": m.get("source", "heldout"), "intent": text, "expected": expected,
                      "gold_concepts": concepts, "acceptable_apis": ok, "negative_apis": bad, "stages": [],
                      "facts": facts, "requirements": reqs,
                      "notes": f"{m.get('url', r.get('url', ''))} | {m.get('license', '')} | created {m.get('created', '')}",
                      "annotation": ANNOTATION})
    if problems:
        return 0, problems
    with open(out, "w", encoding="utf-8") as f:
        for t in tasks:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    return len(tasks), []


def format_agreement(r: dict) -> str:
    def num(x):
        return "  n/a" if x is None else f"{x:5.2f}"
    L = [f"items labelled by both: {r['items_both_labelled']}"]
    if r["only_in_a"] or r["only_in_b"]:
        L.append(f"  only in A: {len(r['only_in_a'])}, only in B: {len(r['only_in_b'])}")
    for f in ("usable", "expected", "in_scope"):
        L.append(f"{f:<16} n={r[f]['n']:<4} agreement {num(r[f]['agreement'])}   Cohen's kappa {num(r[f]['kappa'])}")
    for f in SET_FIELDS:
        L.append(f"{f:<16} n={r[f]['n']:<4} exact match {num(r[f]['exact'])}   mean Jaccard {num(r[f]['mean_jaccard'])}")
    L.append("\nReport these in the paper. Common target: kappa >= 0.7 on 'expected'. Below that, refine the guide "
             "and re-annotate a fresh sample rather than adjudicating your way to agreement.")
    return "\n".join(L)
