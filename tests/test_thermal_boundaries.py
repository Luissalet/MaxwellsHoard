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


def _notched_wall(reverse=False):
    problem = studies.reference_cases()["convective_wall"]["problem"]
    width = problem["domain"]["width"]
    height = problem["domain"]["height"]
    problem["regions"] = [
        {"id": "notch", "void": True, "x0": 0, "x1": width / 4,
         "y0": height * 0.4, "y1": height * 0.6}
    ]
    problem["boundary"] = [
        {"edge": "left", "type": "temperature", "value": 20, "label": "cold", "to": height * 0.6},
        {"edge": "left", "type": "temperature", "value": 80, "label": "hot", "from": height * 0.4},
    ]
    if reverse:
        problem["boundary"].reverse()
    return problem


@pytest.mark.parametrize("reverse", [False, True])
def test_temperature_overlap_entirely_in_a_void_can_be_solved(reverse):
    problem = _notched_wall(reverse)
    result = service.solve(problem, save=False, field=False)
    assert result["status"] == "solved"
    assert result["summary"]["min_temperature"] == pytest.approx(20)
    assert result["summary"]["max_temperature"] == pytest.approx(80)
    assert service.check(problem)["status"] == "valid"


def test_replacing_part_of_the_void_restores_the_conflict():
    problem = _notched_wall()
    notch = problem["regions"][0]
    problem["regions"].append({
        **notch, "id": "insert", "void": False, "material": problem["material"],
        "y1": (notch["y0"] + notch["y1"]) / 2,
    })
    result = service.solve(problem, save=False, field=False)
    assert result["status"] == "needs-input"
    assert "overlap" in result["error"] and result["questions"]


def test_http_temperature_conflict_uses_the_preferred_language(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    from maxwell.app import app
    problem = _notched_wall()
    problem["regions"] = []
    with TestClient(app) as client:
        for path, status in (("/api/check", 200), ("/api/solve", 422)):
            for language, overlap, question in (
                ("en-GB", "overlap on the left edge", "Which temperature"),
                ("en;q=0.4, es-ES;q=0.9", "se solapan en el borde izquierdo", "¿Qué temperatura"),
                ("fr-FR, es;q=0, en;q=0.1", "overlap on the left edge", "Which temperature"),
            ):
                response = client.post(path, json={"problem": problem}, headers={"Accept-Language": language})
                assert response.status_code == status
                payload = response.json()
                detail = payload.get("detail", payload)
                assert detail["status"] == "needs-input"
                assert overlap in detail["error"]
                assert all(label in detail["error"] for label in ("cold", "hot", "20 °C", "80 °C"))
                assert detail["questions"][0].startswith(question)
    assert not (tmp_path / "records").exists()
