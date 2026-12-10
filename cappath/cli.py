"""Command-line interface.

    cappath query "estimate the dominant frequency of a sampled signal" [--fact real_input=true] [--require causal]
    cappath explore c.lowpass_filtering          # Capability Explorer: an entity and its relations
    cappath compare alg.lu alg.cholesky          # Computational Comparison
    cappath bench [--details]                    # run M0-M3 on CapAtlasBench pilot tasks
    cappath validate                             # check atlas + benchmark consistency
    cappath verify                               # check Python API symbols against installed libraries
    cappath props                                # list the property vocabulary
    cappath review export review.csv             # hand atlas claims to an expert; `review import` records verdicts
    cappath serve                                # local web explorer on http://127.0.0.1:8765
"""
from __future__ import annotations

import argparse
import json
import sys

from .atlas import DEFAULT_ATLAS_DIR, AtlasError, load_atlas
from .baselines import ALL_SYSTEMS, SYSTEMS, run_system
from .bench import DEFAULT_BENCH, check_tasks, evaluate, format_summary, load_tasks
from .intent import parse_intent
from .report import render_json, render_text
from .tracer import trace
from .verify import verify_symbols


def _facts(items: list[str]) -> dict[str, bool]:
    out = {}
    for it in items:
        k, _, v = it.partition("=")
        if v.lower() not in ("true", "false"):
            raise SystemExit(f"--fact expects name=true|false, got '{it}'")
        out[k] = v.lower() == "true"
    return out


def cmd_query(args, atlas):
    if args.mode == "M5":
        from .llm import m5_contract
        contract = m5_contract(atlas, args.text, facts=_facts(args.fact), requirements=args.require)
        contract.preferences.update(args.prefer)
    else:
        contract = parse_intent(args.text, atlas, facts=_facts(args.fact), requirements=args.require, preferences=args.prefer)
    if args.mode in ("M0", "M1", "M4"):
        out = run_system(args.mode, atlas, args.text)
        if args.mode == "M4" and not out.cores:
            print(f"M4 recommends nothing (gap: {out.gap})")
        print(f"{args.mode} ranked APIs (no conditions checked):")
        for i, a in enumerate(out.cores, 1):
            print(f"  {i}. {a}  -  {atlas.apis[a].summary}")
        return
    report = trace(atlas, contract, check_conditions=(args.mode in ("M3", "M5")))
    report.mode = args.mode
    print(render_json(report) if args.json else render_text(report, atlas, detail_all=args.all))


def cmd_explore(args, atlas):
    e = atlas.entity(args.id)
    if e is None:
        raise SystemExit(f"unknown entity '{args.id}'. Try: {', '.join(sorted(atlas.concepts))}")
    print(f"{type(e).__name__}: {args.id}")
    for k, v in vars(e).items():
        if k != "id" and v not in ([], "", None, False):
            print(f"  {k}: {v}")
    rels = atlas.by_entity.get(args.id, [])
    if rels:
        print("Relations:")
        for r in rels:
            cond = f" if {', '.join(r.conditions)}" if r.conditions else ""
            kind = f" [{r.fidelity or r.equivalence}]" if (r.fidelity or r.equivalence) else ""
            print(f"  {r.id}: {r.source} {r.relation}{kind} {r.target}{cond}   (status: {r.status})")


def cmd_compare(args, atlas):
    a, b = atlas.entity(args.a), atlas.entity(args.b)
    if a is None or b is None:
        raise SystemExit("both entities must exist (algorithm or api ids)")
    rels = atlas.comparative_relations(args.a, args.b)
    print(f"Comparing {args.a}  vs  {args.b}\n")
    if not rels:
        print("No recorded comparative relation. The atlas does not claim they are equivalent or interchangeable.\n")
    for r in rels:
        print(f"{r.source} {r.relation} {r.target}  (equivalence: {r.equivalence}; status: {r.status})")
        if r.conditions:
            print(f"  holds only if: {', '.join(r.conditions)}")
        if r.preserved:
            print(f"  preserved:     {'; '.join(r.preserved)}")
        if r.non_preserved:
            print(f"  NOT preserved: {'; '.join(r.non_preserved)}")
        if r.evidence:
            print(f"  evidence:      {', '.join(r.evidence)}")
        print()
    width = 22
    print(f"{'':<{width}}{args.a:<40}{args.b}")
    for field in ("requires", "guarantees", "breaks"):
        print(f"{field:<{width}}{', '.join(getattr(a, field, [])) or '-':<40}{', '.join(getattr(b, field, [])) or '-'}")


def cmd_bench(args, atlas):
    tasks = load_tasks(args.file)
    errs = check_tasks(tasks, atlas)
    if errs:
        raise SystemExit("benchmark references unknown atlas ids:\n  " + "\n  ".join(errs))
    systems = args.systems.split(",") if args.systems else list(SYSTEMS)
    summary, rows = evaluate(atlas, tasks, systems)
    if args.json:
        print(json.dumps({"summary": summary, "rows": rows}, indent=2))
        return
    print(format_summary(summary, len(tasks)))
    if any(t.annotation == "author_draft" for t in tasks):
        print("\nWARNING: tasks are author-drafted by the same process that built the atlas. Treat these numbers as\n"
              "a development check (does the pipeline behave as designed?), NOT as evidence of superiority.\n"
              "Evidence needs independently annotated, held-out tasks.")
    if args.details:
        print("\nPer-task results:")
        for r in rows:
            metrics = {k: v for k, v in r.items() if k not in ("task", "category", "system", "recommended", "gap")}
            print(f"  {r['task']} {r['system']} gap={r['gap']:<20} {metrics}  top={r['recommended']}")


def cmd_validate(args, atlas):
    tasks = load_tasks(args.file)
    errs = check_tasks(tasks, atlas)
    print(f"atlas: {len(atlas.concepts)} concepts, {len(atlas.algorithms)} algorithms, {len(atlas.apis)} APIs, "
          f"{len(atlas.relations)} relations, {len(atlas.properties)} properties, {len(atlas.evidence)} evidence records")
    statuses = {}
    for r in atlas.relations:
        statuses[r.status] = statuses.get(r.status, 0) + 1
    print(f"relation status: {statuses}")
    if atlas.claim_status:
        cs = {}
        for v in atlas.claim_status.values():
            cs[v] = cs.get(v, 0) + 1
        print(f"reviewed property claims: {cs}")
    print(f"benchmark: {len(tasks)} tasks" + ("" if not errs else f", {len(errs)} problems"))
    for e in errs:
        print("  " + e)
    if errs:
        raise SystemExit(1)


def cmd_verify(args, atlas):
    res = verify_symbols(atlas)
    counts = {}
    for r in res:
        counts[r.status] = counts.get(r.status, 0) + 1
        if r.status in ("missing", "library_unavailable") or args.verbose:
            print(f"  {r.status:<20} {r.api_id}  {r.version}  {r.detail or r.signature}")
    print(f"symbol check: {counts}")
    if counts.get("missing"):
        raise SystemExit(1)


def cmd_review(args, atlas):
    from .review import export_csv, import_csv
    if args.action == "export":
        n = export_csv(atlas, args.csv)
        print(f"wrote {n} rows to {args.csv}. Fill in 'verdict' (accept | reject | revise) and 'notes',\n"
              f"then run: cappath review import {args.csv} --reviewer YOUR_NAME")
        return
    if not args.reviewer:
        raise SystemExit("--reviewer is required for import")
    n, problems = import_csv(atlas, args.atlas, args.csv, args.reviewer)
    for p in problems:
        print("  " + p)
    print(f"recorded {n} verdicts from {args.reviewer}" + (f"; {len(problems)} rows skipped" if problems else ""))


def cmd_serve(args, atlas):
    from .server import serve
    serve(atlas, args.port)


def cmd_props(args, atlas):
    for role in ("fact", "requirement"):
        print(f"{role}s:")
        for p in sorted((p for p in atlas.properties.values() if p.role == role), key=lambda p: p.id):
            print(f"  {p.id:<26} {p.description}")


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="cappath", description="Explainable computational capability atlas (research prototype)")
    ap.add_argument("--atlas", default=str(DEFAULT_ATLAS_DIR), help="atlas directory")
    sub = ap.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("query", help="trace a natural-language computational intent")
    q.add_argument("text")
    q.add_argument("--fact", action="append", default=[], metavar="NAME=true|false")
    q.add_argument("--require", action="append", default=[], metavar="PROPERTY")
    q.add_argument("--prefer", action="append", default=[], metavar="PREFERENCE")
    q.add_argument("--mode", choices=ALL_SYSTEMS, default="M3",
                   help="M4/M5 call Claude (need: pip install anthropic, and credentials)")
    q.add_argument("--all", action="store_true", help="show full detail for every pathway")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_query)

    e = sub.add_parser("explore", help="show an entity and its relations")
    e.add_argument("id")
    e.set_defaults(func=cmd_explore)

    c = sub.add_parser("compare", help="compare two algorithms or APIs")
    c.add_argument("a")
    c.add_argument("b")
    c.set_defaults(func=cmd_compare)

    b = sub.add_parser("bench", help="run CapAtlasBench")
    b.add_argument("--file", default=str(DEFAULT_BENCH))
    b.add_argument("--systems", help="comma-separated subset of M0..M5 (default M0-M3; M4/M5 call Claude)")
    b.add_argument("--details", action="store_true")
    b.add_argument("--json", action="store_true")
    b.set_defaults(func=cmd_bench)

    v = sub.add_parser("validate", help="validate atlas and benchmark")
    v.add_argument("--file", default=str(DEFAULT_BENCH))
    v.set_defaults(func=cmd_validate)

    vf = sub.add_parser("verify", help="check Python API symbols against installed libraries")
    vf.add_argument("--verbose", action="store_true")
    vf.set_defaults(func=cmd_verify)

    rv = sub.add_parser("review", help="export atlas claims for expert review, or import verdicts")
    rv.add_argument("action", choices=["export", "import"])
    rv.add_argument("csv")
    rv.add_argument("--reviewer")
    rv.set_defaults(func=cmd_review)

    sv = sub.add_parser("serve", help="open the local web explorer")
    sv.add_argument("--port", type=int, default=8765)
    sv.set_defaults(func=cmd_serve)

    pp = sub.add_parser("props", help="list the property vocabulary")
    pp.set_defaults(func=cmd_props)

    args = ap.parse_args(argv)
    try:
        atlas = load_atlas(args.atlas)
    except AtlasError as exc:
        print(exc, file=sys.stderr)
        return 2
    from .llm import LLMUnavailable
    try:
        args.func(args, atlas)
    except LLMUnavailable as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
