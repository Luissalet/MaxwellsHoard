"""Saved studies as things the rest of the family can see and take."""
from __future__ import annotations

from . import handoffs, pictures, service
from .hoard_link import fam_materials as fm
from .model import ProblemError
from .saved_studies import METRICS, geometry_ref, study_report

KINDS = {"solve": "Cálculo", "compare": "Variantes", "search": "Búsqueda de diseños", "refinement": "Convergencia de malla", "reference": "Comprobación con referencia", "pair": "Comparación de dos cálculos"}
VERDICTS = {"pass": "cumple", "fail": "no cumple"}
SHOWN = {"m": (1000, "mm"), "Pa": (1e-6, "MPa")}


def shown(value, unit: str) -> str:
    scale, name = SHOWN.get(unit, (1, unit))
    return f"{value * scale:.4g} {name}".strip().replace(".", ",")


def _facts(record) -> list:
    output = record.get("output") or {}
    summary = output.get("summary") or {}
    rows = [((es, en), shown(summary[key], unit)) for key, unit, en, es in METRICS.get(output.get("physics"), ()) if summary.get(key) is not None]
    verdict = output.get("verdict")
    return [*([(("Requisitos", "Requirements"), VERDICTS[verdict])] if verdict in VERDICTS else []), *rows]


def _summary(record) -> str:
    output, name = record.get("output") or {}, KINDS.get(record.get("kind"), str(record.get("kind")))
    summary = output.get("summary") or {}
    figure = f"máxima {shown(summary['max_temperature'], '°C')}" if summary.get("max_temperature") is not None else \
        f"seguridad {summary['safety_factor']:.3g}".replace(".", ",") if summary.get("safety_factor") else ""
    return ", ".join(part for part in (name, figure, VERDICTS.get(output.get("verdict"), "")) if part)


def things(q):
    if not q.wants("record"):
        return []
    rows = service.records(400 if q.text else min(q.limit, 200)) if not q.id else [{"id": q.id}]
    found = []
    for row in rows:
        try:
            record = service.record(row["id"])
        except (KeyError, OSError, ValueError):
            continue
        if record.get("private"):
            continue
        source = geometry_ref(record) or {}
        kinds = ["text/markdown", "data/json", *(["image/png"] if record.get("kind") == "solve" else []), *(["table/csv"] if record.get("kind") == "refinement" else [])]
        found.append(fm.thing("record", record["id"], record.get("name") or KINDS.get(record["kind"], record["kind"]), created=record.get("created"), updated=record.get("created"),
                              revision=record["id"][-12:], summary=_summary(record), formats=kinds, **({"made_from": source["uri"]} if source.get("uri") else {})))
    return found


def _get(ref):
    try:
        record = service.record(ref.id)
    except (KeyError, OSError, ValueError):
        return None
    return None if record.get("private") else record


def _picture(record):
    try:
        return pictures.record_png(record["id"]) if record.get("kind") == "solve" else None
    except (ProblemError, KeyError, ValueError):
        return None


def preview(ref):
    record = _get(ref)
    if not record:
        return None
    output, blocks = record.get("output") or {}, []
    if record.get("kind") == "solve" and (record.get("input") or {}).get("problem"):
        blocks.append(fm.image(f"/api/records/{record['id']}/field.png", alt=record.get("name") or ""))
    if facts := _facts(record):
        blocks.append(fm.facts(facts))
    if output.get("variants"):
        columns = list(dict.fromkeys(row["quantity"] for variant in output["variants"] for row in variant.get("requirements") or []))
        units = {key: unit for rows in METRICS.values() for key, unit, *_ in rows}
        labels = {key: es for rows in METRICS.values() for key, _, _, es in rows}
        blocks.append(fm.table(["Variante", *(labels.get(key, key) for key in columns), "Requisitos"], [
            [variant["name"], *(next((shown(row["value"], units.get(key, "°C" if "temperature" in key else "")) for row in variant.get("requirements") or [] if row["quantity"] == key and row["value"] is not None), "") for key in columns),
             VERDICTS.get(variant["verdict"], "")] for variant in output["variants"]]))
    if output.get("metrics"):
        blocks.append(fm.table(["Magnitud", "Base", "Candidato"], [[row["labels"]["es"], shown(row["base"], row["unit"]), shown(row["candidate"], row["unit"])] for row in output["metrics"]]))
    if output.get("checks"):
        blocks.append(fm.table(["Magnitud", "Error"], [[row["quantity"], f"{row['relative_error'] * 100:.3f} %".replace(".", ",")] for row in output["checks"]]))
    return blocks or [fm.text(_summary(record))]


def material(ref, type):
    record = _get(ref)
    if not record:
        return None
    if type == "text/markdown":
        return fm.content(study_report(record), type)
    if type == "data/json":
        return fm.data(record)
    if type == "image/png" and (picture := _picture(record)):
        folder = service.data_dir() / "pictures"
        folder.mkdir(exist_ok=True)
        path = folder / f"{record['id']}.png"
        if not path.exists():
            path.write_bytes(picture)
        return fm.file(path)
    if type == "table/csv" and record["kind"] == "refinement":
        return fm.content(handoffs.refinement_csv(record).decode(), type)
    return None


def install(app):
    fm.install_fastapi(app, "maxwell", things=things, preview=preview, material=material)
