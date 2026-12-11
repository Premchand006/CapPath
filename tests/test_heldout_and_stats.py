import csv
import json

import pytest

from cappath.bench import load_tasks
from cappath.heldout import agreement, cohen_kappa, finalize, read_sheet, write_adjudication
from cappath.stats import holm, mcnemar_exact

HEADER = ["item_id", "source", "url", "text", "usable", "expected", "gold_concepts", "acceptable_apis",
          "negative_apis", "facts", "requirements", "true_apis", "notes"]


def sheet(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in HEADER})
    return path


PSD = {"item_id": "H1", "text": "estimate the power spectral density of a noisy signal", "usable": "yes",
       "expected": "realizable", "gold_concepts": "c.psd_estimation", "acceptable_apis": "scipy.signal.welch"}


def test_cohen_kappa_known_values():
    assert cohen_kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == 1.0
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
    assert cohen_kappa(["a"], ["a"]) is None


def test_agreement_and_adjudication(tmp_path):
    a = sheet(tmp_path / "a.csv", [PSD, {"item_id": "H2", "usable": "yes", "expected": "coverage_gap"},
                                   {"item_id": "H3", "usable": "no"}])
    b = sheet(tmp_path / "b.csv", [PSD, {"item_id": "H2", "usable": "yes", "expected": "implementation_gap"},
                                   {"item_id": "H3", "usable": "no"}])
    A, B = read_sheet(a), read_sheet(b)
    r = agreement(A, B)
    assert r["items_both_labelled"] == 3
    assert r["usable"]["agreement"] == 1.0
    assert r["expected"]["n"] == 2 and r["expected"]["agreement"] == 0.5
    n = write_adjudication(A, B, tmp_path / "adj.csv")
    assert n == 1
    adj = read_sheet(tmp_path / "adj.csv")
    assert adj["H1"]["expected"] == "realizable" and adj["H2"]["expected"] == ""


def test_finalize_refuses_unknown_ids_and_unadjudicated_rows(atlas, tmp_path):
    adj = sheet(tmp_path / "adj.csv", [{**PSD, "acceptable_apis": "scipy.signal.welchh"}])
    n, problems = finalize(atlas, adj, tmp_path / "t.jsonl")
    assert n == 0 and any("unknown api" in p for p in problems)
    assert not (tmp_path / "t.jsonl").exists()


def test_finalize_writes_loadable_independent_tasks(atlas, tmp_path):
    adj = sheet(tmp_path / "adj.csv", [PSD, {"item_id": "H2", "usable": "no"},
                                       {"item_id": "H3", "text": "fit a neural net", "usable": "yes",
                                        "expected": "coverage_gap"}])
    n, problems = finalize(atlas, adj, tmp_path / "t.jsonl")
    assert not problems and n == 2
    tasks = load_tasks(tmp_path / "t.jsonl")
    assert {t.annotation for t in tasks} == {"independent_double_annotated"}
    assert tasks[0].acceptable_apis == ["scipy.signal.welch"]


def test_mcnemar_and_holm():
    a = [True] * 10 + [False] * 10
    b = [False] * 10 + [False] * 10
    only_a, only_b, p = mcnemar_exact(a, b)
    assert (only_a, only_b) == (10, 0) and p == pytest.approx(2 / 2 ** 10)
    assert mcnemar_exact([True], [True])[2] == 1.0
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
