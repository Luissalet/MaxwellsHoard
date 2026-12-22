"""Questions other apps ask about a part, studies as things, every tool over HTTP and the live solve that saves nothing."""
import base64
import struct
import zlib

import numpy as np
import pytest
from fastapi.testclient import TestClient

from maxwell import asks, examples, pictures, service
from maxwell.app import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path / "data"))


def plate(path, w=80, h=40, t=4, slope=0):
    v = [(x, y, z) for z in (0, t) for y in (0, h) for x in (0, w - (slope if z else 0))]
    triangles = []
    for a, b, c, e in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        triangles += [(v[a], v[c], v[b]), (v[a], v[e], v[c])]
    path.write_bytes(b"\0" * 80 + struct.pack("<I", len(triangles)) + b"".join(struct.pack("<12fH", 0, 0, 0, *(n for p in tri for n in p), 0) for tri in triangles))
    return str(path)


def test_a_part_says_whether_it_stands_the_heat(tmp_path):
    part = plate(tmp_path / "tapa.stl")
    good = asks.stands_heat(part, 1, "petg")
    # A uniform plate in still air: T = 25 + P / (2 h A).
    assert good["summary"]["max_temperature"] == pytest.approx(25 + 1 / (2 * 8 * .08 * .04), rel=1e-3)
    assert good["answer"]["verdict"] == "yes" and "1 W" in good["answer"]["text"]["es"] and "45 °C" in good["answer"]["text"]["es"]
    most = float(good["answer"]["facts"][0]["value"].split()[0])
    assert asks.stands_heat(part, most * 1.1, "petg")["answer"]["verdict"] == "no"
    assert asks.stands_heat(part, most * .95, "petg")["answer"]["verdict"] == "partly"
    assert asks.stands_heat(part, 5, "aluminium")["answer"]["verdict"] == "yes"
    record = service.record(good["record_id"])
    assert record["name"] == "tapa, 1 W" and record["uri"] == good["uri"]


def test_a_part_says_whether_it_holds_the_weight(tmp_path):
    part = plate(tmp_path / "brazo.stl", 100, 20, 5)
    held = asks.holds_weight(part, 2, "petg", about="hoard://vulcan/model/brazo")
    assert held["answer"]["verdict"] == "yes" and "2 kg" in held["answer"]["text"]["es"]
    # Beam bending: P L^3 / 3 E I, with I of 5 x 20 mm.
    bend = 2 * 9.81 * .1 ** 3 / (3 * 2.1e9 * .005 * .02 ** 3 / 12)
    assert held["summary"]["max_displacement"] == pytest.approx(bend, rel=.08)
    assert asks.holds_weight(part, 200, "petg")["answer"]["verdict"] == "no"
    assert service.record(held["record_id"])["input"]["problem"]["domain"]["source_uri"] == "hoard://vulcan/model/brazo"
    assert client.get("/api/family/things", params={"kind": "record"}).json()["things"]


def test_a_part_that_is_not_a_plate_gets_no_invented_answer(tmp_path):
    answer = asks.stands_heat(plate(tmp_path / "cuña.stl", slope=20), 5)
    assert answer["answer"]["verdict"] == "unknown" and "placa" in answer["answer"]["text"]["es"] and "record_id" not in answer
    assert asks.holds_weight(plate(tmp_path / "a.stl"), 0)["answer"]["verdict"] == "unknown"
    assert asks.stands_heat(plate(tmp_path / "b.stl"), 5, "cartón")["answer"]["verdict"] == "unknown"


def test_every_tool_of_the_bridge_answers_over_http(tmp_path):
    from maxwell import mcp_server
    names = {tool["name"]: tool for tool in client.get("/api/agent/tools").json()["tools"]}
    assert {name for name in vars(mcp_server) if name.startswith("maxwell_")} <= set(names)
    assert names["maxwell_stands_heat"]["inputSchema"]["required"] == ["path", "power_w"]
    assert names["maxwell_materials"]["annotations"]["readOnlyHint"] is True
    call = lambda name, arguments: client.post("/api/agent/call", json={"name": name, "arguments": arguments})
    assert call("maxwell_stands_heat", {"path": plate(tmp_path / "p.stl"), "power_w": 1}).json()["answer"]["verdict"] == "yes"
    assert {row["id"] for row in call("maxwell_materials", {}).json()} >= {"petg", "pla", "steel_s235"}
    assert call("maxwell_solve", {}).status_code == 422


def test_a_live_solve_saves_nothing_and_a_kept_one_has_its_picture():
    problem = examples.get("bracket")["problem"]
    live = client.post("/api/solve", json={"problem": problem, "save": False}).json()
    assert live["status"] == "solved" and "record_id" not in live and not service.records()
    kept = client.post("/api/solve", json={"problem": problem}).json()
    picture = client.get(f"/api/records/{kept['record_id']}/field.png")
    assert picture.headers["content-type"] == "image/png" and picture.content[:8] == b"\x89PNG\r\n\x1a\n"
    uri = service.item_uri("record", kept["record_id"])
    shown = client.get("/api/family/things/preview", params={"uri": uri}).json()["blocks"]
    assert shown[0]["as"] == "image" and {item["label"]["es"] for item in shown[1]["items"]} >= {"Requisitos", "Masa"}
    assert "Masa" in client.get("/api/family/material", params={"uri": uri, "type": "text/markdown"}).json()["text"]


def test_the_picture_puts_each_value_in_its_place():
    x, y = np.meshgrid(np.linspace(0, .2, 5), np.linspace(0, .1, 3))
    field = {"x": x.ravel().tolist(), "y": y.ravel().tolist(), "values": {"temperature": (x.ravel() * 100).tolist()}, "width": .2, "height": .1,
             "regions": [{"id": "hole", "x0": .15, "y0": .05, "x1": .2, "y1": .1, "void": True}]}
    data = pictures.field_png(field, width=40)
    size = struct.unpack(">II", data[16:24])
    start = data.index(b"IDAT")
    raw = np.frombuffer(zlib.decompress(data[start + 4:start + 4 + struct.unpack(">I", data[start - 4:start])[0]]), np.uint8).reshape(size[1], -1)[:, 1:].reshape(size[1], size[0], 4)
    assert size == (40, 24)
    assert raw[-1, 0, :3].sum() < 60 and raw[-1, -1, :3].sum() > 600
    assert raw[2, -2, 3] == 0 and raw[-2, -2, 3] == 255


def test_the_memory_is_not_asked_about_a_private_study(tmp_path, monkeypatch):
    from maxwell import family
    problem = {**examples.get("bracket")["problem"], "private": True}
    record = client.post("/api/solve", json={"problem": problem}).json()["record_id"]
    asked = []
    monkeypatch.setattr(family.fam_known, "known", lambda **body: asked.append(body) or {"ok": True, "items": []})
    ask = lambda uri: client.post("/api/family/known", json={"uri": uri, "title": "Study"}).json()
    assert ask(service.item_uri("record", record)) == {"ok": False, "reason": "declined"} and not asked
    assert ask("hoard://maxwell/example/bracket")["ok"] and len(asked) == 1
