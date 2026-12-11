"""Build the unlabelled candidate pool for the independent CapAtlasBench test set.

    python scripts/build_heldout_pool.py            # downloads DS-1000, queries the Stack Exchange API

Writes bench/heldout/pool.jsonl, bench/heldout/annotation_sheet.csv and bench/heldout/VOCABULARY.md.

Selection is by *source*, never by atlas content, so the atlas author's view of coverage cannot leak in:
  * DS-1000 (CC BY-SA 4.0): every original (non-perturbed) SciPy problem, plus a seeded random sample of
    original NumPy problems. Perturbed variants are excluded because they near-duplicate their origin.
  * Stack Exchange (CC BY-SA, version per post): questions from dsp.stackexchange.com, scicomp.stackexchange.com
    and Stack Overflow [scipy], half by votes (older, popular) and half by newest (likely after LLM cutoffs).
Items are shuffled with a fixed seed so annotators do not see them grouped by source.
No labels are produced here. Labelling is done by people who did not build the atlas (see ANNOTATION_GUIDE.md).
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime as dt
import gzip
import html
import io
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cappath import load_atlas  # noqa: E402

DS1000_URL = "https://raw.githubusercontent.com/xlang-ai/DS-1000/main/data/ds1000.jsonl.gz"
SE_API = "https://api.stackexchange.com/2.3/questions"
SE_QUERIES = [  # (site, tagged, sort, how many)
    ("dsp", "python", "votes", 20), ("dsp", "python", "creation", 20),
    ("scicomp", "python", "votes", 15), ("scicomp", "python", "creation", 15),
    ("stackoverflow", "scipy", "votes", 15), ("stackoverflow", "scipy", "creation", 15),
]
SEED = 20261210
N_NUMPY = 60
MAX_TEXT = 3000
LABEL_COLUMNS = ["usable", "expected", "gold_concepts", "acceptable_apis", "negative_apis", "facts",
                 "requirements", "true_apis", "notes"]


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "br", "pre", "li", "h1", "h2", "h3", "blockquote"):
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(s: str) -> str:
    p = _Text()
    p.feed(s)
    return re.sub(r"\n{3,}", "\n\n", html.unescape("".join(p.parts))).strip()


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "cappath-heldout-builder/0.1",
                                               "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
        return gzip.decompress(data) if r.headers.get("Content-Encoding") == "gzip" else data


# ------------------------------------------------------------------------------------- DS-1000

def _aliases(code: str) -> dict[str, str]:
    """Map local names to module paths from import statements (np -> numpy, stats -> scipy.stats)."""
    out = {"np": "numpy", "numpy": "numpy", "scipy": "scipy"}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                out[a.asname or a.name] = f"{node.module}.{a.name}"
    return out


def _dotted(node) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def reference_calls(reference: str, context: str) -> list[str]:
    """numpy.* / scipy.* functions called in the reference solution (mechanical, not a judgement)."""
    aliases = _aliases(context + "\n" + reference)
    try:
        tree = ast.parse(reference)
    except SyntaxError:
        return []
    calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _dotted(node.func)
            if not name:
                continue
            head, _, rest = name.partition(".")
            full = aliases.get(head, head) + (f".{rest}" if rest else "")
            if full.split(".")[0] in ("numpy", "scipy") and full not in calls:
                calls.append(full)
    return calls


def ds1000_items(rng: random.Random) -> list[dict]:
    rows = [json.loads(l) for l in gzip.open(io.BytesIO(_get(DS1000_URL)), "rt", encoding="utf-8")]
    origin = [r for r in rows if r["metadata"]["perturbation_type"] == "Origin"]
    scipy_rows = [r for r in origin if r["metadata"]["library"] == "Scipy"]
    numpy_rows = [r for r in origin if r["metadata"]["library"] == "Numpy"]
    chosen = scipy_rows + rng.sample(numpy_rows, min(N_NUMPY, len(numpy_rows)))
    items = []
    for r in chosen:
        m = r["metadata"]
        prompt = r["prompt"]
        problem = prompt.split("\nA:\n", 1)[0].removeprefix("Problem:").strip()
        code = "\n".join(re.findall(r"<code>(.*?)</code>", prompt, flags=re.S))
        items.append({
            "source": "ds1000", "source_id": f"DS1000-{m['problem_id']}", "library": m["library"],
            "url": "https://github.com/xlang-ai/DS-1000", "license": "CC BY-SA 4.0",
            "attribution": "DS-1000 (Lai et al., ICML 2023), derived from Stack Overflow",
            "created": "", "text": problem[:MAX_TEXT],
            "reference_calls": reference_calls(r["reference_code"], code),
        })
    return items


# ------------------------------------------------------------------------------------- Stack Exchange

def se_items() -> list[dict]:
    items, seen = [], set()
    for site, tagged, sort, n in SE_QUERIES:
        q = urllib.parse.urlencode({"site": site, "tagged": tagged, "sort": sort, "order": "desc",
                                    "pagesize": n, "filter": "withbody"})
        data = json.loads(_get(f"{SE_API}?{q}"))
        for it in data.get("items", []):
            key = (site, it["question_id"])
            if key in seen:
                continue
            seen.add(key)
            created = dt.datetime.fromtimestamp(it["creation_date"], dt.timezone.utc).date().isoformat()
            text = f"{html.unescape(it['title'])}\n\n{html_to_text(it.get('body', ''))}"
            items.append({
                "source": "stackexchange", "source_id": f"SE-{site}-{it['question_id']}", "library": site,
                "url": it["link"], "license": it.get("content_license", "CC BY-SA"),
                "attribution": f"{html.unescape(it.get('owner', {}).get('display_name', 'unknown'))}, {it['link']}",
                "created": created, "text": text[:MAX_TEXT], "reference_calls": [],
                "query": f"{site}/{tagged}/{sort}",
            })
        if data.get("backoff"):
            time.sleep(int(data["backoff"]))
    return items


# ------------------------------------------------------------------------------------- outputs

def write_vocabulary(path: Path) -> None:
    atlas = load_atlas()
    L = ["# Atlas vocabulary for annotators", "",
         "Use these ids in the label columns. Each list is separated by `;`. If the right answer needs something",
         "that is not listed here, that is useful information: label it as the guide says and write the real",
         "function names in `true_apis`.", "", "## Concepts (`gold_concepts`)", ""]
    for c in sorted(atlas.concepts.values(), key=lambda c: c.id):
        L.append(f"- `{c.id}`: **{c.name}**. {c.description}")
    L += ["", "## Functions (`acceptable_apis`, `negative_apis`)", ""]
    for a in sorted(atlas.apis.values(), key=lambda a: a.id):
        if not a.helper:
            L.append(f"- `{a.id}` ({a.library}): {a.summary}")
    for role, title in (("fact", "Facts (`facts`, written `name=true` or `name=false`)"),
                        ("requirement", "Requirements (`requirements`)")):
        L += ["", f"## {title}", ""]
        for p in sorted(atlas.properties.values(), key=lambda p: p.id):
            if p.role == role:
                L.append(f"- `{p.id}`: {p.description}")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "bench" / "heldout"))
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rng = random.Random(SEED)
    items = ds1000_items(rng) + se_items()
    rng.shuffle(items)
    for n, it in enumerate(items, 1):
        it["item_id"] = f"H{n:03d}"

    built = dt.date.today().isoformat()
    with open(out / "pool.jsonl", "w", encoding="utf-8") as f:
        f.write(json.dumps({"_meta": {"built": built, "seed": SEED, "n_numpy": N_NUMPY, "se_queries": SE_QUERIES,
                                      "ds1000": DS1000_URL}}) + "\n")
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    with open(out / "annotation_sheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item_id", "source", "url", "text"] + LABEL_COLUMNS)
        for it in items:
            w.writerow([it["item_id"], it["source"], it["url"], it["text"]] + [""] * len(LABEL_COLUMNS))
    write_vocabulary(out / "VOCABULARY.md")
    by = {}
    for it in items:
        by[it["source"]] = by.get(it["source"], 0) + 1
    print(f"pool: {len(items)} items {by} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
