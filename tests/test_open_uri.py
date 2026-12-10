"""Family addresses in the local API and in the Hub resolver."""
from __future__ import annotations

import importlib
import json
import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
HUB = Path(os.environ.get("HOARD_HUB_DIR") or ROOT.parent / "Hoard Hub")
RECORD = "20260102-030405-solve-0a1b2c3d-00112233445566778899aabbccddeeff"

# (uri, path expected under the app's address)
CASES = [
    (f"hoard://maxwell/record/{RECORD}", f"/?record={RECORD}"),
    ("hoard://maxwell/record/a%20b", "/?record=a%20b"),
    ("hoard://maxwell/example/bracket", "/?example=bracket"),
    ("hoard://maxwell/reference/heated_plate", "/?reference=heated_plate"),
]
NOT_LINKED = ["hoard://maxwell/draft/first"]

RESOLVER = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from hoard_link.hub.open_uri import declared_patterns, resolve
data = json.loads(sys.stdin.read())
family = data["manifest"].get("x-family") or {}
patterns, errors = declared_patterns(family)
apps = [{"id": data["manifest"]["id"], "name": data["manifest"]["name"], "url": "http://app.test", "state": "running",
         "launchable": True, "family": family}]
print(json.dumps({"patterns": len(patterns), "errors": errors,
                  "results": [resolve(c[0], c[1], apps) for c in data["cases"]]}))
'''


def _manifest() -> dict:
    return json.loads((ROOT / "faustus-plugin.json").read_text(encoding="utf-8"))


def _hub_resolve(tmp_path: Path, cases: list) -> dict:
    python = next((HUB / rel for rel in (".venv/Scripts/python.exe", ".venv/bin/python", "venv/Scripts/python.exe",
                                         "venv/bin/python") if (HUB / rel).is_file()), None)
    if python is None or not (HUB / "hoard_link" / "hub" / "open_uri.py").is_file():
        pytest.skip("the Hub repository (with its venv) is not next to this one; set HOARD_HUB_DIR")
    script = tmp_path / "resolve_with_hub.py"
    script.write_text(RESOLVER, encoding="utf-8")
    out = subprocess.run([str(python), str(script), str(HUB)], input=json.dumps({"manifest": _manifest(), "cases": cases}),
                         capture_output=True, text=True, timeout=120, cwd=str(tmp_path))
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_manifest_declares_open_patterns():
    declared = _manifest()["x-family"]["open"]
    assert [(row["uri"], row["path"]) for row in declared] == [
        (f"hoard://maxwell/{kind}/{{id}}", f"/?{kind}={{id}}")
        for kind in ("record", "example", "reference")
    ]


def test_each_item_uri_opens_its_page(tmp_path):
    answer = _hub_resolve(tmp_path, [[u, None] for u, _ in CASES] + [[u, None] for u in NOT_LINKED])
    assert answer["errors"] == [] and answer["patterns"] == 3
    results = answer["results"]
    for (uri, path), res in zip(CASES, results):
        assert res["ok"] and res["exact"], (uri, res)
        assert res["url"] == "http://app.test" + path, (uri, res["url"])
    for uri, res in zip(NOT_LINKED, results[len(CASES):]):
        assert res["exact"] is False and res["url"].rstrip("/") == "http://app.test", uri


def test_family_addresses_match_the_saved_objects(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    from maxwell import app as module
    module = importlib.reload(module)
    with TestClient(module.app) as client:
        first = client.get("/api/examples").json()[0]["id"]
        problem = client.get(f"/api/examples/{first}").json()["problem"]
        saved = client.post("/api/solve", json={"problem": problem})
        assert saved.status_code == 200, saved.text
        record_id = saved.json()["record_id"]
        stored = client.get(f"/api/records/{record_id}")
        assert stored.status_code == 200 and stored.json()["id"] == record_id
        assert stored.json()["input"]["problem"] == problem
        uri = f"hoard://maxwell/record/{record_id}"
        assert stored.json()["uri"] == uri
        assert [r["uri"] for r in client.get("/api/records").json()] == [uri]
        assert client.get("/api/records/nope-nope").status_code == 404
        for collection, kind in (("examples", "example"), ("references", "reference")):
            for item in client.get(f"/api/{collection}").json():
                assert item["uri"] == f"hoard://maxwell/{kind}/{item['id']}"
        assert client.get(f"/api/examples/{first}").json()["uri"] == f"hoard://maxwell/example/{first}"
