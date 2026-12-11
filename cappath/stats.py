"""Statistics for benchmark results: bootstrap confidence intervals and paired McNemar tests.

Uses only the standard library. Resampling is over tasks, so per-task correlation between metrics is kept.
CVR is a pooled ratio (bad pathways / all pathways), so each bootstrap sample recomputes the pooled ratio.
"""
from __future__ import annotations

import math
import random

BINARY = ("concept_acc", "success@k", "abstain_acc", "gap_type_acc", "false_abstain")
DEFAULT_PAIRS = (("M5", "M4"), ("M5", "M3"), ("M3", "M0"), ("M3", "M2"), ("M3", "M4"))


def _rows_by_system(rows: list[dict]) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = {}
    for r in rows:
        out.setdefault(r["system"], {})[r["task"]] = r
    return out


def _metric(rows: list[dict], key: str) -> float | None:
    if key == "cvr":
        n = sum(r.get("cvr_n", 0) for r in rows)
        return sum(r.get("cvr_bad", 0) for r in rows) / n if n else None
    vals = [r[key] for r in rows if key in r]
    return sum(vals) / len(vals) if vals else None


def bootstrap_ci(rows: list[dict], key: str, n_boot: int = 2000, alpha: float = 0.05, seed: int = 0):
    """Percentile bootstrap CI for one system's metric, resampling its task rows."""
    if _metric(rows, key) is None:
        return None
    rng = random.Random(seed)
    stats = []
    for _ in range(n_boot):
        sample = [rows[rng.randrange(len(rows))] for _ in rows]
        v = _metric(sample, key)
        if v is not None:
            stats.append(v)
    stats.sort()
    lo = stats[int(alpha / 2 * len(stats))]
    hi = stats[min(len(stats) - 1, int((1 - alpha / 2) * len(stats)))]
    return lo, hi


def mcnemar_exact(a: list[bool], b: list[bool]) -> tuple[int, int, float]:
    """Exact (binomial) McNemar test on paired binary outcomes. Returns (a only, b only, two-sided p)."""
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    n = only_a + only_b
    if n == 0:
        return only_a, only_b, 1.0
    k = min(only_a, only_b)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return only_a, only_b, min(1.0, p)


def holm(pvalues: list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, in the input order."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvalues[i]))
        adj[i] = running
    return adj


def analyse(rows: list[dict], systems: list[str], pairs=None, n_boot: int = 2000) -> dict:
    by = _rows_by_system(rows)
    cis = {s: {k: bootstrap_ci(list(by[s].values()), k, n_boot) for k in BINARY + ("cvr",)} for s in systems if s in by}
    pairs = [p for p in (pairs or DEFAULT_PAIRS) if p[0] in by and p[1] in by]
    tests = []
    for a, b in pairs:
        for key in ("success@k", "abstain_acc", "gap_type_acc"):
            tasks = sorted(t for t in by[a] if key in by[a][t] and t in by[b] and key in by[b][t])
            if not tasks:
                continue
            xa = [by[a][t][key] >= 0.5 for t in tasks]
            xb = [by[b][t][key] >= 0.5 for t in tasks]
            only_a, only_b, p = mcnemar_exact(xa, xb)
            tests.append({"a": a, "b": b, "metric": key, "n": len(tasks), "a_only": only_a, "b_only": only_b, "p": p})
    for t, adj in zip(tests, holm([t["p"] for t in tests])):
        t["p_holm"] = adj
    return {"ci": cis, "tests": tests}


def format_stats(result: dict) -> str:
    L = ["95% bootstrap confidence intervals (resampling tasks):"]
    for s, m in result["ci"].items():
        cells = [f"{k} [{v[0]:.2f}, {v[1]:.2f}]" for k, v in m.items() if v is not None]
        L.append(f"  {s}: " + "; ".join(cells))
    if result["tests"]:
        L.append("\nPaired exact McNemar tests (Holm-corrected across all rows):")
        for t in result["tests"]:
            L.append(f"  {t['a']} vs {t['b']} on {t['metric']:<12} n={t['n']:<4} "
                     f"{t['a']} only {t['a_only']:<3} {t['b']} only {t['b_only']:<3} p={t['p']:.3f}  p_holm={t['p_holm']:.3f}")
    return "\n".join(L)
