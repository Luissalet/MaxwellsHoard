"""Native receipts and project transfers for family handoffs."""

import hashlib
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


def receive_variant(delivery: VariantDelivery) -> dict:
    payload = delivery.payload
    request_id = delivery.request_id
    fingerprint = digest(delivery.model_dump())
    existing = incoming_receipt(request_id, fingerprint)
    if existing["status"] != "missing":
        return existing
    try:
        data = download_mesh(payload.mesh)
    except httpx.HTTPError:
        return failure(request_id, "source_unavailable", True)
    if data is None or len(data) != payload.mesh.size_bytes or hashlib.sha256(data).hexdigest() != payload.mesh.sha256:
        return failure(request_id, "revision_unavailable", True)

    try:
        name = f"Thermal baseline · {fam_open.parse(delivery.origin.uri)['id']}" if fam_open.parse(delivery.origin.uri) else "Thermal baseline"
        imported = profile_from_stl(data, units=payload.unit, name=name)
        profile = imported["profile"]
        profile["domain"]["source_ref"] = delivery.origin.model_dump(exclude_none=True)
        problem = service.merge_profile({
            "name": name, "physics": "thermal", "material": payload.material,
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
