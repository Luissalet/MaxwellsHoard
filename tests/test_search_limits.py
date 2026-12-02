"""Resource limits for the inverse design grid."""

import pytest

from maxwell import service, studies


@pytest.mark.parametrize("explicit", [False, True])
def test_search_rejects_an_oversized_grid_before_allocating(explicit, tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    p = studies.reference_cases()["convective_wall"]["problem"]
    p["requirements"] = [{"quantity": "max_temperature", "max": 100}]
    max_runs = studies.MAX_RUNS

    def unexpected_allocation(*args, **kwargs):
        pytest.fail("An oversized search tried to allocate its grid")

    if explicit:
        monkeypatch.setattr(studies.itertools, "product", unexpected_allocation)
        parameters = [
            {"path": "thickness", "values": [0.01] * max_runs},
            {"path": "domain.width", "values": [0.1, 0.2]},
        ]
    else:
        monkeypatch.setattr(studies.np, "linspace", unexpected_allocation)
        parameters = [{"path": "thickness", "min": 0.01, "max": 0.02, "steps": max_runs + 1}]
    result = service.study_search(p, parameters, {"quantity": "max_temperature"})
    assert result["status"] == "invalid"
    assert str(max_runs) in result["error"]
    assert not (tmp_path / "records").exists()
