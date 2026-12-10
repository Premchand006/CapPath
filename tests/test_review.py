import csv
import shutil

import pytest

from cappath import load_atlas, parse_intent, trace
from cappath.atlas import DEFAULT_ATLAS_DIR
from cappath.model import TraceStatus
from cappath.review import export_csv, import_csv


@pytest.fixture
def atlas_copy(tmp_path):
    d = tmp_path / "atlas"
    shutil.copytree(DEFAULT_ATLAS_DIR, d, ignore=shutil.ignore_patterns("reviews"))
    return d


def fill(path, verdicts: dict[str, str]):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        r["verdict"] = verdicts.get(r["key"], "")
    known = {r["key"] for r in rows}
    for key, v in verdicts.items():          # e.g. a reviewer's typo in the key column
        if key not in known:
            rows.append({**{k: "" for k in rows[0]}, "key": key, "verdict": v})
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_review_cycle(atlas_copy, tmp_path):
    atlas = load_atlas(atlas_copy)
    sheet = tmp_path / "r.csv"
    assert export_csv(atlas, sheet) > 200

    fill(sheet, {"alg.lu REALIZES c.linear_system": "accept",
                 "alg.explicit_inverse REALIZES c.linear_system": "reject",
                 "alg.welch guarantees low_variance_spectrum": "reject",
                 "alg.cholesky REALIZES c.linear_system": "accept",
                 "no such key": "accept"})
    n, problems = import_csv(atlas, atlas_copy, sheet, "alice")
    assert n == 4 and len(problems) == 1

    fill(sheet, {"alg.cholesky REALIZES c.linear_system": "reject"})
    import_csv(atlas, atlas_copy, sheet, "bob")

    reviewed = load_atlas(atlas_copy)
    status = {f"{r.source} {r.relation} {r.target}": r.status for r in reviewed.relations}
    assert status["alg.lu REALIZES c.linear_system"] == "expert_reviewed"
    assert status["alg.cholesky REALIZES c.linear_system"] == "disputed"       # alice accept, bob reject
    assert status["alg.explicit_inverse REALIZES c.linear_system"] == "rejected"

    # A rejected relation is no longer used for reasoning...
    r = trace(reviewed, parse_intent("solve a linear system", reviewed))
    assert "numpy.linalg.inv" not in [t.core_api for t in r.traces()]
    # ...and a rejected guarantee no longer establishes the requirement.
    r = trace(reviewed, parse_intent("power spectral density with low variance", reviewed))
    welch = next(t for t in r.traces() if t.core_api == "scipy.signal.welch")
    assert welch.status is TraceStatus.UNRESOLVED
