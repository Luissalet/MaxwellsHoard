"""Saved-work pages installed by the application's normal HTTP launcher."""

import csv
import io
import json
from html import escape
from urllib.parse import quote, urlencode

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from . import handoffs, service
from .hoard_link import fam_open, fam_related
from .localization import preferred_language
from .saved_studies import (
    METRICS, compare_saved, default_refinement_levels, geometry_asset, geometry_ref,
    record_address, refinement_quantity, save_comparison, study_context, study_variants,
)


def language(request: Request) -> str:
    return preferred_language(request.headers.get("Accept-Language", ""))


def page(lang: str, title: str, content: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(f"""<!doctype html>
<html lang="{lang}" data-hoard-app="maxwell">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}, Maxwell</title>
<link rel="icon" href="/static/app-icon.png">
<link rel="stylesheet" href="/static/hoard-theme.css">
<link rel="stylesheet" href="/static/plain.css">
<link rel="stylesheet" href="/static/saved-studies.css">
<script src="/static/saved-studies.js" defer></script>
<script src="/static/study-related.js" defer></script>
<body class="h maxwell-saved">
<header class="h-barra h-arriba"><i class="h-canal"></i><a href="/"><b>Maxwell</b></a><a href="/studies">{"Estudios guardados" if lang == "es" else "Saved studies"}</a></header>
<main><h1>{escape(title)}</h1>{content}</main>
</body></html>""", status, headers={"Content-Language": lang, "Vary": "Accept-Language", "Cache-Control": "no-store"})


def study_url(record_id: str) -> str:
    return f"/studies/{quote(record_id, safe='')}"


def links(rows: list[dict]) -> str:
    return "".join(f'<li data-hoard-thing="{escape(record_address(row["id"]))}" data-hoard-type="document" data-hoard-title="{escape(str(row["name"] or row["kind"]))}" tabindex="0"><a href="{study_url(row["id"])}">{escape(str(row["name"] or row["kind"]))}</a>'
                   f'<small>{escape(str(row["created"] or ""))[:16].replace("T", " ")}</small></li>' for row in rows)


def options(rows: list[dict], selected: str, compatible: set[str] | None = None) -> str:
    fields = []
    for row in rows:
        record_id = row["id"]
        checked = " selected" if record_id == selected else ""
        hidden = " hidden disabled" if compatible is not None and record_id not in compatible else ""
        physics = escape(row.get("physics") or "")
        label = f'{row["name"] or row["kind"]}, {str(row["created"] or "")[:16].replace("T", " ")}'
        fields.append(f'<option value="{escape(record_id)}" data-physics="{physics}"{checked}{hidden}>{escape(label)}</option>')
    return "".join(fields)


def compatible_solves(rows: list[dict], base: dict) -> list[dict]:
    return [row for row in rows if row["id"] != base["id"] and row.get("physics") == base.get("physics")]


def include_saved_solve(rows: dict[str, dict], record_id: str | None) -> None:
    if not record_id or record_id in rows:
        return
    try:
        record = service.record(record_id)
    except (KeyError, OSError, ValueError):
        return
    if record.get("kind") == "solve":
        rows[record_id] = service.record_summary(record)


def comparison_form(rows: list[dict], lang: str, base: str = "", candidate: str = "") -> str:
    solves = {row["id"]: row for row in rows if row["kind"] == "solve"}
    include_saved_solve(solves, base)
    include_saved_solve(solves, candidate)
    if not solves:
        return '<p>' + ("Guarda dos cálculos para compararlos." if lang == "es" else
                        "Save two solves to compare them.") + '</p>'
    preferred = solves.get(candidate) or next(iter(solves.values()))
    parent = preferred.get("base_id")
    include_saved_solve(solves, parent)
    all_solves = list(solves.values())
    if base not in solves:
        base = parent if parent in solves else next(
            (row["id"] for row in all_solves if row["id"] != preferred["id"]
             and row.get("physics") == preferred.get("physics")), preferred["id"])
    compatible = {row["id"] for row in compatible_solves(all_solves, solves[base])}
    if candidate not in compatible:
        candidate = preferred["id"] if preferred["id"] in compatible else next(
            (row["id"] for row in all_solves if row["id"] in compatible), "")
    empty = "No hay otro cálculo de esta física" if lang == "es" else "No other solve with this physics"
    placeholder = f'<option value="" {"hidden disabled" if candidate else "selected"}>{empty}</option>'
    return f"""<form id="compare-form" action="/studies/compare" method="get" class="saved-form">
<label>{"Cálculo base" if lang == "es" else "Base solve"}<select name="base">{options(all_solves, base)}</select></label>
<label>{"Cálculo candidato" if lang == "es" else "Candidate solve"}<select name="candidate">{placeholder}{options(all_solves, candidate, compatible)}</select></label>
<button type="submit" {"disabled" if not candidate else ""}>{"Comparar" if lang == "es" else "Compare"}</button></form>"""


def comparison_data(base: str, candidate: str) -> dict:
    try:
        return compare_saved(base, candidate)
    except KeyError:
        raise HTTPException(404, "Saved study not found.") from None
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    except OSError:
        raise HTTPException(500, "Could not read the study.") from None


def family_link(ref: dict, lang: str) -> str:
    locator = ref.get("locator")
    address = ref["uri"] + ("#" + quote(locator, safe="") if locator else "")
    return f'<hoard-links lang="{lang}">{escape(address)}</hoard-links>'


def geometry_link(ref: dict | None, lang: str) -> str:
    if not ref:
        return ""
    label = "Modelo de origen" if lang == "es" else "Source model"
    revision = "Revisión" if lang == "es" else "Revision"
    version = f', {revision.lower()} <code>{escape(ref["revision"])}</code>' if ref.get("revision") else ""
    return f'<p>{label} {family_link(ref, lang)}{version}</p>'


def design_links(refs: list[dict] | None, lang: str) -> str:
    label = "Adjunto al diseño" if lang == "es" else "Attached to design"
    return "".join(f"<p>{label} {family_link(ref, lang)}</p>" for ref in refs or [])


def stl_link(record_id: str, asset: dict | None, lang: str) -> str:
    if not asset:
        return ""
    label = "Descargar STL de esta revisión" if lang == "es" else "Download STL for this revision"
    revision = escape(asset["file"]["revision"])
    return (f'<p><a href="/api/records/{quote(record_id, safe="")}/geometry.stl" data-stl>{label}</a>'
            f' <code>{revision}</code></p>')


def send_form(record: dict, encoded: str, lang: str, candidate: dict | None = None) -> str:
    if record.get("private") or (candidate and candidate.get("private")):
        return ""
    spanish = lang == "es"
    context = handoffs.comparison_project(record, candidate) if candidate else study_context(record)
    action = f'comparison:{candidate["id"]}' if candidate else None
    endpoint = "/api/studies/comparison" if candidate else f"/api/studies/{encoded}/send"
    pair = (f'<input type="hidden" name="base_id" value="{escape(record["id"])}">'
            f'<input type="hidden" name="candidate_id" value="{escape(candidate["id"])}">' if candidate else "")
    project = context.get("project") or {}
    project_label = "Dirección del proyecto" if spanish else "Project address"
    revision_label = "Revisión del proyecto" if spanish else "Project revision"
    scope = context.get("scope") or {}
    sphere = scope.get("sphere") or "personal"
    sphere_label = "Ámbito" if spanish else "Scope"
    heading = "Enviar a la familia" if spanish else "Send across the family"
    if candidate:
        dataset = "Enviar comparación como conjunto de datos" if spanish else "Send comparison as dataset"
    else:
        dataset = "Crear conjunto de datos" if spanish else "Create dataset"
    enclosure = "Adjuntar carcasa al diseño" if spanish else "Attach enclosure to design"
    design_address = "Dirección del diseño" if spanish else "Design address"
    design_revision = "Revisión del diseño" if spanish else "Design revision"
    confirmed = "Entregas confirmadas" if spanish else "Confirmed deliveries"
    choices = (("personal", "Personal"), ("work", "Trabajo" if spanish else "Work"), ("freelance", "Freelance"))
    options = "".join(f'<option value="{value}" {"selected" if value == sphere else ""}>{label}</option>'
                      for value, label in choices)
    targets = "".join(f'<li data-delivery="{escape(receipt["request_id"])}">{family_link(receipt["result"], lang)}'
                      f' <code>{escape(receipt["result"]["revision"])}</code></li>'
                      for receipt in handoffs.sent_receipts(record["id"], action))
    is_solve = record.get("kind") == "solve"
    report_label = "Guardar informe en el proyecto" if spanish else "Save report to project"
    report = f'<button name="action" value="report">{report_label}</button>' if not candidate else ""
    if record.get("kind") == "refinement":
        dataset = "Enviar mediciones de malla" if spanish else "Send mesh measurements"
    make_dataset = (f'<button name="action" value="dataset">{dataset}</button>'
                    if is_solve or record.get("kind") == "refinement" else "")
    geometry = geometry_ref(record) or {}
    attachment = f"""<label>{design_address}<input name="design" placeholder="hoard://shannon/record/…"></label>
<label>{design_revision}<input name="design_revision"></label>
<button name="action" value="enclosure">{enclosure}</button>""" if is_solve and geometry.get("revision") and not candidate else ""
    project_label_short = "Proyecto y ámbito" if spanish else "Project and scope"
    find_project = "Buscar proyecto por nombre" if spanish else "Find project by name"
    search_project = "Buscar proyectos" if spanish else "Find projects"
    found_project = "Proyecto encontrado" if spanish else "Matching project"
    default = "true" if project else "false"
    return f"""<section class="saved-send"><h2>{heading}</h2>
<form id="send-study" data-endpoint="{endpoint}" data-inherited="{default}" data-sphere="{escape(sphere)}">
{pair}{make_dataset}{report}
{attachment}
<details class="study-project" {"open" if not project else ""}>
<summary>{project_label_short}</summary>
<div class="project-picker">
<label>{find_project}<input name="project_query" type="search"></label>
<button type="button" class="find-projects">{search_project}</button>
<label class="project-choices" hidden>{found_project}<select name="project_choice"></select></label>
<p role="status"></p>
</div>
<label>{project_label}<input name="project" placeholder="hoard://atlas/project/…" value="{escape(project.get("uri", ""))}" required></label>
<label>{revision_label}<input name="project_revision" value="{escape(project.get("revision", ""))}" required></label>
<label>{sphere_label}<select name="sphere">{options}</select></label>
</details>
</form>
<p id="send-status" role="status"></p>
<div id="confirmed-deliveries" {"" if targets else "hidden"}><h3>{confirmed}</h3><ul>{targets}</ul></div></section>"""


def variant_form(record: dict, encoded: str, lang: str) -> str:
    choices = study_variants(record)
    if not choices:
        return ""
    spanish = lang == "es"
    title = "Resolver una variante guardada" if spanish else "Solve a saved variant"
    label = "Variante" if spanish else "Variant"
    submit = "Resolver variante" if spanish else "Solve variant"
    recommended = ((record.get("output") or {}).get("recommended") or {}).get("id")
    best = "Recomendada" if spanish else "Recommended"
    entries = []
    for row in choices:
        name = row.get("name") or f'#{row["id"] + 1}'
        changes = " · ".join(f"{key} = {value}" for key, value in row["changes"].items())
        label_text = " · ".join(filter(None, (best if row["id"] == recommended else "", name, changes)))
        entries.append(f'<option value="{row["id"]}">{escape(label_text)}</option>')
    return f"""<section class="study-operation"><h2>{title}</h2>
<form id="solve-variant" data-endpoint="/api/records/{encoded}/variant-solve">
<label>{label}<select name="variant_id">{"".join(entries)}</select></label>
<button type="submit">{submit}</button>
</form><p role="status"></p></section>"""


def thermal_case_form(record: dict, encoded: str, lang: str) -> str:
    if record.get("kind") != "solve" or (record.get("output") or {}).get("physics") != "thermal":
        return ""
    spanish = lang == "es"
    title = "Probar otra carga térmica" if spanish else "Try another heat load"
    power = "Potencia añadida (W)" if spanish else "Additional power (W)"
    label = "Nombre del caso" if spanish else "Case name"
    area = "Zona de aplicación" if spanish else "Applied to"
    whole = "Toda la placa" if spanish else "Entire plate"
    rectangle = "Rectángulo" if spanish else "Rectangle"
    coords = "Esquinas del rectángulo (mm)" if spanish else "Rectangle corners (mm)"
    help_text = ("La potencia se suma a las fuentes existentes. Se mantienen los materiales y las condiciones de contorno."
                 if spanish else "Power is added to existing sources. Materials and boundary conditions are carried over.")
    submit = "Calcular y comparar" if spanish else "Solve and compare"
    fields = "".join(f'<label>{coord}<input name="{coord}" type="number" step="any"></label>'
                     for coord in ("x0", "y0", "x1", "y1"))
    return f"""<details class="load-case" id="thermal-case">
<summary>{title}</summary><p>{help_text}</p>
<form data-endpoint="/api/records/{encoded}/thermal-case">
<div class="load-fields">
<label>{power}<input name="power_w" type="number" step="any" required></label>
<label>{area}<select name="coverage"><option value="whole">{whole}</option><option value="rectangle">{rectangle}</option></select></label>
<label>{label}<input name="name"></label>
</div>
<fieldset hidden><legend>{coords}</legend><div class="load-fields">{fields}</div></fieldset>
<button type="submit">{submit}</button>
</form>
<p role="status" class="thermal-status"></p>
</details>"""


def power_sweep_form(record: dict, encoded: str, lang: str) -> str:
    if record.get("kind") != "solve" or (record.get("output") or {}).get("physics") != "thermal":
        return ""
    spanish = lang == "es"
    title = "Barrer potencia térmica" if spanish else "Sweep heat load"
    label = "Potencias adicionales sobre toda la placa (W), una por línea" if spanish else (
        "Additional whole-plate power levels (W), one per line")
    submit = "Calcular barrido" if spanish else "Run sweep"
    return f"""<details class="load-case" id="power-sweep">
<summary>{title}</summary>
<form data-endpoint="/api/records/{encoded}/power-sweep">
<label>{label}<textarea name="powers_w" rows="3" placeholder="0&#10;1&#10;2" required></textarea></label>
<button type="submit">{submit}</button>
</form><p role="status"></p></details>"""


def power_sweep_summary(record: dict, lang: str) -> str:
    problem = (record.get("input") or {}).get("problem") or {}
    sweep = problem.get("power_sweep")
    if record.get("kind") != "compare" or not sweep:
        return ""
    spanish = lang == "es"
    title = "Barrido de potencia térmica" if spanish else "Heat load sweep"
    origin = "Abrir cálculo base" if spanish else "Open base solve"
    columns = ("Potencia añadida", "Temperatura máxima", "Requisitos") if spanish else (
        "Additional power", "Maximum temperature", "Requirements")
    labels = {"pass": "Cumple", "fail": "No cumple", "unchecked": "Sin requisitos", "needs-input": "Faltan datos"}
    rows = []
    for power, result in zip(sweep["powers_w"], record["output"]["variants"]):
        peak = (result.get("summary") or {}).get("max_temperature")
        temperature = f"{number(peak)} °C" if peak is not None else "—"
        verdict = result["verdict"]
        label = labels.get(verdict, verdict) if spanish else {
            "pass": "Pass", "fail": "Fail", "unchecked": "No requirements", "needs-input": "Missing inputs",
        }.get(verdict, verdict)
        rows.append(f'<tr><th scope="row">{number(power)} W</th><td>{temperature}</td><td>{escape(label)}</td></tr>')
    headings = "".join(f'<th scope="col">{label}</th>' for label in columns)
    return f"""<section><h2>{title}</h2><p><a href="{study_url(sweep["base_id"])}">{origin}</a></p>
<div class="saved-table" tabindex="0"><table class="h-tabla"><thead><tr>{headings}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>"""


def elastic_case_form(record: dict, encoded: str, lang: str) -> str:
    if record.get("kind") != "solve" or (record.get("output") or {}).get("physics") != "elastic":
        return ""
    spanish = lang == "es"
    title = "Probar otra fuerza" if spanish else "Try another force"
    edge = "Borde" if spanish else "Edge"
    select = "Elige un borde" if spanish else "Select an edge"
    edges = {"left": "Izquierdo", "right": "Derecho", "bottom": "Inferior", "top": "Superior"}
    choices = "".join(f'<option value="{value}">{label if spanish else value.capitalize()}</option>'
                      for value, label in edges.items())
    start, end = ("Desde (mm)", "Hasta (mm)") if spanish else ("From (mm)", "To (mm)")
    name = "Nombre del caso" if spanish else "Case name"
    span = "Tramo del borde" if spanish else "Edge segment"
    help_text = ("La fuerza se suma a las cargas existentes. Si dejas el tramo vacío, se reparte por todo el borde."
                 if spanish else "The force is added to existing loads. Leave the segment empty to use the whole edge.")
    submit = "Calcular y comparar" if spanish else "Solve and compare"
    return f"""<details class="load-case" id="elastic-case">
<summary>{title}</summary><p>{help_text}</p>
<form data-endpoint="/api/records/{encoded}/elastic-case">
<div class="load-fields">
<label>{edge}<select name="edge" required><option value="">{select}</option>{choices}</select></label>
<label>Fx (N)<input name="fx" type="number" step="any" value="0"></label>
<label>Fy (N)<input name="fy" type="number" step="any" value="0"></label>
<label>{name}<input name="name"></label>
</div>
<fieldset><legend>{span}</legend><div class="load-fields">
<label>{start}<input name="from_mm" type="number" step="any"></label>
<label>{end}<input name="to_mm" type="number" step="any"></label>
</div></fieldset>
<button type="submit">{submit}</button>
</form><p role="status"></p></details>"""


def mesh_study_form(record: dict, encoded: str, lang: str) -> str:
    output = record.get("output") or {}
    physics = output.get("physics")
    if record.get("kind") != "solve" or physics not in METRICS or not (record.get("input") or {}).get("problem"):
        return ""
    spanish = lang == "es"
    title = "Comprobar convergencia de malla" if spanish else "Check mesh convergence"
    label = "Niveles de refinamiento (separados por espacios)" if spanish else "Refinement levels (space separated)"
    quantities = "Magnitudes" if spanish else "Quantities"
    run = "Calcular refinamiento" if spanish else "Run mesh refinement"
    levels = " ".join(f"{value:g}" for value in default_refinement_levels(record))
    defaults = {"max_temperature", "max_displacement", "max_von_mises"}
    summary = output.get("summary") or {}
    choices = "".join(
        f'<label><input type="checkbox" name="quantities" value="{key}" {"checked" if key in defaults else ""}>'
        f'{es if spanish else en}</label>'
        for key, _, en, es in METRICS[physics] if summary.get(key) is not None)
    return f"""<details class="load-case" id="mesh-study">
<summary>{title}</summary>
<form data-endpoint="/api/records/{encoded}/mesh-study">
<label>{label}<input name="levels" value="{levels}" required></label>
<fieldset class="refine-quantities"><legend>{quantities}</legend>{choices}</fieldset>
<button type="submit">{run}</button>
</form><p role="status"></p></details>"""


def refinement_summary(record: dict, lang: str) -> str:
    if record.get("kind") != "refinement":
        return ""
    output = record.get("output") or {}
    spanish = lang == "es"
    messages = {
        "converging": ("Convergiendo", "Converging"),
        "converged": ("Convergido", "Converged"),
        "oscillating": ("Oscilante", "Oscillating"),
        "not converging (singular point or mesh too coarse)": ("No converge", "Not converging"),
    }
    origin = ((record.get("input") or {}).get("problem") or {}).get("refinement_source") or {}
    origin_label = "Abrir cálculo de origen" if spanish else "Open source solve"
    back = f'<p><a href="{study_url(origin["id"])}">{origin_label}</a></p>' if origin.get("id") else ""
    title = "Convergencia de malla" if spanish else "Mesh convergence"
    measurements = "Mediciones por nivel" if spanish else "Measurements by level"
    download = "Descargar mediciones CSV" if spanish else "Download measurements CSV"
    csv_url = f'/api/records/{quote(record["id"], safe="")}/refinement.csv'
    columns = ("Magnitud", "Variación final", "Error estimado", "Orden", "Estado") if spanish else (
        "Quantity", "Last change", "Estimated error", "Order", "Status")
    levels = ("Nivel", "Tamaño (m)", "Incógnitas") if spanish else ("Level", "Size (m)", "Unknowns")
    quantities = [(key, *refinement_quantity(key, lang)) for key in output.get("quantities", {})]
    summary_rows = []
    level_rows = []
    for key, label, _ in quantities:
        stats = output["quantities"][key]
        change = number(100 * stats["relative_change_last"]) + " %"
        error = number(100 * stats["estimated_error_last"]) + " %" if "estimated_error_last" in stats else "—"
        order = number(stats["observed_order"]) if "observed_order" in stats else "—"
        status = messages.get(stats.get("status"), ("Sin estimación", "No estimate"))[0 if spanish else 1]
        summary_rows.append(f'<tr><th scope="row">{escape(label)}</th><td>{change}</td><td>{error}</td><td>{order}</td><td>{status}</td></tr>')
    for row in output.get("levels", []):
        values = "".join(f'<td>{number(row["values"][key])} {escape(unit)}</td>' for key, _, unit in quantities)
        level_rows.append(f'<tr><th scope="row">×{number(row["refine"])}</th><td>{number(row["size"])}</td>'
                          f'<td>{row["unknowns"]}</td>{values}</tr>')
    summary_head = "".join(f'<th scope="col">{label}</th>' for label in columns)
    level_head = "".join(f'<th scope="col">{escape(label)}</th>' for label in (*levels, *(label for _, label, _ in quantities)))
    return f"""<section><h2>{title}</h2>{back}
<div class="saved-table" tabindex="0"><table class="h-tabla"><thead><tr>{summary_head}</tr></thead><tbody>{"".join(summary_rows)}</tbody></table></div>
<h3>{measurements}</h3><p><a href="{csv_url}">{download}</a></p>
<div class="saved-table" tabindex="0"><table class="h-tabla"><thead><tr>{level_head}</tr></thead><tbody>{"".join(level_rows)}</tbody></table></div></section>"""


def number(value: float) -> str:
    return f"{value:.8g}"


def measure(value: float, unit: str, lang: str) -> str:
    """A magnitude as it is read on a drawing: millimetres, megapascals, four figures."""
    scale, unit = {"m": (1000, "mm"), "Pa": (1e-6, "MPa")}.get(unit, (1, unit))
    text = f"{value * scale:.4g}"
    return f"{text.replace('.', ',') if lang == 'es' else text} {unit}".strip()


def comparison_inputs(result: dict, lang: str) -> str:
    spanish = lang == "es"
    changes = result.get("input_changes") or []
    if not changes:
        message = "Las entradas comparadas coinciden." if spanish else "The compared inputs match."
        return f"<p>{message}</p>"
    title = "Cambios en la entrada" if spanish else "Input changes"
    columns = ("Parámetro", "Base", "Candidato") if spanish else ("Input", "Base", "Candidate")
    headings = "".join(f'<th scope="col">{label}</th>' for label in columns)
    rows = []
    for row in changes:
        field = f'<th scope="row"><code>{escape(row["path"])}</code></th>'
        values = []
        for key, missing in (("base", "added"), ("candidate", "removed")):
            value = "—" if row["change"] == missing else json.dumps(row[key], ensure_ascii=False)
            values.append(f'<td><code>{escape(value)}</code></td>')
        rows.append(f'<tr>{field}{"".join(values)}</tr>')
    return f"""<details class="compare-controls input-changes">
<summary>{title} ({len(rows)})</summary>
<div class="saved-table" tabindex="0"><table class="h-tabla"><thead><tr>{headings}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>
</details>"""


class SaveComparison(BaseModel):
    base: str
    candidate: str


def comparison_results(result: dict, lang: str) -> tuple[str, str]:
    columns = ["Magnitud", "Base", "Candidato", "Diferencia"] if lang == "es" else ["Quantity", "Base", "Candidate", "Difference"]
    header = "".join(f'<th scope="col">{item}</th>' for item in columns)
    rows = []
    for metric in result["metrics"]:
        label = escape(metric["labels"][lang])
        values = "".join(f'<td>{escape(measure(metric[key], metric["unit"], lang))}</td>' for key in ("base", "candidate", "delta"))
        rows.append(f'<tr><th scope="row">{label}</th>{values}</tr>')
    both = "".join(f'<li><strong>{label}</strong> <a href="{study_url(run["id"])}">{escape(run["name"])}</a>'
                   f'{geometry_link(run["geometry"], lang)}{stl_link(run["id"], run["geometry_asset"], lang)}{design_links(run.get("designs"), lang)}</li>'
                   for label, run in zip(columns[1:3], (result["base"], result["candidate"])))
    table = f'<table class="h-tabla"><thead><tr>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    return f'<div class="saved-table" tabindex="0">{table}</div>', f'<ul class="saved-list">{both}</ul>'


def install_saved_studies(app: FastAPI) -> None:
    @app.get("/studies", include_in_schema=False)
    def saved_index(request: Request, q: str = "", base: str = ""):
        lang = language(request)
        rows = service.records()
        title = "Estudios guardados" if lang == "es" else "Saved studies"
        empty = "Aún no hay estudios guardados." if lang == "es" else "No saved studies yet."
        query = q.strip().casefold()
        matches = [row for row in rows if query in str(row["name"] or row["kind"]).casefold()]
        label = "Buscar por nombre" if lang == "es" else "Search by name"
        submit = "Buscar" if lang == "es" else "Search"
        if query and not matches:
            empty = "No hay estudios con ese nombre." if lang == "es" else "No studies match that name."
        base_field = f'<input type="hidden" name="base" value="{escape(base)}">' if base else ""
        search = f'<form class="saved-actions">{base_field}<label>{label} <input name="q" value="{escape(q)}"></label><button>{submit}</button></form>'
        content = (comparison_form(rows, lang, base=base) + search
                   + (f'<ul class="saved-list">{links(matches)}</ul>' if matches else f"<p>{empty}</p>"))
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

    @app.post("/api/studies/compare/save")
    def save_saved_comparison(body: SaveComparison):
        try:
            return save_comparison(body.base, body.candidate)
        except KeyError:
            raise HTTPException(404, "Saved study not found.") from None
        except ProblemError as error:
            raise HTTPException(422, str(error)) from None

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

        metrics, both = comparison_results(result, lang)
        download_url = "/api/studies/compare.csv?" + urlencode({"base": base, "candidate": candidate})
        download = "Descargar CSV" if lang == "es" else "Download CSV"
        change = "Cambiar cálculos" if lang == "es" else "Change solves"
        delivery = send_form(service.record(base), quote(base, safe=""), lang, candidate=service.record(candidate))
        save_label = "Guardar comparación" if lang == "es" else "Save comparison"
        save_form = f"""<section class="study-operation"><form id="save-comparison" data-endpoint="/api/studies/compare/save">
<input type="hidden" name="base" value="{escape(base)}"><input type="hidden" name="candidate" value="{escape(candidate)}">
<button type="submit">{save_label}</button></form><p role="status"></p></section>"""
        return page(lang, title, f'{metrics}{save_form}'
                    f'<p><a href="{escape(download_url)}">{download}</a></p><p id="saved-status" role="status"></p>'
                    f'{comparison_inputs(result, lang)}{both}'
                    f'{delivery}<details class="compare-controls"><summary>{change}</summary>{form}</details>'
                    f'<script type="module" src="{fam_open.SCRIPT_PATH}"></script>')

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
                metrics.append(f'<dt>{spanish if lang == "es" else english}</dt><dd>{measure(value, unit, lang)}</dd>')
        address = escape(record_address(record_id))
        encoded = quote(record_id, safe="")
        editor = "Abrir entrada en el editor" if lang == "es" else "Open input in editor"
        edit_link = (f'<a href="/?{urlencode({"record": record_id})}">{editor}</a>'
                     if record.get("kind") != "pair" else "")
        copy = "Copiar dirección" if lang == "es" else "Copy address"
        arrived = "Abierto desde la familia" if lang == "es" else "Opened from the family"
        arrival_label = f'<p class="saved-arrival" tabindex="-1" data-hoard-arrived>{arrived}: {escape(title)}</p>' if arrival == "family" else ""
        problem = (record.get("input") or {}).get("problem") or {}
        privacy = "data-private" if record.get("private") or problem.get("private") else ""
        private_label = ("Elemento privado: no se consulta la memoria." if lang == "es" else
                         "Private item: the memory is not asked.")
        sources = geometry_link(geometry_ref(record), lang) + stl_link(record_id, geometry_asset(record), lang)
        publish = "Publicar en la memoria central" if lang == "es" else "Publish to central memory"
        publish_button = (f'<button type="button" id="publish-study" data-endpoint="/api/studies/{encoded}/publish">{publish}</button>'
                          if not privacy else "")
        replay_label = "Ver mapa recalculado" if lang == "es" else "View recomputed field"
        replay = (f'<a class="h-btn" href="/?{urlencode({"record": record_id, "view": "field"})}">{replay_label}</a>'
                  if record.get("kind") == "solve" and (record.get("input") or {}).get("problem") else "")
        compare_label = "Comparar este cálculo" if lang == "es" else "Compare this solve"
        compare = (f'<a href="/studies?base={encoded}#compare-form">{compare_label}</a>'
                   if record.get("kind") == "solve" else "")
        origin = ((record.get("input") or {}).get("problem") or {}).get("derived_from") or {}
        if origin.get("id"):
            back = "Comparar con el cálculo base" if lang == "es" else "Compare with the base solve"
            comparison = "/studies/compare?" + urlencode({"base": origin["id"], "candidate": record_id})
            compare = f'<a href="{escape(comparison)}">{back}</a>'
        provenance = ((record.get("input") or {}).get("problem") or {}).get("from_study") or {}
        study_origin = ""
        if provenance.get("id"):
            back = "Abrir estudio de variantes" if lang == "es" else "Open variant study"
            study_origin = f'<a href="{study_url(provenance["id"])}">{back}</a>'
        report_label = "Descargar informe Markdown" if lang == "es" else "Download Markdown report"
        report = f'<a href="/api/records/{encoded}/report.md">{report_label}</a>'
        load_case = thermal_case_form(record, encoded, lang) or elastic_case_form(record, encoded, lang)
        variants = variant_form(record, encoded, lang)
        stored_comparison = ""
        if record.get("kind") == "pair":
            results, refs = comparison_results(output, lang)
            stored_comparison = results + comparison_inputs(output, lang) + refs
        sweep = power_sweep_summary(record, lang) + power_sweep_form(record, encoded, lang)
        mesh = refinement_summary(record, lang) + mesh_study_form(record, encoded, lang)
        deliveries = send_form(record, encoded, lang)
        content = f"""<script type="module" src="{fam_related.SCRIPT_PATH}"></script>
<script type="module" src="{fam_open.SCRIPT_PATH}"></script>
{arrival_label}<p><code id="saved-address">{address}</code> <button type="button" id="copy-address">{copy}</button></p>
<p id="saved-status" role="status"></p><dl class="saved-metrics">{"".join(metrics)}</dl>
<p class="saved-actions">{replay}{compare}{edit_link}
<a href="/api/records/{encoded}">JSON</a>{report}{publish_button}{study_origin}</p>{stored_comparison}{mesh}{sweep}{variants}{load_case}{sources}{deliveries}
<hoard-related id="family-related" uri="{address}" item-title="{escape(title)}" limit="6"
 lang="{lang}" private-label="{private_label}" {privacy}></hoard-related>"""
        return page(lang, title, content)
