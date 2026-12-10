"""Native receipts and project transfers for family handoffs."""

import base64
import csv
import hashlib
import io
import json
import sqlite3
from contextlib import closing, contextmanager

import httpx
from pydantic import BaseModel

from . import service
from .geometry_import import profile_from_stl
from .hoard_link import fam_open, family as hub
from .hoard_link._famsvc import call_tool
from .model import ProblemError
from .saved_studies import METRICS, compare_saved, geometry_ref, refinement_quantity, study_context, study_report


class Ref(BaseModel):
    uri: str
    revision: str
    locator: str | None = None


class Asset(BaseModel):
    file: Ref
    mime: str
    sha256: str
    size_bytes: int


class Variant(BaseModel):
    mesh: Asset
    unit: str
    material: str
    ambient_c: float


class VariantDelivery(BaseModel):
    v: int
    request_id: str
    flow_id: str
    origin: Ref
    scope: dict
    project: Ref
    payload: Variant


def configure() -> None:
    hub.configure("maxwell", str(service.data_dir()))


def project_choices(query: str = "") -> dict:
    configure()
    response = call_tool("atlas", "atlas_projects", {"query": query, "state": "active"}, timeout_s=6)
    if not response["ok"]:
        return {"ok": False, "kind": response["kind"], "projects": []}
    projects = (response.get("data") or {}).get("projects") or []
    return {"ok": True, "projects": [
        {"name": project["name"], "project": {"uri": f'hoard://atlas/project/{project["id"]}',
                                               "revision": str(project["created"])},
         "scope": {"sphere": project["sphere"]}}
        for project in projects if project.get("id") and project.get("name") and project.get("created") is not None
    ]}


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def failure(request_id: str, code: str, retryable: bool = False) -> dict:
    return {"status": "failed", "request_id": request_id, "code": code, "retryable": retryable}


def native_ref(record_id: str) -> dict:
    return {"uri": service.item_uri("record", record_id), "revision": record_id}


@contextmanager
def receipt_writer():
    with closing(sqlite3.connect(service.data_dir() / "family-deliveries.sqlite")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS sent (
                record_id TEXT, action TEXT, request_id TEXT, receipt TEXT,
                PRIMARY KEY (record_id, action, request_id)
            )""")
        yield db


def variant_record_id(request_id: str) -> str:
    return f'variant-{digest({"request_id": request_id})}'


def incoming_receipt(request_id: str, fingerprint: str | None = None) -> dict:
    try:
        record = service.record(variant_record_id(request_id))
    except KeyError:
        return {"status": "missing", "request_id": request_id}
    if fingerprint is not None and record["input"]["delivery_fingerprint"] != fingerprint:
        return failure(request_id, "request_mismatch")
    return {"status": "done", "request_id": request_id, "result": native_ref(record["id"]),
            "outputs": [], "details": record["output"]["delivery_details"]}


def download_mesh(asset: Asset) -> bytes | None:
    file_id = fam_open.parse(asset.file.uri)
    if not file_id or file_id["app"] != "atlas" or file_id["kind"] != "file":
        return None
    configure()
    response = call_tool("atlas", "atlas_file_download",
                         {"file_id": file_id["id"], "revision": asset.file.revision}, timeout_s=10)
    download = response.get("data") or {}
    if download.get("state") != "available" or not download.get("download_url"):
        return None
    base = fam_open.apps().get("atlas", {}).get("url")
    if not base:
        return None
    reply = httpx.get(base.rstrip("/") + "/" + download["download_url"].lstrip("/"), timeout=15)
    reply.raise_for_status()
    return reply.content


def exact_mesh(asset: Asset) -> bytes | None:
    data = download_mesh(asset)
    if data is None or len(data) != asset.size_bytes or hashlib.sha256(data).hexdigest() != asset.sha256:
        return None
    return data


def receive_variant(delivery: VariantDelivery) -> dict:
    payload = delivery.payload
    request_id = delivery.request_id
    if delivery.v != 1:
        return failure(request_id, "unsupported_version")
    fingerprint = digest(delivery.model_dump())
    existing = incoming_receipt(request_id, fingerprint)
    if existing["status"] != "missing":
        return existing
    try:
        data = exact_mesh(payload.mesh)
    except httpx.HTTPError:
        return failure(request_id, "source_unavailable", True)
    if data is None:
        return failure(request_id, "revision_unavailable", True)

    try:
        name = f"Thermal baseline · {fam_open.parse(delivery.origin.uri)['id']}" if fam_open.parse(delivery.origin.uri) else "Thermal baseline"
        imported = profile_from_stl(data, units=payload.unit, name=name)
        profile = imported["profile"]
        profile["domain"]["source_ref"] = delivery.origin.model_dump(exclude_none=True)
        profile["domain"]["source_asset"] = payload.mesh.model_dump(exclude_none=True)
        profile["domain"]["source_unit"] = payload.unit
        problem = service.merge_profile({
            "name": name, "physics": "thermal", "material": payload.material,
            "project_context": {"project": delivery.project.model_dump(exclude_none=True), "scope": delivery.scope},
            "boundary": [{"edge": edge, "type": "temperature", "value": payload.ambient_c}
                         for edge in ("left", "right", "bottom", "top")],
        }, profile)
        result = service.solve(problem, field=False, save=False)
    except ProblemError:
        return failure(request_id, "invalid_geometry")
    if result["status"] != "solved":
        return {**failure(request_id, result["status"]), "details": {"questions": result.get("questions", [])}}
    rid = variant_record_id(request_id)
    details = {"geometry": profile["domain"]["source_ref"], "mesh": payload.mesh.file.model_dump(exclude_none=True),
               "unit": payload.unit, "quantities": {"min_temperature": "°C", "max_temperature": "°C"}}
    inputs = {"problem": problem, "refine": 1.0, "delivery": delivery.model_dump(), "delivery_fingerprint": fingerprint}
    with receipt_writer():
        existing = incoming_receipt(request_id, fingerprint)
        if existing["status"] != "missing":
            return existing
        service._save("solve", inputs, {**result, "delivery_details": details}, record_id=rid)
    return incoming_receipt(request_id, fingerprint)



class StudySend(BaseModel):
    project: Ref | None = None
    scope: dict | None = None
    design: Ref | None = None


def sent_receipts(record_id: str, action: str | None = None) -> list:
    path = service.data_dir() / "family-deliveries.sqlite"
    if not path.exists():
        return []
    query = "SELECT receipt FROM sent WHERE record_id = ?"
    params = (record_id,)
    if action is not None:
        query += " AND action = ?"
        params += (action,)
    with closing(sqlite3.connect(path)) as db:
        return [json.loads(row[0]) for row in db.execute(query, params)]


def save_receipt(record_id: str, action: str, receipt: dict) -> None:
    with receipt_writer() as db:
        db.execute("INSERT OR REPLACE INTO sent VALUES (?,?,?,?)",
                   (record_id, action, receipt["request_id"], json.dumps(receipt)))


def measurement_table(record: dict) -> bytes:
    output = record["output"]
    values = output.get("summary", {})
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(("quantity", "value", "unit"))
    for key, unit, _, _ in METRICS.get(output.get("physics"), ()):
        if values.get(key) is not None:
            writer.writerow((key, values[key], unit))
    return stream.getvalue().encode()


REFINEMENT_COLUMNS = (
    ("sample", "text"), ("quantity", "text"), ("unit", "text"), ("refinement_factor", "number"),
    ("mesh_size_m", "number"), ("unknowns", "integer"), ("value", "number"),
)


def refinement_csv(record: dict) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow([name for name, _ in REFINEMENT_COLUMNS])
    for index, level in enumerate(record["output"]["levels"], start=1):
        for quantity, value in level["values"].items():
            _, unit = refinement_quantity(quantity)
            writer.writerow((f"{index}:{quantity}", quantity, unit, level["refine"], level["size"],
                             level["unknowns"], value))
    return stream.getvalue().encode()


def upload_project_file(project_ref: Ref, request_id: str, filename: str, content: bytes) -> dict | None:
    project = fam_open.parse(project_ref.uri)
    if not project or project["app"] != "atlas" or project["kind"] != "project":
        return None
    result = call_tool("atlas", "atlas_file_upload", {
        "project_id": project["id"], "upload_id": request_id, "name": filename,
        "size": len(content), "offset": 0, "data": base64.b64encode(content).decode(),
    }, timeout_s=10)
    file = (result.get("data") or {}).get("file") or {}
    if not file.get("uri") or not file.get("revision"):
        return None
    return {"uri": file["uri"], "revision": file["revision"]}


def upload_table(project_ref: Ref, request_id: str, filename: str, content: bytes, columns: tuple,
                 row_key: str = "quantity") -> dict | None:
    file = upload_project_file(project_ref, request_id, filename, content)
    if file is None:
        return None
    return {
        "table": {"file": file, "mime": "text/csv",
                  "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)},
        "columns": [{"name": name, "type": kind} for name, kind in columns],
        "row_key": row_key,
    }


def with_project(arguments: StudySend, context: dict) -> StudySend | None:
    project = arguments.project or (Ref.model_validate(context["project"]) if context.get("project") else None)
    if project is None:
        return None
    scope = arguments.scope if arguments.scope is not None else context.get("scope", {})
    return arguments.model_copy(update={"project": project, "scope": scope})


def send_study(record_id: str, action: str, arguments: StudySend, *, language: str = "es") -> dict:
    record = service.record(record_id)
    arguments = with_project(arguments, study_context(record))
    if arguments is None:
        return failure("", "missing_project")
    if action == "report":
        return send_report(record, arguments.project, language)
    request_id = digest({"record": record_id, "action": action, "arguments": arguments.model_dump()})
    refinement_dataset = record["kind"] == "refinement" and action == "dataset"
    if record["kind"] != "solve" and not refinement_dataset:
        return failure(request_id, "needs_solve")
    for receipt in sent_receipts(record_id):
        if receipt["request_id"] == request_id:
            return receipt
    configure()
    if action == "dataset":
        target, tool, kind = "nightingale", "dataset_from_revision", "dataset"
        if refinement_dataset:
            payload = upload_table(arguments.project, request_id, f"{record_id}.csv", refinement_csv(record),
                                   REFINEMENT_COLUMNS, row_key="sample")
        else:
            columns = (("quantity", "text"), ("value", "number"), ("unit", "text"))
            payload = upload_table(arguments.project, request_id, f"{record_id}.csv", measurement_table(record), columns)
        if payload is None:
            return failure(request_id, "table_unavailable", True)
    elif action == "enclosure":
        target, tool, kind = "shannon", "attach_enclosure", "record"
        model = geometry_ref(record)
        if not arguments.design or not model or not model.get("revision"):
            return failure(request_id, "missing_design_or_geometry")
        domain = (record["input"].get("problem") or {}).get("domain") or {}
        unit = domain.get("source_unit") or (record["output"].get("delivery_details") or {}).get("unit", "mm")
        payload = {"design": arguments.design.model_dump(exclude_none=True), "model": model,
                   "study": native_ref(record_id), "unit": unit}
    else:
        return failure(request_id, "unknown_action")

    return dispatch_study(record_id, action, request_id, arguments, payload, target, tool, kind)


def send_report(record: dict, project: Ref, language: str) -> dict:
    record_id = record["id"]
    content = study_report(record, language=language).encode()
    request_id = digest({"record": record_id, "action": "report", "project": project.model_dump(),
                         "sha256": hashlib.sha256(content).hexdigest()})
    for receipt in sent_receipts(record_id, "report"):
        if receipt["request_id"] == request_id:
            return receipt
    configure()
    file = upload_project_file(project, request_id, f"study-{record_id}-{language}.md", content)
    if file is None:
        return failure(request_id, "report_unavailable", True)
    receipt = {"status": "done", "request_id": request_id, "result": file, "outputs": [],
               "details": {"study": native_ref(record_id)}}
    save_receipt(record_id, "report", receipt)
    return receipt


def dispatch_study(record_id: str, action: str, request_id: str, arguments: StudySend, payload: dict,
                   target: str, tool: str, kind: str) -> dict:
    message = {"v": 1, "request_id": request_id, "flow_id": record_id, "origin": native_ref(record_id),
               "scope": arguments.scope, "project": arguments.project.model_dump(exclude_none=True),
               "payload": payload}
    response = call_tool(target, tool, message, timeout_s=18)
    if not response["ok"]:
        return failure(request_id, response["kind"], True)
    receipt = response["data"]
    if not isinstance(receipt, dict) or receipt.get("request_id") != request_id:
        return failure(request_id, "unconfirmed_destination", True)
    if receipt.get("status") != "done":
        return receipt
    ref = receipt.get("result") or {}
    parsed = fam_open.parse(ref.get("uri"))
    if not parsed or (parsed["app"], parsed["kind"]) != (target, kind) or not ref.get("revision"):
        return failure(request_id, "unconfirmed_destination", True)
    save_receipt(record_id, action, receipt)
    return receipt



class ComparisonSend(StudySend):
    base_id: str
    candidate_id: str


COMPARISON_COLUMNS = (
    ("quantity", "text"), ("unit", "text"), ("base", "number"), ("candidate", "number"), ("delta", "number"),
    ("base_study", "text"), ("candidate_study", "text"),
    ("base_geometry_revision", "text"), ("candidate_geometry_revision", "text"),
)


def comparison_project(base: dict, candidate: dict) -> dict:
    current = study_context(base)
    return current if current == study_context(candidate) else {}


def send_comparison(body: ComparisonSend) -> dict:
    result = compare_saved(body.base_id, body.candidate_id)
    context = comparison_project(service.record(body.base_id), service.record(body.candidate_id))
    arguments = with_project(body, context)
    if arguments is None:
        return failure("", "missing_project")
    action = f"comparison:{body.candidate_id}"
    request_id = digest({"action": action, "arguments": arguments.model_dump()})
    for receipt in sent_receipts(body.base_id, action):
        if receipt["request_id"] == request_id:
            return receipt
    if not result["metrics"]:
        return failure(request_id, "no_measurements")

    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    keys = [name for name, _ in COMPARISON_COLUMNS]
    writer.writerow(keys)
    base, candidate = result["base"], result["candidate"]
    origins = [base["uri"], candidate["uri"], (base["geometry"] or {}).get("revision"),
               (candidate["geometry"] or {}).get("revision")]
    for metric in result["metrics"]:
        writer.writerow([*(metric[key] for key in keys[:5]), *origins])
    configure()
    filename = f"comparison-{request_id[:12]}.csv"
    payload = upload_table(arguments.project, request_id, filename, stream.getvalue().encode(), COMPARISON_COLUMNS)
    if payload is None:
        return failure(request_id, "table_unavailable", True)
    return dispatch_study(body.base_id, action, request_id, arguments, payload,
                          "nightingale", "dataset_from_revision", "dataset")
