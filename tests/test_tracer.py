from cappath import parse_intent, trace
from cappath.model import GapKind, Truth, TraceStatus
from cappath.tracer import complete_pipeline


def run(atlas, text, **kw):
    return trace(atlas, parse_intent(text, atlas, **kw))


def by_core(report, api):
    return next(t for t in report.traces() if t.core_api == api)


def test_unresolved_requirement_is_never_recommended(atlas):
    r = run(atlas, "Find the global minimum of a non-convex function with many local minima within bounds")
    de = by_core(r, "scipy.optimize.differential_evolution")
    assert de.status is TraceStatus.UNRESOLVED
    assert any(c.prop == "global_optimum" and c.truth is Truth.UNRESOLVED for c in de.checks)
    assert r.recommended() == []
    assert r.gap.kind is GapKind.EVIDENCE


def test_requirement_conflict_is_distinguished_from_missing_implementation(atlas):
    conflict = run(atlas, "Filter a streaming signal in real time with zero phase shift")
    assert conflict.gap.kind is GapKind.CONFLICT
    drops = {r.drop: r.enables for r in conflict.gap.relaxations}
    assert any("scipy.signal.sosfiltfilt" in e for e in drops[("causal", "streaming")])
    assert any("scipy.signal.sosfilt" in e for e in drops[("zero_phase",)])

    missing = run(atlas, "Interpolate data points with a twice differentiable curve that is also monotone with no overshoot")
    assert missing.gap.kind is GapKind.IMPLEMENTATION
    assert {r.drop for r in missing.gap.relaxations} == {("c2_continuous",), ("shape_preserving",)}


def test_violation_is_attributed_to_the_responsible_step(atlas):
    r = run(atlas, "Low-pass filter a real-time stream of samples arriving in chunks")
    ff = by_core(r, "scipy.signal.sosfiltfilt")
    assert ff.status is TraceStatus.CONTRADICTED
    causal = next(c for c in ff.checks if c.prop == "causal")
    assert "api scipy.signal.sosfiltfilt" in causal.sources


def test_substrate_requirement_prunes_glue_from_other_platforms(atlas):
    r = run(atlas, "Estimate the dominant frequency of vibration data on a Cortex-M microcontroller")
    arm = by_core(r, "arm_rfft_fast_f32")
    assert arm.status in (TraceStatus.ESTABLISHED, TraceStatus.CONDITIONAL)
    assert all(atlas.apis[s].language in ("c", "any") for s in arm.api_ids)
    assert by_core(r, "numpy.fft.rfft").status is TraceStatus.CONTRADICTED


def test_conditions_propagate_forward_through_a_pipeline(atlas):
    # The user's matrix is not square, but the normal-equations step produces a square system,
    # so the solver's matrix_square guard is established for *its* input.
    r = run(atlas, "least squares solution of an overdetermined system")
    ne = next(t for t in r.traces() if t.algorithm_id == "alg.normal_equations")
    sq = next(c for c in ne.checks if c.prop == "matrix_square")
    assert sq.truth is Truth.ESTABLISHED
    assert ne.api_ids == ["python:form-normal-equations", "numpy.linalg.solve"]


def test_semantic_types_block_meaning_mismatch(atlas):
    # A cross-correlation peak cannot be turned into a dominant *frequency*, even though both are arrays.
    core = atlas.apis["scipy.signal.correlate"]
    assert complete_pipeline(atlas, core, ["signal_pair"], ["dominant_frequency"], {}, {}, True, [0]) is None
    assert complete_pipeline(atlas, core, ["signal_pair"], ["time_delay"], {}, {}, True, [0]) is not None


def test_coverage_gap_for_unindexed_request(atlas):
    r = run(atlas, "Sort a list of customer records by date")
    assert r.gap.kind is GapKind.COVERAGE and r.recommended() == []


def test_unstated_assumptions_make_a_trace_conditional_not_established(atlas):
    r = run(atlas, "Interpolate between data points with no overshoot")
    pchip = by_core(r, "scipy.interpolate.PchipInterpolator")
    assert pchip.status is TraceStatus.CONDITIONAL
    assert any(c.prop == "sorted_x" and c.truth is Truth.UNRESOLVED for c in pchip.checks)
    r2 = run(atlas, "Interpolate between sorted data points with no overshoot")
    assert by_core(r2, "scipy.interpolate.PchipInterpolator").status is TraceStatus.ESTABLISHED


def test_m2_ablation_checks_nothing(atlas):
    r = trace(atlas, parse_intent("Filter a streaming signal in real time with zero phase shift", atlas), check_conditions=False)
    assert all(t.status is TraceStatus.UNCHECKED for t in r.traces())
    assert r.gap.kind is GapKind.NONE
