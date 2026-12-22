"""What an agent does over stdio with the app closed is in the history of the app, as its own and of its conversation."""
import asyncio

from maxwell import examples, mcp_server
from maxwell.app import app
from maxwell.hoard_link.bridge import CatalogBridge
from maxwell.hoard_link.net import free_port
from fastapi.testclient import TestClient


def test_a_study_solved_over_stdio_is_in_the_history(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setenv("MAXWELL_DATA", str(data))
    monkeypatch.setenv("HOARD_AGENT_ID", "helper")
    monkeypatch.setenv("HOARD_AGENT_SESSION", "talk-1")
    bridge = CatalogBridge(app="maxwell", service="maxwell-hoard", package="maxwell", default_port=free_port(), token_file=data / "mcp-token", local=mcp_server.application)
    assert not asyncio.run(bridge.call("maxwell_materials")).is_error and not data.exists()
    done = asyncio.run(bridge.call("maxwell_solve", {"problem": examples.BRACKET}))
    assert not done.is_error, done.body
    rows = TestClient(app).get("/api/agent/changes").json()["changes"]
    assert [(r["tool"], r["agent"], r["session"]) for r in rows] == [("maxwell_solve", "helper", "talk-1")]
