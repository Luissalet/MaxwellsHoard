"""Saved-work pages installed by the application's normal HTTP launcher."""

import csv
import io
from html import escape
from urllib.parse import quote, urlencode

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from . import service
from .hoard_link import fam_open, fam_related
from .hoard_link.related_element import RELATED_JS
from .localization import preferred_language
from .saved_studies import METRICS, compare_saved, record_address


def language(request: Request) -> str:
    return preferred_language(request.headers.get("Accept-Language", ""))


def page(lang: str, title: str, content: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(f"""<!doctype html>
<html lang="{lang}">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Maxwell's Hoard</title>
<link rel="stylesheet" href="/static/hoard-theme.css">
<link rel="stylesheet" href="/static/saved-studies.css">
<script src="/static/saved-studies.js" defer></script>
<body class="maxwell-saved">
<header><a href="/">Maxwell's Hoard</a><a href="/studies">{"Estudios guardados" if lang == "es" else "Saved studies"}</a></header>
<main><h1>{escape(title)}</h1>{content}</main>
</body></html>""", status, headers={"Content-Language": lang, "Vary": "Accept-Language", "Cache-Control": "no-store"})


def study_url(record_id: str) -> str:
    return f"/studies/{quote(record_id, safe='')}"


def links(rows: list[dict]) -> str:
    return "".join(f'<li><a href="{study_url(row["id"])}">{escape(str(row["name"] or row["kind"]))}</a>'
                   f'<small>{escape(str(row["created"] or ""))}</small></li>' for row in rows)


def options(rows: list[dict], selected: str = "") -> str:
    return "".join(f'<option value="{escape(row["id"])}" {"selected" if row["id"] == selected else ""}>'
                   f'{escape(str(row["name"] or row["kind"]))} · {escape(str(row["created"] or ""))}</option>'
                   for row in rows)


def comparison_form(rows: list[dict], lang: str, base: str = "", candidate: str = "") -> str:
    solves = [row for row in rows if row["kind"] == "solve"]
    if len(solves) < 2:
        return '<p>' + ("Guarda dos cálculos para compararlos." if lang == "es" else
                        "Save two solves to compare them.") + '</p>'
    if not base:
        base = solves[1]["id"]
    if not candidate:
        candidate = solves[0]["id"]
    return f"""<form action="/studies/compare" method="get" class="saved-form">
<label>{"Cálculo base" if lang == "es" else "Base solve"}<select name="base">{options(solves, base)}</select></label>
<label>{"Cálculo candidato" if lang == "es" else "Candidate solve"}<select name="candidate">{options(solves, candidate)}</select></label>
<button type="submit">{"Comparar" if lang == "es" else "Compare"}</button></form>"""


def comparison_data(base: str, candidate: str) -> dict:
    try:
        return compare_saved(base, candidate)
    except KeyError:
        raise HTTPException(404, "Saved study not found.") from None
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    except OSError:
        raise HTTPException(500, "Could not read the study.") from None


def number(value: float) -> str:
    return f"{value:.8g}"


def install_saved_studies(app: FastAPI) -> None:
    if fam_open.SCRIPT_PATH not in {getattr(route, "path", "") for route in app.routes}:
        fam_open.install_fastapi(app)

    @app.get("/api/studies/related.js", include_in_schema=False)
    def saved_related_script():
        return Response(RELATED_JS, media_type="application/javascript")

    @app.get("/api/studies/{record_id}/related")
    def saved_related(record_id: str):
        try:
            record = service.record(record_id)
        except KeyError:
            raise HTTPException(404, "Saved study not found.") from None
        problem = (record.get("input") or {}).get("problem") or {}
        title = record.get("name")
        if record.get("private") or problem.get("private") or not title:
            return fam_related.declined()
        return fam_related.related(uri=record_address(record_id), title=title, exclude_app="maxwell",
                                   limit=6, timeout_s=4.0)

    @app.get("/api/studies/{record_id}/related/open")
    def saved_related_open(record_id: str, uri: str, locator: str | None = None):
        return fam_open.open_target(uri, locator, timeout_s=4.0)

    @app.middleware("http")
    async def open_saved_study(request: Request, call_next):
        if request.method == "GET" and request.url.path == "/":
            record_id = request.query_params.get("record")
            if record_id and request.query_params.get("editor") != "1":
                return RedirectResponse(study_url(record_id) + "?arrival=family")
            response = await call_next(request)
            if response.status_code == 200 and response.headers.get("content-type", "").startswith("text/html"):
                body = b"".join([chunk async for chunk in response.body_iterator])
                body = body.replace(b"</body>", b'<script src="/static/saved-studies-nav.js" defer></script></body>', 1)
                headers = {key: value for key, value in response.headers.items() if key != "content-length"}
                return HTMLResponse(body, headers=headers)
            return response
        return await call_next(request)

    @app.get("/studies", include_in_schema=False)
    def saved_index(request: Request):
        lang = language(request)
        rows = service.records()
        title = "Estudios guardados" if lang == "es" else "Saved studies"
        empty = "Aún no hay estudios guardados." if lang == "es" else "No saved studies yet."
        content = comparison_form(rows, lang) + (f'<ul class="saved-list">{links(rows)}</ul>' if rows else f"<p>{empty}</p>")
        return page(lang, title, content)

    @app.get("/api/studies/compare")
    def saved_comparison_api(base: str, candidate: str):
        return comparison_data(base, candidate)

    @app.get("/api/studies/compare.csv")
    def saved_comparison_csv(base: str, candidate: str):
        result = comparison_data(base, candidate)
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        keys = ("quantity", "unit", "base", "candidate", "delta")
        writer.writerow((*keys, "base_id", "candidate_id"))
        for row in result["metrics"]:
            writer.writerow([*(row[key] for key in keys), base, candidate])
        return Response(stream.getvalue(), media_type="text/csv", headers={
            "Content-Disposition": 'attachment; filename="maxwell-comparison.csv"',
            "Cache-Control": "no-store",
        })

    @app.get("/studies/compare", include_in_schema=False)
    def saved_comparison(request: Request, base: str, candidate: str):
        lang = language(request)
        title = "Comparar cálculos guardados" if lang == "es" else "Compare saved solves"
        form = comparison_form(service.records(), lang, base, candidate)
        try:
            result = comparison_data(base, candidate)
        except HTTPException as error:
            missing = "Este elemento ya no está." if lang == "es" else "This item is no longer available."
            incompatible = ("Elige dos cálculos guardados de la misma física." if lang == "es" else
                            "Select two saved solves with the same physics.")
            return page(lang, title, form + f"<p role='alert'>{missing if error.status_code == 404 else incompatible}</p>",
                        error.status_code)

        columns = ["Magnitud", "Base", "Candidato", "Diferencia"] if lang == "es" else ["Quantity", "Base", "Candidate", "Difference"]
        header = "".join(f'<th scope="col">{item}</th>' for item in columns)
        rows = []
        for metric in result["metrics"]:
            label = escape(metric["labels"][lang])
            unit = escape(metric["unit"])
            values = "".join(f'<td>{number(metric[key])} {unit}</td>' for key in ("base", "candidate", "delta"))
            rows.append(f'<tr><th scope="row">{label}</th>{values}</tr>')
        both = links([result["base"], result["candidate"]])
        table = f'<table><thead><tr>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
        download_url = "/api/studies/compare.csv?" + urlencode({"base": base, "candidate": candidate})
        download = "Descargar CSV" if lang == "es" else "Download CSV"
        return page(lang, title, f'{form}<ul class="saved-list">{both}</ul>'
                    f'<p><a href="{escape(download_url)}">{download}</a></p>'
                    f'<div class="saved-table" tabindex="0">{table}</div>')

    @app.get("/studies/{record_id}", include_in_schema=False)
    def saved_detail(request: Request, record_id: str, arrival: str = ""):
        lang = language(request)
        try:
            record = service.record(record_id)
        except KeyError:
            title = "Este elemento ya no está" if lang == "es" else "This item is no longer available"
            return page(lang, title, "", 404)
        except (OSError, ValueError):
            title = "No se ha podido leer el estudio" if lang == "es" else "Could not read the study"
            return page(lang, title, "", 500)

        output = record.get("output") or {}
        title = str(record.get("name") or record.get("kind") or record_id)
        metrics = []
        summary = output.get("summary") or {}
        for quantity, unit, english, spanish in METRICS.get(output.get("physics"), ()):
            if (value := summary.get(quantity)) is not None:
                metrics.append(f'<dt>{spanish if lang == "es" else english}</dt><dd>{number(value)} {unit}</dd>')
        address = escape(record_address(record_id))
        encoded = quote(record_id, safe="")
        editor = ("Abrir entrada en el editor" if lang == "es" else "Open input in editor")
        copy = "Copiar direcci?n" if lang == "es" else "Copy address"
        arrived = "Abierto desde la familia" if lang == "es" else "Opened from the family"
        arrival_label = f'<p class="saved-arrival" tabindex="-1" data-hoard-arrived>{arrived}: {escape(title)}</p>' if arrival == "family" else ""
        problem = (record.get("input") or {}).get("problem") or {}
        privacy = "data-private" if record.get("private") or problem.get("private") else ""
        private_label = ("Elemento privado: no se consulta la memoria." if lang == "es" else
                         "Private item: the memory is not asked.")
        sources = ""
        source_uri = (problem.get("domain") or {}).get("source_uri")
        if isinstance(source_uri, str):
            source_label = "Modelo de origen" if lang == "es" else "Source model"
            sources = f'<p>{source_label} <hoard-links lang="{lang}">{escape(source_uri)}</hoard-links></p>'
        content = f"""<script type="module" src="/api/studies/related.js"></script>
<script type="module" src="{fam_open.SCRIPT_PATH}"></script>
{arrival_label}<p><code id="saved-address">{address}</code> <button type="button" id="copy-address">{copy}</button></p>
<p id="saved-status" role="status"></p><dl class="saved-metrics">{"".join(metrics)}</dl>
<p class="saved-actions"><a href="/?{urlencode({"record": record_id, "editor": "1"})}">{editor}</a>
<a href="/api/records/{encoded}">JSON</a></p>{sources}
<hoard-related uri="{address}" item-title="{escape(title)}" endpoint="/api/studies/{encoded}/related" limit="6"
 lang="{lang}" private-label="{private_label}" {privacy}></hoard-related>"""
        return page(lang, title, content)
