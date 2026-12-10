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
    first = client.post(route, json=arguments).json()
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
