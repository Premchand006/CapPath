import pytest

from cappath.bench import check_tasks, evaluate, load_tasks
from cappath.verify import verify_symbols


def test_pilot_tasks_reference_real_atlas_ids(atlas):
    assert check_tasks(load_tasks(), atlas) == []


def test_m3_regression_on_pilot(atlas):
    """Regression guard only: the pilot is author-drafted, so this checks the pipeline still behaves
    as designed. It is not evidence that the method beats the baselines."""
    summary, _ = evaluate(atlas, load_tasks(), systems=("M3",))
    m = summary["M3"]
    assert m["success@k"][0] == 1.0
    assert m["cvr"][0] == 0.0
    assert m["gap_type_acc"][0] == 1.0
    assert m["false_abstain"][0] == 0.0


def test_python_symbols_exist_in_installed_libraries(atlas):
    pytest.importorskip("scipy")
    missing = [r for r in verify_symbols(atlas) if r.status == "missing"]
    assert missing == [], missing
