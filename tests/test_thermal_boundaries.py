"""Fixed temperature boundary conditions."""

import pytest

from maxwell import service, studies


@pytest.mark.parametrize("reverse", [False, True])
def test_conflicting_fixed_temperature_segments_are_rejected(reverse):
    p = studies.reference_cases()["convective_wall"]["problem"]
    height = p["domain"]["height"]
    p["boundary"] = [
        {"edge": "left", "type": "temperature", "value": 20, "label": "cold"},
        {"edge": "left", "type": "temperature", "value": 80, "label": "hot", "to": height / 2},
    ]
    if reverse:
        p["boundary"].reverse()
    result = service.solve(p, save=False, field=False)
    assert result["status"] == "needs-input"
    assert "cold" in result["error"] and "hot" in result["error"]
    assert result["questions"]


@pytest.mark.parametrize(("start_fraction", "temperature"), [(0.5, 80), (0, 20)])
def test_touching_or_consistent_temperature_segments_can_be_solved(start_fraction, temperature):
    p = studies.reference_cases()["convective_wall"]["problem"]
    height = p["domain"]["height"]
    p["boundary"] = [
        {"edge": "left", "type": "temperature", "value": 20, "to": height / 2},
        {"edge": "left", "type": "temperature", "value": temperature, "from": height * start_fraction},
    ]
    assert service.solve(p, save=False, field=False)["status"] == "solved"
