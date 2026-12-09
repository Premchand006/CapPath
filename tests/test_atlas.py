import json
import shutil

import pytest

from cappath import AtlasError, load_atlas


def test_atlas_loads_and_is_consistent(atlas):
    assert len(atlas.concepts) >= 10
    assert all(r.status == "candidate" for r in atlas.relations), "AI-curated relations must start as candidates"


def test_every_concept_has_a_realizing_algorithm(atlas):
    for cid in atlas.concepts:
        assert atlas.realized_by.get(cid), f"{cid} has no algorithm"


def test_semantic_subtyping(atlas):
    assert atlas.type_satisfies("magnitude_spectrum", "scored_sequence")
    assert atlas.type_satisfies("frequency_grid", "frequency_axis")
    assert not atlas.type_satisfies("scored_sequence", "magnitude_spectrum")
    assert not atlas.type_satisfies("cross_correlation_sequence", "spectrum_estimate")


def test_fact_closure_forward_and_contrapositive(atlas):
    f = atlas.close_facts({"matrix_spd": True})
    assert f["matrix_symmetric"] and f["matrix_square"] and f["matrix_nonsingular"]
    g = atlas.close_facts({"matrix_symmetric": False})
    assert g["matrix_spd"] is False


def test_fact_implied_requirements(atlas):
    reqs = atlas.expand_requirements(set(), {"large_scale": True, "has_bounds": True})
    assert "memory_scalable" in reqs and "handles_bounds" in reqs


def test_validation_rejects_dangling_reference(tmp_path, atlas):
    src = load_atlas.__globals__["DEFAULT_ATLAS_DIR"]
    for f in src.glob("*.json"):
        shutil.copy(f, tmp_path / f.name)
    p = tmp_path / "10_signal.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["algorithms"][0]["requires"].append("no_such_property")
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(AtlasError, match="no_such_property"):
        load_atlas(tmp_path)
