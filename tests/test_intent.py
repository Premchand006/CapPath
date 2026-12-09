import pytest

from cappath import parse_intent


def test_negation_wins_over_substring(atlas):
    c = parse_intent("minimize a non-differentiable cost function", atlas)
    assert c.facts["objective_differentiable"] is False


def test_longer_requirement_phrase_blocks_shorter_fact(atlas):
    c = parse_intent("interpolate with a twice differentiable curve", atlas)
    assert "c2_continuous" in c.requirements
    assert "objective_differentiable" not in c.facts


def test_same_phrase_sets_several_facts(atlas):
    c = parse_intent("dominant frequency of a signal sampled at 1 kHz", atlas)
    assert c.facts["sampling_rate_known"] and c.facts["uniform_sampling"]


def test_requirement_implications_are_recorded_with_origin(atlas):
    c = parse_intent("filter with zero phase shift", atlas)
    assert c.requirements["zero_phase"] == "stated by user"
    assert "implied" in c.requirements["linear_phase"]


def test_out_of_scope_request_grounds_nothing(atlas):
    assert parse_intent("compress a PNG image losslessly", atlas).concepts == []


def test_explicit_structured_input_overrides_text(atlas):
    c = parse_intent("solve a linear system", atlas, facts={"matrix_spd": True}, requirements=["exact_solution"])
    assert c.facts["matrix_symmetric"] is True
    assert "exact_solution" in c.requirements


def test_unknown_property_is_rejected(atlas):
    with pytest.raises(ValueError):
        parse_intent("solve a linear system", atlas, requirements=["telepathy"])
