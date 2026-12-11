"""Run every system on every task file and save the results for the paper.

    ant auth login            # or set ANTHROPIC_API_KEY  (only needed for M4/M5)
    python scripts/run_experiments.py                       # M0-M5 on pilot, probes and (if present) held-out
    python scripts/run_experiments.py --systems M0,M1,M2,M3 # no LLM calls

Writes results/<date>/<task file>.json (summary, per-task rows, bootstrap CIs, McNemar tests) and a .txt summary.
LLM answers are cached in bench/.llm_cache.json, so a rerun after an interruption resumes without re-billing.
The record includes the model requested, the models that actually answered (server-side fallback can switch
model) and how many M5 proposals the admission policy refused.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cappath import load_atlas  # noqa: E402
from cappath.baselines import ALL_SYSTEMS  # noqa: E402
from cappath.bench import evaluate, format_summary, load_tasks  # noqa: E402
from cappath.llm import CACHE_PATH, MODEL, LLMUnavailable  # noqa: E402
from cappath.stats import analyse, format_stats  # noqa: E402

TASK_FILES = [ROOT / "bench" / "pilot.jsonl", ROOT / "bench" / "probes.jsonl", ROOT / "bench" / "heldout" / "test.jsonl"]


def served_by() -> dict[str, int]:
    if not CACHE_PATH.exists():
        return {}
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return dict(Counter(v.get("_served_by", "unrecorded") for v in cache.values() if isinstance(v, dict)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default=",".join(ALL_SYSTEMS))
    ap.add_argument("--out", default=str(ROOT / "results" / dt.date.today().isoformat()))
    args = ap.parse_args(argv)
    systems = [s.strip().upper() for s in args.systems.split(",") if s.strip()]
    atlas = load_atlas()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    for path in TASK_FILES:
        if not path.exists():
            print(f"skip {path.relative_to(ROOT)} (not built yet)")
            continue
        tasks = load_tasks(path)
        print(f"\n=== {path.relative_to(ROOT)}: {len(tasks)} tasks, systems {','.join(systems)}")
        try:
            summary, rows = evaluate(atlas, tasks, systems)
        except LLMUnavailable as exc:
            print(f"error: {exc}")
            return 3
        stats = analyse(rows, systems)
        refused = [r for row in rows for r in row.get("llm_rejected", [])]
        record = {
            "task_file": str(path.relative_to(ROOT)), "n_tasks": len(tasks), "systems": systems,
            "annotation": sorted({t.annotation for t in tasks}), "date": dt.date.today().isoformat(),
            "model_requested": MODEL if {"M4", "M5"} & set(systems) else None,
            "llm_answers_served_by": served_by() if {"M4", "M5"} & set(systems) else None,
            "m5_admission_refusals": len(refused), "summary": summary, "stats": stats, "rows": rows,
        }
        text = format_summary(summary, len(tasks)) + "\n\n" + format_stats(stats)
        if "M5" in systems:
            text += f"\n\nM5 admission policy refused {len(refused)} LLM proposals."
        if any(t.annotation == "author_draft" for t in tasks):
            text += "\n\nWARNING: author-drafted tasks. A development check, not evidence of superiority."
        print(text)
        stem = path.stem if path.parent.name != "heldout" else "heldout_test"
        (out / f"{stem}.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
        (out / f"{stem}.txt").write_text(text + "\n", encoding="utf-8")
    print(f"\nresults written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
