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
from .saved_studies import METRICS, geometry_ref, study_context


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


def sent_receipts(record_id: str) -> list:
    path = service.data_dir() / "family-deliveries.sqlite"
    if not path.exists():
        return []
    with closing(sqlite3.connect(path)) as db:
        return [json.loads(row[0]) for row in db.execute("SELECT receipt FROM sent WHERE record_id = ?", (record_id,))]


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


def table_payload(record: dict, arguments: StudySend, request_id: str) -> dict | None:
    project = fam_open.parse(arguments.project.uri)
    if not project or project["app"] != "atlas" or project["kind"] != "project":
        return None
    content = measurement_table(record)
    result = call_tool("atlas", "atlas_file_upload", {
        "project_id": project["id"], "upload_id": request_id, "name": f'{record["id"]}.csv',
        "size": len(content), "offset": 0, "data": base64.b64encode(content).decode(),
    }, timeout_s=10)
    file = (result.get("data") or {}).get("file") or {}
    if not file.get("uri") or not file.get("revision"):
        return None
    return {
        "table": {"file": {"uri": file["uri"], "revision": file["revision"]}, "mime": "text/csv",
                  "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)},
        "columns": [{"name": "quantity", "type": "text"}, {"name": "value", "type": "number"},
                    {"name": "unit", "type": "text"}],
        "row_key": "quantity",
    }


def send_study(record_id: str, action: str, arguments: StudySend) -> dict:
    record = service.record(record_id)
    context = study_context(record)
    project = arguments.project or (Ref.model_validate(context["project"]) if context.get("project") else None)
    if project is None:
        return failure("", "missing_project")
    scope = arguments.scope if arguments.scope is not None else context.get("scope", {})
    arguments = arguments.model_copy(update={"project": project, "scope": scope})
    request_id = digest({"record": record_id, "action": action, "arguments": arguments.model_dump()})
    if record["kind"] != "solve":
        return failure(request_id, "needs_solve")
    for receipt in sent_receipts(record_id):
        if receipt["request_id"] == request_id:
            return receipt
    configure()
    if action == "dataset":
        target, tool, kind = "nightingale", "dataset_from_revision", "dataset"
        payload = table_payload(record, arguments, request_id)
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
