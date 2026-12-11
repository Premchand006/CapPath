"""CapAtlasBench harness: run M0-M3 on annotated tasks and report the metrics from the research plan.

Metrics (reported per system; never collapsed into one number):
    concept_acc      intent grounding: a gold concept is among the grounded concepts      (M1-M3)
    success@k        a valid (acceptable) core API is among the top-k recommendations    (realizable tasks)
    CVR              Condition Violation Rate: share of top-k recommended pathways that use an API
                     annotated as violating the task's conditions (lower is better)
    ATC              Abstraction Trace Completeness: share of annotated pipeline stages present in the
                     top recommended pathway (baselines get their whole top-k list, which favours them)
    abstain_acc      on tasks with no valid indexed pathway, the system recommends nothing
    gap_type_acc     ... and names the right kind of gap (conflict / implementation / evidence / coverage)
    false_abstain    on realizable tasks, the system wrongly recommends nothing (lower is better)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .atlas import Atlas
from .baselines import CONCEPT_FREE_SYSTEMS, SYSTEMS, SystemOutput, run_system

K = 3
K_CVR = 5
DEFAULT_BENCH = Path(__file__).resolve().parent.parent / "bench" / "pilot.jsonl"


@dataclass
class Task:
    id: str
    category: str
    intent: str
    expected: str                      # "realizable" or a GapKind value
    gold_concepts: list[str] = field(default_factory=list)
    acceptable_apis: list[str] = field(default_factory=list)
    negative_apis: list[str] = field(default_factory=list)
    stages: list[list[str]] = field(default_factory=list)
    facts: dict[str, bool] = field(default_factory=dict)
    requirements: list[str] = field(default_factory=list)
    notes: str = ""
    annotation: str = "author_draft"


def load_tasks(path: str | Path = DEFAULT_BENCH) -> list[Task]:
    tasks = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() and not line.lstrip().startswith("//"):
            try:
                tasks.append(Task(**json.loads(line)))
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError(f"{path}:{n}: {exc}") from None
    return tasks


def check_tasks(tasks: list[Task], atlas: Atlas) -> list[str]:
    errs = []
    for t in tasks:
        for a in t.acceptable_apis + t.negative_apis + [s for g in t.stages for s in g]:
            if a not in atlas.apis:
                errs.append(f"{t.id}: unknown api {a}")
        for c in t.gold_concepts:
            if c not in atlas.concepts:
                errs.append(f"{t.id}: unknown concept {c}")
    return errs


def _score(task: Task, out: SystemOutput) -> dict:
    realizable = task.expected == "realizable"
    row: dict = {"task": task.id, "category": task.category, "system": out.system}
    if out.system not in CONCEPT_FREE_SYSTEMS and task.gold_concepts:
        row["concept_acc"] = float(any(c in out.concepts for c in task.gold_concepts))
    top = out.traces[:K_CVR]
    if top and task.negative_apis:
        row["cvr_bad"] = sum(any(a in task.negative_apis for a in t) for t in top)
        row["cvr_n"] = len(top)
    if realizable:
        row["success@k"] = float(any(a in task.acceptable_apis for a in out.cores[:K]))
        row["false_abstain"] = float(out.abstained)
        if task.stages:
            steps = set(out.traces[0]) if out.system in ("M2", "M3", "M5") and out.traces else set(out.apis[:K_CVR])
            row["atc"] = sum(any(s in steps for s in g) for g in task.stages) / len(task.stages)
    else:
        row["abstain_acc"] = float(out.abstained)
        row["gap_type_acc"] = float(out.gap == task.expected)
    return row


def evaluate(atlas: Atlas, tasks: list[Task], systems=SYSTEMS) -> tuple[dict[str, dict], list[dict]]:
    rows = []
    for task in tasks:
        for s in systems:
            out = run_system(s, atlas, task.intent, facts=task.facts or None, requirements=task.requirements or None)
            row = _score(task, out)
            row["recommended"] = out.cores[:K]
            row["gap"] = out.gap
            if s == "M5":
                row["llm_rejected"] = out.llm_rejected
            rows.append(row)
    summary: dict[str, dict] = {}
    for s in systems:
        mine = [r for r in rows if r["system"] == s]

        def mean(key):
            vals = [r[key] for r in mine if key in r]
            return (sum(vals) / len(vals), len(vals)) if vals else (None, 0)
        bad = sum(r.get("cvr_bad", 0) for r in mine)
        n = sum(r.get("cvr_n", 0) for r in mine)
        summary[s] = {m: mean(m) for m in ("concept_acc", "success@k", "atc", "abstain_acc", "gap_type_acc", "false_abstain")}
        summary[s]["cvr"] = (bad / n if n else None, n)
    return summary, rows


def format_summary(summary: dict[str, dict], n_tasks: int) -> str:
    cols = [("concept_acc", "Concept acc ^"), ("success@k", f"Success@{K} ^"), ("cvr", "CVR v"),
            ("atc", "ATC ^"), ("abstain_acc", "Abstain acc ^"), ("gap_type_acc", "Gap-type acc ^"),
            ("false_abstain", "False abstain v")]
    head = "System | " + " | ".join(c[1] for c in cols)
    lines = [head, "-" * len(head)]
    for s, m in summary.items():
        cells = []
        for key, _ in cols:
            v, n = m[key]
            cells.append("  n/a" if v is None else f"{v:5.2f} (n={n})")
        lines.append(f"{s:<6} | " + " | ".join(cells))
    lines.append(f"\n{n_tasks} tasks. ^ higher is better, v lower is better. CVR is computed over top-{K_CVR} "
                 "recommended pathways, pooled across tasks.")
    return "\n".join(lines)
