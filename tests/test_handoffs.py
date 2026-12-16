import hashlib

import pytest
from fastapi.testclient import TestClient

from maxwell import handoffs, service
from maxwell.app import app

from test_geometry_import import binary, box


def variant_payload(key, revision, thickness):
    stl = binary(box((0, 0, 0), (10, 7, thickness)))
    return stl, {
        "v": 1, "request_id": key, "flow_id": "fixture",
        "origin": {"uri": "hoard://vulcan/model/plate", "revision": revision, "locator": "variant:plate"},
        "scope": {"sphere": "personal"},
        "project": {"uri": "hoard://atlas/project/example", "revision": "1"},
        "payload": {
            "unit": "mm", "material": "copper", "ambient_c": 23,
            "mesh": {"file": {"uri": "hoard://atlas/file/plate", "revision": revision},
                     "mime": "model/stl", "sha256": hashlib.sha256(stl).hexdigest(), "size_bytes": len(stl)},
        },
    }


def test_receive_geometry_revision_writes_one_native_receipt(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    mesh, arguments = variant_payload("sample-1", "r1", 1)
    monkeypatch.setattr(handoffs, "download_mesh", lambda asset: mesh)
    client = TestClient(app)
    route = "/api/family/from-variant"
    catalogue = client.get("/api/agent/tools").json()
    assert "maxwell_from_variant" in [tool["name"] for tool in catalogue["tools"]]
    wire = client.post("/api/agent/call", json={"tool": "maxwell_from_variant", "arguments": arguments}).json()
    first = wire
    assert first["status"] == "done", first
    assert client.post(route, json=arguments).json() == first
    assert client.get("/api/family/deliveries/sample-1").json() == first
    assert client.post(route, json={**arguments, "flow_id": "changed"}).json()["code"] == "request_mismatch"
    assert len(service.records()) == 1
    record_id = first["result"]["revision"]
    assert client.get("/", params={"record": record_id}).status_code == 200
    record = client.get(f"/api/records/{record_id}").json()
    assert record["input"]["problem"]["domain"]["source_ref"]["revision"] == "r1"
    assert record["output"]["summary"]["max_temperature"] == pytest.approx(23)



@pytest.mark.parametrize(("action", "target", "tool", "kind"), [
    ("dataset", "nightingale", "dataset_from_revision", "dataset"),
    ("enclosure", "shannon", "attach_enclosure", "record"),
])
def test_send_study_persists_confirmed_destination(tmp_path, monkeypatch, action, target, tool, kind):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    model = {"uri": "hoard://vulcan/model/plate", "revision": "r3", "locator": "variant:plate"}
    record_id = service._save("solve", {"problem": {"domain": {"source_ref": model}}}, {
        "physics": "thermal", "summary": {"max_temperature": 41},
    })
    sent = []
    destination = {"uri": f"hoard://{target}/{kind}/example", "revision": "1"}

    def call(app_id, operation, arguments, timeout_s):
        sent.append((app_id, operation, arguments))
        if operation == "atlas_file_upload":
            return {"ok": True, "data": {"file": {"uri": "hoard://atlas/file/measurements", "revision": "1"}}}
        return {"ok": True, "data": {"status": "done", "request_id": arguments["request_id"], "result": destination}}

    monkeypatch.setattr(handoffs, "configure", lambda: None)
    monkeypatch.setattr(handoffs, "call_tool", call)
    body = {"project": {"uri": "hoard://atlas/project/example", "revision": "1"},
            "scope": {"sphere": "personal"}, "design": {"uri": "hoard://shannon/record/draft", "revision": "2"}}
    client = TestClient(app)
    url = f"/api/studies/{record_id}/send/{action}"
    first = client.post(url, json=body).json()
    assert first["result"] == destination
    assert client.post(url, json=body).json() == first
    assert [entry[0] for entry in sent] == (["atlas", target] if action == "dataset" else [target])
    assert sent[-1][:2] == (target, tool)
    payload = sent[-1][2]["payload"]
    if action == "dataset":
        assert payload["row_key"] == "quantity"
        assert payload["table"]["file"]["revision"] == "1"
    else:
        assert payload["model"] == model
        assert payload["study"]["revision"] == record_id
        from maxwell.saved_studies import compare_saved

        assert compare_saved(record_id, record_id)["base"]["designs"] == [destination]
        read = {"tool": "maxwell_records", "arguments": {"record_id": record_id}}
        assert client.post("/api/agent/call", json=read).json()["output"]["summary"]["max_temperature"] == 41
    assert destination["uri"] in client.get(f"/studies/{record_id}").text


def test_download_exact_stl_revision_from_saved_study(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    mesh, args = variant_payload("sample-1", "r1", 1)
    asset = args["payload"]["mesh"]
    record_id = service._save("solve", {"delivery": args}, {"physics": "thermal"})
    seen = []

    def download(requested):
        seen.append(requested.file.revision)
        return mesh if len(seen) == 1 else b"changed"

    monkeypatch.setattr(handoffs, "download_mesh", download)
    client = TestClient(app)
    path = f"/api/records/{record_id}/geometry.stl"
    response = client.get(path)
    assert response.content == mesh and response.headers["content-type"] == "model/stl"
    assert client.get(path).status_code == 409
    assert seen == [asset["file"]["revision"]] * 2


def test_recalculated_study_keeps_project_context_for_direct_send(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    mesh, args = variant_payload("sample-1", "r1", 1)
    args["scope"] = {"sphere": "work", "project": "prototype", "world": "lab"}
    monkeypatch.setattr(handoffs, "download_mesh", lambda asset: mesh)
    client = TestClient(app)
    receipt = client.post("/api/family/from-variant", json=args).json()
    origin = receipt["result"]["revision"]
    problem = client.get(f"/api/records/{origin}").json()["editable_problem"]
    problem["name"] = "Updated sample plate"
    current = client.post("/api/solve", json={"problem": problem, "field": False}).json()["record_id"]
    assert client.get(f"/api/records/{current}/geometry.stl").content == mesh
    calls = []

    def call(app_id, operation, arguments, timeout_s):
        if operation == "atlas_file_upload":
            return {"ok": True, "data": {"file": {"uri": "hoard://atlas/file/measurements", "revision": "1"}}}
        calls.append(arguments)
        return {"ok": True, "data": {"status": "done", "request_id": arguments["request_id"],
                                     "result": {"uri": "hoard://nightingale/dataset/measurements", "revision": "1"}}}

    monkeypatch.setattr(handoffs, "call_tool", call)
    response = client.post(f"/api/studies/{current}/send/dataset", json={}).json()
    assert response["status"] == "done"
    assert calls[0]["project"] == args["project"]
    assert calls[0]["scope"] == args["scope"]


def test_send_comparison_as_dataset_preserves_units_revisions_and_receipt(tmp_path, monkeypatch):
    import base64
    import csv
    import io

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    context = {"project": {"uri": "hoard://atlas/project/example", "revision": "1"}, "scope": {"sphere": "work"}}
    base, candidate = [service._save("solve", {"problem": {"project_context": context, "domain": {"source_ref": {
        "uri": "hoard://vulcan/model/plate", "revision": revision,
    }}}}, {"physics": "thermal", "summary": {"max_temperature": value}})
        for revision, value in (("r1", 25), ("r2", 28))]
    calls = []

    def call(app_id, operation, arguments, timeout_s):
        calls.append((operation, arguments))
        if operation == "atlas_file_upload":
            return {"ok": True, "data": {"file": {"uri": "hoard://atlas/file/comparison", "revision": "uploaded"}}}
        return {"ok": True, "data": {"status": "done", "request_id": arguments["request_id"],
                                     "result": {"uri": "hoard://nightingale/dataset/comparison", "revision": "1"}}}

    monkeypatch.setattr(handoffs, "call_tool", call)
    args = {"base_id": base, "candidate_id": candidate}
    client = TestClient(app)
    path = "/api/studies/comparison/dataset"
    receipt = client.post(path, json=args).json()
    assert receipt["status"] == "done" and client.post(path, json=args).json() == receipt
    assert [op for op, _ in calls] == ["atlas_file_upload", "dataset_from_revision"]
    table = base64.b64decode(calls[0][1]["data"]).decode()
    row = list(csv.DictReader(io.StringIO(table)))[0]
    assert (row["unit"], row["base"], row["candidate"], row["delta"]) == ("°C", "25", "28", "3")
    assert (row["base_geometry_revision"], row["candidate_geometry_revision"]) == ("r1", "r2")
    assert calls[1][1]["payload"]["row_key"] == "quantity"
    assert receipt["result"]["uri"] in client.get("/studies/compare", params={"base": base, "candidate": candidate}).text


def test_study_report_download_matches_saved_project_file(tmp_path, monkeypatch):
    import base64

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    context = {"project": {"uri": "hoard://atlas/project/example", "revision": "1"}, "scope": {"sphere": "work"}}
    inputs = {"problem": {"name": "Sample plate", "project_context": context, "domain": {"source_ref": {
        "uri": "hoard://vulcan/model/plate", "revision": "r3",
    }}}}
    record_id = service._save("solve", inputs, {"physics": "thermal", "summary": {"max_temperature": 41}})
    received = []

    def upload(app_id, operation, arguments, timeout_s):
        assert (app_id, operation) == ("atlas", "atlas_file_upload")
        received.append(base64.b64decode(arguments["data"]))
        return {"ok": True, "data": {"file": {"uri": "hoard://atlas/file/report", "revision": "file-r1"}}}

    monkeypatch.setattr(handoffs, "call_tool", upload)
    client = TestClient(app, headers={"Accept-Language": "es"})
    download = client.get(f"/api/records/{record_id}/report.md")
    assert download.headers["content-type"].startswith("text/markdown")
    assert "| Temperatura máxima | 41 | °C |" in download.text and "r3" in download.text
    url = f"/api/studies/{record_id}/send/report"
    first = client.post(url, json={}).json()
    assert first["result"]["uri"] == "hoard://atlas/file/report"
    assert client.post(url, json={}).json() == first
    assert received == [download.content]
    assert first["result"]["uri"] in client.get(f"/studies/{record_id}").text


def test_refinement_csv_is_the_same_locally_and_in_the_dataset(tmp_path, monkeypatch):
    import base64
    import csv
    import io

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    problem = service.example("board_ventilation")["problem"]
    problem["project_context"] = {"project": {"uri": "hoard://atlas/project/example", "revision": "1"},
                                  "scope": {"sphere": "work"}}
    study = service.study_refinement(problem, levels=(.5, 1))
    record_id = study["record_id"]
    captured = []

    def upload(app_id, operation, arguments, timeout_s):
        if operation == "atlas_file_upload":
            captured.append(base64.b64decode(arguments["data"]))
            return {"ok": True, "data": {"file": {"uri": "hoard://atlas/file/mesh", "revision": "1"}}}
        captured.append(arguments["payload"]["row_key"])
        return {"ok": True, "data": {"status": "done", "request_id": arguments["request_id"],
                                     "result": {"uri": "hoard://nightingale/dataset/mesh", "revision": "1"}}}

    monkeypatch.setattr(handoffs, "call_tool", upload)
    client = TestClient(app)
    download = client.get(f"/api/records/{record_id}/refinement.csv")
    sent = client.post(f"/api/studies/{record_id}/send/dataset", json={}).json()
    assert sent["status"] == "done" and captured == [download.content, "sample"]
    rows = list(csv.DictReader(io.StringIO(download.text)))
    assert [float(row["refinement_factor"]) for row in rows] == [.5, 1]
    assert len({row["sample"] for row in rows}) == 2
    assert {row["unit"] for row in rows} == {"°C"}
    assert float(rows[1]["mesh_size_m"]) < float(rows[0]["mesh_size_m"])


def test_project_picker_returns_atlas_reference_and_scope(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    queries = []

    def catalogue(app_id, operation, arguments, timeout_s):
        queries.append((app_id, operation, arguments))
        return {"ok": True, "data": {"projects": [
            {"id": "sample", "name": "Sample project", "created": 123.5, "sphere": "work", "path": "omitted"},
        ]}}

    monkeypatch.setattr(handoffs, "call_tool", catalogue)
    response = TestClient(app).get("/api/studies/projects", params={"q": "sample"})
    assert queries == [("atlas", "atlas_projects", {"query": "sample", "state": "active"})]
    assert response.json() == {"ok": True, "projects": [{
        "name": "Sample project", "project": {"uri": "hoard://atlas/project/sample", "revision": "123.5"},
        "scope": {"sphere": "work"},
    }]}
