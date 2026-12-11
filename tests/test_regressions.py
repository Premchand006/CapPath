"""Regression tests for the bugs found in the December 2026 code review. Each test fails on the old code."""
import csv
import json
import shutil
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from cappath import llm, load_atlas, parse_intent, trace
from cappath.atlas import DEFAULT_ATLAS_DIR, AtlasError
from cappath.baselines import run_system
from cappath.bench import Task, _score
from cappath.baselines import SystemOutput
from cappath.model import TraceStatus
from cappath.report import render_text
from cappath.review import export_csv, import_csv
from cappath import server
from cappath.server import make_handler, query
from cappath.tracer import Step, _pareto

STREAMING_ZERO_PHASE = "Low-pass filter a real-time stream from a sensor"


# --- unknown system names must not silently run the M2 ablation -----------------------------------

def test_unknown_system_name_is_rejected(atlas):
    with pytest.raises(ValueError):
        run_system("m3", atlas, STREAMING_ZERO_PHASE)
    with pytest.raises(ValueError):
        run_system("M9", atlas, STREAMING_ZERO_PHASE)


def test_web_query_rejects_modes_that_are_not_tracing_modes(atlas):
    with pytest.raises(ValueError):
        query(atlas, STREAMING_ZERO_PHASE, mode="M0")


# --- M4 never grounds concepts, so concept accuracy is n/a rather than 0 ---------------------------

def test_m4_has_no_concept_accuracy():
    task = Task(id="T", category="x", intent="q", expected="realizable", gold_concepts=["c.psd_estimation"],
                acceptable_apis=["scipy.signal.welch"])
    row = _score(task, SystemOutput("M4", traces=[["scipy.signal.welch"]], cores=["scipy.signal.welch"]))
    assert "concept_acc" not in row
    row = _score(task, SystemOutput("M3", traces=[["scipy.signal.welch"]], cores=["scipy.signal.welch"]))
    assert "concept_acc" in row


# --- malformed facts are an error, never a silent False --------------------------------------------

@pytest.mark.parametrize("bad", ["matrix_spd", "matrix_spd=1", "matrix_spd=yes", "=true"])
def test_parse_facts_rejects_malformed_values(bad):
    with pytest.raises(ValueError):
        server.parse_facts([bad])


def test_parse_facts_accepts_true_and_false():
    assert server.parse_facts(["a=true", "b=FALSE"]) == {"a": True, "b": False}


def test_web_api_returns_400_for_malformed_fact(atlas):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(atlas))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{httpd.server_address[1]}/api/query?q=solve+Ax%3Db&fact=matrix_spd=1"
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(url)
        assert err.value.code == 400
        assert "true|false" in json.loads(err.value.read())["error"]
    finally:
        httpd.shutdown()


# --- a rejected claim can still be reviewed later (-> disputed) ------------------------------------

def _set_verdicts(path, verdicts):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        r["verdict"] = verdicts.get(r["key"], "")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_rejected_claim_can_be_disputed_by_a_later_reviewer(tmp_path):
    d = tmp_path / "atlas"
    shutil.copytree(DEFAULT_ATLAS_DIR, d, ignore=shutil.ignore_patterns("reviews"))
    a = load_atlas(d)
    alg = next(x for x in a.algorithms.values() if x.guarantees)
    key = f"{alg.id} guarantees {alg.guarantees[0]}"
    csv_path = tmp_path / "r.csv"

    export_csv(a, csv_path)
    _set_verdicts(csv_path, {key: "reject"})
    import_csv(a, d, csv_path, "alice")

    a = load_atlas(d)
    assert a.claim_status[key] == "rejected"
    export_csv(a, csv_path)
    rows = {r["key"]: r for r in csv.DictReader(open(csv_path, encoding="utf-8"))}
    assert rows[key]["current_status"] == "rejected"          # still offered to the next reviewer
    _set_verdicts(csv_path, {key: "accept"})
    n, problems = import_csv(a, d, csv_path, "bob")
    assert n == 1 and not problems
    assert load_atlas(d).claim_status[key] == "disputed"


# --- the LLM cache survives concurrent use and LLM errors are clean --------------------------------

class SlowFake:
    model = "fake"

    def complete_json(self, system, user, schema):
        return {"echo": user}


def test_cached_backend_is_thread_safe(tmp_path):
    cache = llm.CachedBackend(SlowFake(), path=tmp_path / "cache.json")
    errors = []

    def work(i):
        try:
            for j in range(20):
                assert cache.complete_json("s", f"{i}-{j}", {}) == {"echo": f"{i}-{j}"}
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert len(json.loads((tmp_path / "cache.json").read_text(encoding="utf-8"))) == 160


def test_corrupt_cache_is_a_clean_error(tmp_path):
    p = tmp_path / "cache.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(llm.LLMUnavailable):
        llm.CachedBackend(SlowFake(), path=p)


def test_anthropic_errors_become_llm_unavailable():
    anthropic = pytest.importorskip("anthropic")
    backend = llm.AnthropicBackend.__new__(llm.AnthropicBackend)
    backend._anthropic, backend.model, backend.effort = anthropic, "fake", "low"

    def boom(*a, **k):
        raise anthropic.APIConnectionError(request=None)
    backend._create = boom
    with pytest.raises(llm.LLMUnavailable):
        backend.complete_json("s", "u", {})


# --- Pareto must not crash when every step is design-time ------------------------------------------

def test_pareto_handles_all_design_time_steps(atlas):
    report = trace(atlas, parse_intent("Estimate the power spectral density of a noisy signal", atlas))
    t = next(t for t in report.traces() if t.status in (TraceStatus.ESTABLISHED, TraceStatus.CONDITIONAL))
    t.steps = [Step("scipy.signal.butter", "helper", "design")]
    _pareto([t], atlas)            # old code: max() arg is an empty sequence
    assert t.pareto


# --- duplicate atlas ids are refused, not silently overwritten -------------------------------------

def test_duplicate_api_id_across_files_is_rejected(tmp_path):
    d = tmp_path / "atlas"
    shutil.copytree(DEFAULT_ATLAS_DIR, d, ignore=shutil.ignore_patterns("reviews"))
    src = json.loads((d / "10_signal.json").read_text(encoding="utf-8"))
    dup = {"domain": src.get("domain", ""), "apis": [src["apis"][0]]}
    (d / "99_dup.json").write_text(json.dumps(dup), encoding="utf-8")
    with pytest.raises(AtlasError, match="duplicate"):
        load_atlas(d)


# --- the report states the real review status ------------------------------------------------------

def test_report_note_reflects_review_status(atlas):
    report = trace(atlas, parse_intent("Estimate the power spectral density of a noisy signal", atlas))
    text = render_text(report, atlas)
    assert "candidate" in text
    for t in report.traces():
        t.realizes.status = t.implements.status = "expert_reviewed"
    try:
        assert "accepted by expert review" in render_text(report, atlas)
    finally:
        for t in report.traces():
            t.realizes.status = t.implements.status = "candidate"
