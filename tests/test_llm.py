"""M4/M5 with a fake backend: no network, no API key."""
import json

import pytest

from cappath import llm
from cappath.baselines import run_system
from cappath.model import GapKind


class FakeBackend:
    model = "fake"

    def __init__(self, m5=None, m4=None):
        self.m5, self.m4, self.calls = m5 or {}, m4 or {}, []

    def complete_json(self, system, user, schema):
        self.calls.append((system, user, schema))
        if system.startswith("Translate"):
            return self.m5.get(user, {"concepts": [], "facts": [], "requirements": []})
        return self.m4.get(user, {"recommended": [], "gap": "coverage_gap"})


@pytest.fixture
def fake():
    b = FakeBackend()
    llm.set_backend(b)
    yield b
    llm.set_backend(None)


def test_m5_grounds_a_paraphrase_the_lexical_parser_misses(atlas, fake):
    q = "Line up two microphone recordings in time"
    assert run_system("M3", atlas, q).abstained
    fake.m5[q] = {"concepts": ["c.time_delay"], "facts": [], "requirements": []}
    out = run_system("M5", atlas, q)
    assert out.cores == ["scipy.signal.correlate"]


def test_m5_llm_cannot_override_atlas_validity(atlas, fake):
    q = "Clean up my live sensor feed, no delay at all and no phase change"
    fake.m5[q] = {"concepts": ["c.lowpass_filtering"], "facts": [],
                  "requirements": [{"property": "causal", "quote": "live"},
                                   {"property": "zero_phase", "quote": "no phase change"}]}
    out = run_system("M5", atlas, q)
    assert out.abstained and out.gap == GapKind.CONFLICT.value


def test_m5_only_adds_to_lexical_extraction_and_records_the_quote(atlas, fake):
    q = "Solve a linear system for a covariance matrix"
    fake.m5[q] = {"concepts": ["c.linear_system"],
                  "facts": [{"property": "matrix_spd", "value": False, "quote": "covariance"}],  # wrong on purpose
                  "requirements": []}
    c = llm.m5_contract(atlas, q, fake)
    assert c.facts["matrix_spd"] is True                     # lexical extraction wins
    assert c.facts["matrix_symmetric"] is True               # closure still applied


def test_m5_schema_restricts_vocabulary(atlas, fake):
    llm.m5_contract(atlas, "anything", fake)
    schema = fake.calls[-1][2]
    assert set(schema["properties"]["concepts"]["items"]["enum"]) == set(atlas.concepts)


def test_m4_returns_ids_and_gap(atlas, fake):
    fake.m4["Sort records"] = {"recommended": [], "gap": "coverage_gap"}
    fake.m4["Smooth audio"] = {"recommended": ["scipy.signal.sosfiltfilt", "not.a.real.api"], "gap": "none"}
    assert run_system("M4", atlas, "Sort records").gap == "coverage_gap"
    assert run_system("M4", atlas, "Smooth audio").cores == ["scipy.signal.sosfiltfilt"]


def test_cache_avoids_repeat_calls(tmp_path):
    inner = FakeBackend(m4={"q": {"recommended": [], "gap": "coverage_gap"}})
    cached = llm.CachedBackend(inner, tmp_path / "c.json")
    for _ in range(3):
        cached.complete_json("sys", "q", {"type": "object"})
    assert len(inner.calls) == 1
    assert json.loads((tmp_path / "c.json").read_text())   # persisted


def test_missing_sdk_is_a_clear_error(monkeypatch):
    import builtins
    real = builtins.__import__

    def no_anthropic(name, *a, **k):
        if name == "anthropic":
            raise ImportError
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", no_anthropic)
    with pytest.raises(llm.LLMUnavailable, match="pip install anthropic"):
        llm.AnthropicBackend()


def test_m5_refuses_proposals_whose_quote_is_not_in_the_request(atlas, fake):
    q = "Smooth my sensor readings"
    fake.m5[q] = {"concepts": ["c.lowpass_filtering"],
                  "facts": [{"property": "real_input", "value": True, "quote": "readings"}],
                  "requirements": [{"property": "causal", "quote": "in real time"},       # not in the request
                                   {"property": "zero_phase", "quote": ""}]}               # empty quote
    out = run_system("M5", atlas, q)
    contract = llm.m5_contract(atlas, q)
    assert contract.facts.get("real_input") is True
    assert "causal" not in contract.requirements and "zero_phase" not in contract.requirements
    assert len(contract.rejected) == 2 and len(out.llm_rejected) == 2


def test_quoted_in_ignores_case_whitespace_and_punctuation():
    assert llm.quoted_in("No  Phase change.", "I need no phase change at all")
    assert not llm.quoted_in("", "anything")
    assert not llm.quoted_in("real time", "realtime stream")
