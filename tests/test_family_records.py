"""The family API resolves related terms from the saved record only."""
import json

import pytest
from fastapi.testclient import TestClient

from maxwell.app import app
from maxwell import family, service


def seed_record(path, record_id, name, private=False):
    record = {
        "id": record_id, "kind": "solve", "name": name, "created": "2026-01-02T03:04:05Z",
        "input": {"problem": {"name": name, "private": private, "notes": "Synthetic private calculation notes"}},
        "output": {"summary": {"max_temperature": 26}, "verdict": "pass", "physics": "thermal",
                   "assumptions": ["Synthetic reference hoard://sample/document/fixture"]},
    }
    directory = path / "records"
    directory.mkdir(exist_ok=True)
    (directory / f"{record_id}.json").write_text(json.dumps(record), encoding="utf-8")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


def test_related_reads_only_title_and_filters_nonlocal_targets(client, tmp_path, monkeypatch):
    seed_record(tmp_path, "invented-record", "Ventilated ceramic bracket")
    calls = []

    def recall(query, **options):
        calls.append((query, options))
        return {"ok": True, "result": {"hits": [
            {"uri": "hoard://sample/document/one", "title": "Synthetic related result",
             "scope": family.fam_related.DEFAULT_SCOPE},
            {"uri": "hoard://elsewhere/document/two", "title": "Another synthetic result",
             "scope": family.fam_related.DEFAULT_SCOPE},
        ]}}

    monkeypatch.setattr(family.fam_related._know, "recall", recall)
    monkeypatch.setattr(family.fam_related, "_apps", lambda _: {
        "sample": {"name": "Sample", "url": "http://localhost:8360/"},
        "elsewhere": {"name": "Elsewhere", "url": "https://remote.invalid/path"},
    })
    family.fam_related.forget()
    try:
        uri = service.item_uri("record", "invented-record")
        response = client.get("/api/family/related", params={
            "uri": uri, "title": "Ignored input", "text": "Ignored body", "scope": "work", "limit": 999,
        })
        result = response.json()
        assert response.headers["cache-control"] == "no-store"
        assert result["ok"] and [item["title"] for item in result["items"]] == [
            "Synthetic related result", "Another synthetic result",
        ]
        assert {row["app"]: row["url"] for row in result["apps"]} == {
            "sample": "http://localhost:8360/", "elsewhere": None,
        }
        assert calls == [("Ventilated ceramic bracket", {
            "scope": {"sphere": "personal"}, "limit": family.fam_related.ask_size(6),
            "granularity": "passage", "per_document": 1, "timeout_s": family.fam_related.LATE_S,
        })]
        assert client.get("/api/family/related", params={"uri": uri}).json()["cached"]
        assert len(calls) == 1
    finally:
        family.fam_related.forget()


def test_private_generic_and_missing_records_do_not_query_memory(client, tmp_path, monkeypatch):
    seed_record(tmp_path, "private-example", "Synthetic secret title", private=True)
    seed_record(tmp_path, "unnamed", "solve")

    def unexpected(**options):
        pytest.fail(f"unexpected memory lookup: {options}")

    monkeypatch.setattr(family.fam_related, "related", unexpected)
    for uri in [
        "hoard://maxwell/record/private-example", "hoard://maxwell/record/unnamed", "hoard://maxwell/record/missing",
        "hoard://maxwell/example/bracket", "hoard://unknown/record/private-example", "https://remote.invalid/",
    ]:
        answer = client.get("/api/family/related", params={"uri": uri, "title": "Forged public name"}).json()
        assert answer["reason"] == "declined" and answer["items"] == []
    record = client.get("/api/records/private-example").json()
    assert record["private"] is True and record["related"] is False


def test_corrupt_record_has_a_different_state_from_missing_record(client, tmp_path):
    seed_record(tmp_path, "broken", "Synthetic test record")
    (tmp_path / "records" / "broken.json").write_text("[", encoding="utf-8")
    assert client.get("/api/records/broken").status_code == 500
    assert client.get("/api/records/missing").status_code == 404
    assert client.get("/api/family/related", params={"uri": "hoard://maxwell/record/broken"}).json()["reason"] == "record_error"


@pytest.mark.parametrize(("url", "valid"), [
    ("http://localhost:8360/path", True), ("https://localhost/", True),
    ("//remote.invalid/", False), ("https://remote.invalid/", False),
    ("https://localhost.remote.invalid/", False), ("javascript:void(0)", False),
    ("http://someone@localhost/", False), (None, False),
])
def test_related_only_offers_local_http_links(url, valid):
    assert family._local_http(url) is valid


@pytest.mark.parametrize(("accept", "lang"), [("es-ES,en;q=0.8", "es"), ("en-US,es;q=0.5", "en")])
def test_workbench_language_and_shared_scripts(client, accept, lang):
    page = client.get("/", headers={"Accept-Language": accept})
    assert page.headers["content-language"] == lang
    assert page.headers["vary"] == "Accept-Language"
    assert f'<html lang="{lang}"' in page.text
    for url in ("/api/family/related.js", "/api/family/uri-links.js"):
        assert client.get(url).headers["content-type"].startswith("application/javascript")
