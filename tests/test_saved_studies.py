from fastapi import FastAPI
from fastapi.testclient import TestClient

from maxwell import service
from maxwell.saved_studies_ui import install_saved_studies


def test_compare_saved_solves_without_recomputing(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    first = service._save("solve", {"problem": {"name": "Baseline", "domain": {"source_ref": {"uri": "hoard://vulcan/model/plate", "revision": "r1"}}}}, {
        "physics": "thermal", "summary": {"max_temperature": 30, "region_avg_temperature": {"core": 25}},
    })
    second = service._save("solve", {"problem": {"name": "Candidate", "domain": {"source_ref": {"uri": "hoard://vulcan/model/plate", "revision": "r2"}}}}, {
        "physics": "thermal", "summary": {"max_temperature": 24, "region_avg_temperature": {"core": 23}},
    })
    elastic = service._save("solve", {"problem": {"name": "Different physics"}}, {
        "physics": "elastic", "summary": {"max_displacement": 0.001},
    })

    app = FastAPI()
    install_saved_studies(app)
    client = TestClient(app)
    params = {"base": first, "candidate": second}
    response = client.get("/api/studies/compare", params=params)
    assert response.status_code == 200
    assert [response.json()[key]["geometry"]["revision"] for key in params] == ["r1", "r2"]
    assert {row["quantity"]: (row["delta"], row["unit"]) for row in response.json()["metrics"]} == {
        "max_temperature": (-6, "°C"), "region_avg_temperature:core": (-2, "°C"),
    }
    assert client.get("/api/studies/compare", params={**params, "candidate": elastic}).status_code == 422
    response = client.get("/studies/compare", params=params, headers={"Accept-Language": "es"})
    assert response.status_code == 200
    assert "Temperatura máxima" in response.text and "-6 °C" in response.text
    assert len(service.records()) == 3



def test_download_comparison_as_csv(tmp_path, monkeypatch):
    import csv
    import io

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    base, candidate = [service._save("solve", {}, {
        "physics": "elastic", "summary": {"mass": value},
    }) for value in (0.25, 0.125)]
    app = FastAPI()
    install_saved_studies(app)
    response = TestClient(app).get("/api/studies/compare.csv", params={"base": base, "candidate": candidate})

    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert list(csv.DictReader(io.StringIO(response.text))) == [{
        "quantity": "mass", "unit": "kg", "base": "0.25", "candidate": "0.125",
        "delta": "-0.125", "base_id": base, "candidate_id": candidate,
    }]


def test_family_address_opens_detail_and_resolves_related(tmp_path, monkeypatch):
    from maxwell import family
    from maxwell.hoard_link import fam_related

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    record_id = service._save("solve", {"problem": {"name": "Bracket study"}}, {"physics": "elastic"})
    calls = []

    def related(**arguments):
        calls.append(arguments)
        return {"ok": True, "items": []}

    monkeypatch.setattr(fam_related, "related", related)
    app = FastAPI()
    app.include_router(family.router)
    install_saved_studies(app)
    client = TestClient(app)
    address = f"hoard://maxwell/record/{record_id}"
    display = client.get(f"/studies/{record_id}", params={"arrival": "family"})
    assert display.status_code == 200 and address in display.text
    assert "data-hoard-arrived" in display.text
    related = client.get(fam_related.RELATED_PATH, params={"uri": address})
    assert related.json()["ok"] and not related.json()["items"]
    assert [call["uri"] for call in calls] == [address]
    assert [call["title"] for call in calls] == ["Bracket study"]
    assert client.get("/studies/missing").status_code == 404


def test_publish_saved_study_sends_summary_and_stable_address(tmp_path, monkeypatch):
    from maxwell import family

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    record_id = service._save("solve", {"problem": {"name": "Sample plate", "internal_parameter": "private input"}}, {
        "physics": "thermal", "summary": {"max_temperature": 31},
    })
    sent = []

    def remember(item, *, idempotency_key, timeout_s):
        sent.append((item, idempotency_key))
        return {"ok": True}

    monkeypatch.setattr(family.hub, "configure", lambda *args: None)
    monkeypatch.setattr(family.fam_know, "remember", remember)
    app = FastAPI()
    app.include_router(family.router)
    response = TestClient(app).post(f"/api/studies/{record_id}/publish")
    assert response.json()["ok"]
    item, key = sent[0]
    assert item["uri"] == key == response.json()["uri"]
    assert item["text"] == "Maximum temperature: 31 °C"
    assert "private input" not in repr(item)


def test_replay_saved_solve_restores_field_without_duplicate(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    problem = service.example("board_ventilation")["problem"]
    original = service.solve(problem, refine=0.5, field=False)
    client = TestClient(app)
    replayed = client.post(f'/api/records/{original["record_id"]}/replay', json={"field": True}).json()
    assert replayed["replayed"] and replayed["record_id"] == original["record_id"]
    assert replayed["mesh"] == original["mesh"]
    assert replayed["field"]["values"]["temperature"]
    assert len(service.records()) == 1


def test_thermal_case_adds_a_load_and_saves_a_link_to_its_baseline(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    problem = service.example("board_ventilation")["problem"]
    problem["project_context"] = {"project": {"uri": "hoard://atlas/project/example", "revision": "1"},
                                  "scope": {"sphere": "work"}}
    base = service.solve(problem, refine=.5, field=False)
    client = TestClient(app)
    url = f'/api/records/{base["record_id"]}/thermal-case'
    response = client.post(url, json={"power_w": 2, "area_mm": {"x0": 60, "y0": 40, "x1": 80, "y1": 60}})
    candidate = response.json()
    assert response.status_code == 200 and candidate["base_id"] == base["record_id"]
    assert candidate["summary"]["max_temperature"] > base["summary"]["max_temperature"]
    saved = service.record(candidate["record_id"])["input"]["problem"]
    assert saved["derived_from"]["uri"] == service.item_uri("record", base["record_id"])
    assert saved["project_context"] == problem["project_context"]
    assert saved["regions"][-1] == {"id": "added-heat", "power": 2, "x0": .06, "y0": .04, "x1": .08, "y1": .06}
    assert service.record(base["record_id"])["input"]["problem"] == problem


def test_comparison_picker_keeps_the_parent_outside_recent_results(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    base = service._save("solve", {"problem": {"name": "Older plate"}}, {"physics": "thermal"})
    candidate = service._save("solve", {"problem": {"name": "Loaded plate", "derived_from": {"id": base}}},
                              {"physics": "thermal"})
    other = service._save("solve", {"problem": {"name": "Bracket"}}, {"physics": "elastic"})
    recent = [row for row in service.records() if row["id"] != base]
    recent.sort(key=lambda row: row["id"] != candidate)
    monkeypatch.setattr(service, "records", lambda: recent)
    client = TestClient(app)
    for params in ({}, {"base": base}):
        body = client.get("/studies", params=params).text
        base_form, candidate_form = body.split('<select name="candidate">', 1)
        assert f'value="{base}" data-physics="thermal" selected' in base_form
        assert f'value="{candidate}" data-physics="thermal" selected' in candidate_form
        assert f'value="{other}" data-physics="elastic" hidden disabled' in candidate_form


def test_solve_saved_variant_uses_recorded_changes_and_mesh(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    example = service.example("bracket")
    variants = example["variants"][:2]
    base = service.study_compare(example["problem"], variants, refine=.5)
    client = TestClient(app)
    response = client.post(f'/api/records/{base["record_id"]}/variant-solve', json={"variant_id": 1})
    assert response.status_code == 200
    output = response.json()
    record = service.record(output["record_id"])
    assert record["input"]["problem"]["thickness"] == variants[1]["changes"]["thickness"]
    assert record["input"]["problem"]["from_study"]["uri"] == service.item_uri("record", base["record_id"])
    assert output["mesh"] == base["variants"][1]["mesh"]


def test_elastic_case_adds_edge_force_and_preserves_supports(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    problem = service.example("bracket")["problem"]
    base = service.solve(problem, refine=.5, field=False)
    client = TestClient(app)
    url = f'/api/records/{base["record_id"]}/elastic-case'
    response = client.post(url, json={"edge": "right", "fy": -90, "from_mm": 30, "to_mm": 60})
    assert response.status_code == 200
    output = response.json()
    assert output["summary"]["max_displacement"] > base["summary"]["max_displacement"]
    saved = service.record(output["record_id"])["input"]["problem"]
    assert saved["derived_from"]["id"] == base["record_id"]
    assert saved["boundary"][:-1] == problem["boundary"]
    assert (saved["boundary"][-1]["from"], saved["boundary"][-1]["to"], saved["boundary"][-1]["fy"]) == (.03, .06, -90)


def test_power_sweep_saves_one_study_with_ordered_powers_and_temperatures(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    problem = service.example("board_ventilation")["problem"]
    base = service.solve(problem, refine=.5, field=False)
    client = TestClient(app, headers={"Accept-Language": "es"})
    response = client.post(f'/api/records/{base["record_id"]}/power-sweep', json={"powers_w": [0, 1, 2]})
    assert response.status_code == 200
    output = response.json()
    temperatures = [row["summary"]["max_temperature"] for row in output["variants"]]
    assert temperatures[0] < temperatures[1] < temperatures[2]
    record = service.record(output["record_id"])
    assert record["input"]["problem"]["power_sweep"]["base_id"] == base["record_id"]
    assert len(service.records()) == 2
    assert "Barrido de potencia térmica" in client.get(f'/studies/{output["record_id"]}').text


def test_comparison_identifies_physical_input_changes_by_region(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    output = {"physics": "thermal", "summary": {"max_temperature": 25}}
    base = service._save("solve", {"problem": {"name": "Old case", "regions": [
        {"id": "cpu", "power": 3}, {"id": "regulator", "power": 2},
    ]}, "refine": 1.0}, output)
    candidate = service._save("solve", {"problem": {"name": "New case", "regions": [
        {"id": "regulator", "power": 2}, {"id": "cpu", "power": 4},
    ]}, "refine": 2.0}, output)
    client = TestClient(app, headers={"Accept-Language": "es"})
    params = {"base": base, "candidate": candidate}
    changes = client.get("/api/studies/compare", params=params).json()["input_changes"]
    assert {row["path"]: (row["base"], row["candidate"]) for row in changes} == {
        "regions.cpu.power": (3, 4), "refine": (1.0, 2.0),
    }
    page = client.get("/studies/compare", params=params)
    assert "Cambios en la entrada (2)" in page.text and "regions.cpu.power" in page.text


def test_saved_comparison_has_a_stable_address_and_its_own_results(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    base, candidate = [service._save("solve", {"problem": {"name": "Sample plate", "thickness": thickness}}, {
        "physics": "thermal", "summary": {"max_temperature": peak},
    }) for thickness, peak in ((.001, 25), (.002, 22))]
    client = TestClient(app, headers={"Accept-Language": "es"})
    params = {"base": base, "candidate": candidate}
    dst = "/api/studies/compare/save"
    first = client.post(dst, json=params).json()
    assert client.post(dst, json=params).json() == first
    assert len(service.records()) == 3
    assert first["uri"] == service.item_uri("record", first["id"])
    direct = client.get("/", params={"record": first["id"]})
    assert direct.status_code == 200 and direct.history
    assert "Cambios en la entrada (1)" in direct.text and "-3 °C" in direct.text
    report = client.get(f'/api/records/{first["id"]}/report.md')
    assert "| Temperatura máxima | 25 | 22 | -3 | °C |" in report.text


def test_mesh_study_from_saved_solve_preserves_origin_and_levels(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    problem = service.example("board_ventilation")["problem"]
    base = service.solve(problem, refine=.5, field=False)
    client = TestClient(app, headers={"Accept-Language": "es"})
    response = client.post(f'/api/records/{base["record_id"]}/mesh-study', json={})
    assert response.status_code == 200
    output = response.json()
    assert [level["refine"] for level in output["levels"]] == [.5, 1, 2]
    record = service.record(output["record_id"])
    assert record["input"]["problem"]["refinement_source"]["id"] == base["record_id"]
    assert service.record(base["record_id"])["input"]["problem"] == problem
    page = client.get(f'/studies/{output["record_id"]}').text
    assert "Variación final" in page and "Temperatura máxima" in page and base["record_id"] in page
