"""Run the actual workbench against synthetic data in headless Chromium."""
import json
import os
import socket
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import uvicorn

from maxwell import family

from test_family_records import seed_record


@pytest.fixture
def workbench(tmp_path, monkeypatch):
    from maxwell.app import app

    monkeypatch.setenv("MAXWELL_DATA", str(tmp_path))
    seed_record(tmp_path, "bracket", "Ventilated ceramic bracket <b>label</b>")
    seed_record(tmp_path, "private", "Synthetic secret title", private=True)
    seed_record(tmp_path, "bracket-long", "Synthetic " + "LongTitle" * 36)

    state = {"mode": "slow", "calls": [], "release": threading.Event()}

    def related(**options):
        state["calls"].append(options)
        if state["mode"] == "slow":
            state["release"].wait(8)
        if state["mode"] in ("stopped", "error"):
            return {"ok": False, "reason": "memory_unavailable" if state["mode"] == "stopped" else "timeout", "items": []}
        items = [] if state["mode"] == "empty" else [
            {"uri": "hoard://sample/document/related", "title": "Synthetic related study", "app": "sample",
             "locator": "section:test"},
        ]
        return {"ok": True, "items": items, "apps": [{"app": "sample", "name": "Sample", "url": "https://remote.invalid/"}]}

    monkeypatch.setattr(family.fam_related, "related", related)
    with socket.socket() as sock:
        sock.bind(("localhost", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        deadline = time.monotonic() + 30
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert server.started
        try:
            yield f"http://localhost:{port}", state
        finally:
            state["release"].set()
            server.should_exit = True
            thread.join(30)
            assert not thread.is_alive()


@pytest.fixture(scope="module")
def chromium():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as runtime:
        executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or runtime.chromium.executable_path
        if not Path(executable).exists():
            pytest.skip("install the Chromium browser with python -m playwright install chromium")
        browser = runtime.chromium.launch(headless=True, executable_path=executable)
        try:
            yield browser
        finally:
            browser.close()


def assert_no_horizontal_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.parametrize(("width", "locale"), [(1440, "en-US"), (390, "es-ES")])
def test_family_navigation_and_related_states(chromium, workbench, width, locale):
    host, state = workbench
    spanish = locale == "es-ES"
    with chromium.new_context(viewport={"width": width, "height": 900}, locale=locale,
                              reduced_motion="reduce", permissions=["clipboard-read", "clipboard-write"]) as context:
        page = context.new_page()
        page.set_default_timeout(12000)
        problems = []
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.on("console", lambda message: problems.append(message.text) if message.type == "error" else None)
        opens = []

        def open_family(route):
            request = route.request
            if request.method == "GET":
                opens.append(parse_qs(urlsplit(request.url).query))
                route.fulfill(json={"ok": True, "url": host + "/?reference=heated_plate", "exact": True,
                                    "app": "sample", "app_name": "Sample", "action": "open"})
            else:
                opens.append(request.post_data_json)
                route.fulfill(json={"ok": True, "opened": True})

        page.route("**/api/family/open?*", open_family)
        page.route("**/api/family/open", open_family)
        page.goto(host + "/?record=bracket")
        assert page.locator("html").get_attribute("lang") == ("es" if spanish else "en")
        page.locator("#record-open[data-hoard-arrived]").wait_for()
        assert page.locator("#record-open").evaluate("(node) => node === document.activeElement")
        assert "Ventilated ceramic bracket <b>label</b>" in page.locator("#record-title").inner_text()
        assert page.locator("#record-title b").count() == 0
        assert_no_horizontal_overflow(page)
        announcement = "Abierto desde la familia" if spanish else "Opened from the family"
        assert announcement in page.locator("#arrival-status").text_content()

        related = page.locator("hoard-related")
        related.scroll_into_view_if_needed()
        related.get_by_text("Sigue buscando…" if spanish else "Still looking…", exact=True).wait_for()
        state["release"].set()
        item = related.get_by_role("link", name="Synthetic related study", exact=False)
        item.wait_for()
        assert len(state["calls"]) == 1
        assert "text" not in state["calls"][0]
        assert item.get_attribute("href") == "#"
        page.get_by_role("button", name="Relacionado (1)" if spanish else "Related (1)").click()
        assert related.evaluate("(element) => element.shadowRoot.activeElement.classList.contains('head')")
        page.wait_for_function("window.hoardGestures?.here && window.hoardGestures?.openMode")
        item.focus()
        item.press("Enter")
        page.wait_for_function("!document.querySelector('hoard-related').shadowRoot.querySelector('[aria-busy=true]')")
        # where to come back to, and that the person is at this computer
        assert opens[1].pop("origin")["uri"] == "hoard://maxwell/record/bracket" and opens[1].pop("mode") == "window"
        assert opens == [
            {"uri": ["hoard://sample/document/related"], "locator": ["section:test"]},
            {"uri": "hoard://sample/document/related", "start": False, "locator": "section:test"},
        ]
        link = page.locator("#record-body hoard-links a[data-hoard-uri]")
        link.wait_for()
        assert link.get_attribute("data-hoard-uri") == "hoard://sample/document/fixture"
        page.get_by_role("button", name="Copiar dirección" if spanish else "Copy address", exact=True).click()
        assert page.evaluate("navigator.clipboard.readText()") == "hoard://maxwell/record/bracket"

        for mode, english, spanish_message in [
            ("stopped", "The central memory is not running.", "La memoria central no está en marcha."),
            ("error", "The central memory could not answer.", "La memoria central no ha podido contestar."),
            ("empty", "Nothing related in other apps", "Nada relacionado en otras aplicaciones"),
        ]:
            state["mode"] = mode
            page.goto(host + "/?record=bracket-long")
            related.scroll_into_view_if_needed()
            related.get_by_text(spanish_message if spanish else english, exact=True).wait_for()
            assert_no_horizontal_overflow(page)

        state["mode"] = "stopped"
        page.goto(host + "/?record=bracket")
        related.scroll_into_view_if_needed()
        retry = related.get_by_role("button", name="Reintentar" if spanish else "Retry")
        retry.wait_for()
        state["mode"] = "empty"
        retry.press("Enter")
        related.get_by_text("Nada relacionado en otras aplicaciones" if spanish else "Nothing related in other apps").wait_for()

        count = len(state["calls"])
        page.goto(host + "/?record=private")
        related.scroll_into_view_if_needed()
        related.get_by_text("Elemento privado: no se consulta la memoria." if spanish else "Private item: the memory is not asked.").wait_for()
        assert page.locator("#record-open").get_attribute("data-private") is not None
        assert len(state["calls"]) == count

        page.get_by_role("link", name="Volver a los registros" if spanish else "Back to records").click()
        page.locator("#record-list table").wait_for()
        assert_no_horizontal_overflow(page)
        page.get_by_role("tab", name="Registros" if spanish else "Records").press("ArrowLeft")
        assert page.get_by_role("tab", name="Referencias" if spanish else "References").get_attribute("aria-selected") == "true"
        assert page.locator("#tab-refs").evaluate("(node) => node === document.activeElement")

        page.goto(host + "/?reference=heated_plate")
        page.locator("#pane-refs article[data-hoard-arrived]").wait_for()
        assert page.locator("#pane-refs article").count() == 1
        assert_no_horizontal_overflow(page)
        page.goto(host + "/?example=bracket")
        page.locator("#commission[data-hoard-arrived]").wait_for()
        assert page.locator("#example").input_value() == "bracket"
        assert ("Soporte" if spanish else "Equipment bracket") in json.loads(page.locator("#problem").input_value())["name"]
        assert_no_horizontal_overflow(page)
        assert not problems, problems


def test_saved_comparison_workflow_at_mobile_width(chromium, workbench):
    host, state = workbench
    state["mode"] = "empty"
    with chromium.new_context(viewport={"width": 390, "height": 844}, locale="es-ES",
                              accept_downloads=True) as context:
        page = context.new_page()
        page.goto(host)
        page.get_by_role("link", name="Comparar estudios guardados").click()
        page.get_by_role("textbox", name="Buscar por nombre").fill("Ventilated ceramic")
        page.get_by_role("button", name="Buscar", exact=True).click()
        page.locator(".saved-list li").first.wait_for()
        assert page.locator(".saved-list li").count() == 1
        page.locator('select[name="base"]').select_option("bracket")
        page.locator('select[name="candidate"]').select_option("bracket-long")
        page.get_by_role("button", name="Comparar", exact=True).click()
        assert "Temperatura máxima" in page.locator("tbody").inner_text()
        assert page.locator("tbody").bounding_box()["y"] < 420
        assert not page.locator(".compare-controls").get_attribute("open")
        page.get_by_text("Cambiar cálculos", exact=True).click()
        assert page.locator("select[name=base]").input_value() == "bracket"
        assert_no_horizontal_overflow(page)
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="Descargar CSV").click()
        assert "max_temperature" in downloaded.value.path().read_text(encoding="utf-8")
        page.locator('.saved-list a[href="/studies/bracket"]').click()
        page.get_by_role("button", name="Publicar en la memoria central").wait_for()
        page.get_by_role("button", name="Crear conjunto de datos").wait_for()
        assert_no_horizontal_overflow(page)
        page.get_by_role("link", name="Comparar este cálculo").click()
        assert page.locator("select[name=base]").input_value() == "bracket"
