"""Family integration for saved engineering studies."""
from functools import lru_cache
import inspect
from ipaddress import ip_address
from typing import get_type_hints

import httpx
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ValidationError, create_model

from . import handoffs, service
from .hoard_link import agent_journal, fam_know, fam_known, fam_open, fam_related, fam_undo, family as hub
from .hoard_link.related_element import RELATED_JS
from .localization import request_language
from .model import ProblemError
from .saved_studies import METRICS, geometry_asset, geometry_ref, study_report

router = APIRouter()
RELATED_TIMEOUT_S = 4.0


def related_title(record: dict) -> str | None:
    title = record.get("name")
    if record.get("private") or not isinstance(title, str):
        return None
    return title if len(fam_related.distinctive_terms(title)) >= 2 else None


def _private(uri: str) -> bool:
    parsed = fam_open.parse(uri or "")
    if not parsed or parsed["app"] != "maxwell" or parsed["kind"] != "record":
        return False
    try:
        return bool(service.record(parsed["id"]).get("private"))
    except (KeyError, OSError, ValueError):
        return True


def known_about(**asked) -> dict:
    """What the memory already knows about a study; a private one is not asked about."""
    return {"ok": False, "reason": "declined"} if _private(asked.get("uri", "")) else fam_known.known(**asked)


def note_about(uri: str, text: str, **about) -> dict:
    return {"ok": False, "reason": "declined"} if _private(uri) else fam_known.note(uri, text, **about)


def _local_http(url: str | None) -> bool:
    try:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or parts.username or parts.password:
            return False
        return parts.hostname == "localhost" or ip_address(parts.hostname).is_loopback
    except (TypeError, ValueError):
        return False


@router.get(fam_related.SCRIPT_PATH, include_in_schema=False)
def related_script():
    return Response(RELATED_JS, media_type="application/javascript", headers={"Cache-Control": "no-cache"})


@router.get(fam_related.RELATED_PATH, include_in_schema=False)
def related_record(uri: str = ""):
    parsed = fam_open.parse(uri)
    answer = fam_related.declined()
    if parsed and parsed["app"] == "maxwell" and parsed["kind"] == "record":
        try:
            record = service.record(parsed["id"])
        except KeyError:
            pass
        except (OSError, ValueError):
            answer = {"ok": False, "reason": "record_error", "items": []}
        else:
            if title := related_title(record):
                answer = fam_related.related(
                    uri=record["uri"], title=title, scope=fam_related.DEFAULT_SCOPE,
                    exclude_app="maxwell", timeout_s=RELATED_TIMEOUT_S,
                )
                answer["apps"] = [
                    {**app, "url": app.get("url") if _local_http(app.get("url")) else None}
                    for app in answer.get("apps", [])
                ]
                answer.pop("error", None)
    return JSONResponse(answer, headers={"Cache-Control": "no-store"})



def publish_record(record_id: str) -> dict:
    record = service.record(record_id)
    if record.get("private"):
        return {"ok": False, "kind": "private"}
    output = record["output"]
    summary = output.get("summary", {})
    measurements = [
        f"{label}: {summary[key]:.8g} {unit}".rstrip()
        for key, unit, label, _ in METRICS.get(output.get("physics"), ())
        if summary.get(key) is not None
    ]
    measurements.extend(
        f'{row["labels"]["en"]}: {row["base"]:.8g} → {row["candidate"]:.8g} {row["unit"]} (Δ {row["delta"]:+.8g})'
        for row in output.get("metrics", [])
    )
    address = record["uri"]
    hub.configure("maxwell", str(service.data_dir()))
    result = fam_know.remember({
        "uri": address,
        "kind": "record",
        "title": record["name"],
        "text": "\n".join(measurements),
        "source": geometry_ref(record),
        "meta": {"study_kind": record["kind"], "physics": output.get("physics"), "verdict": output.get("verdict")},
    }, idempotency_key=address, timeout_s=6.0)
    return {key: result[key] for key in ("ok", "kind", "queued") if key in result} | {"uri": address}


@router.post("/api/studies/{record_id}/publish")
def publish_saved_study(record_id: str):
    try:
        return publish_record(record_id)
    except KeyError:
        return JSONResponse({"ok": False, "kind": "missing"}, status_code=404)



@router.post("/api/agent/maxwell_from_variant")
@router.post("/api/family/from-variant")
def receive_variant(delivery: handoffs.VariantDelivery):
    """Save an ambient reference solve from an exact project mesh revision."""
    return handoffs.receive_variant(delivery)


@router.get("/api/family/deliveries/{request_id}")
def delivery_receipt(request_id: str):
    return handoffs.incoming_receipt(request_id)



class ReceiptRequest(BaseModel):
    request_id: str


@router.post("/api/agent/family_delivery_get")
def get_delivery(body: ReceiptRequest):
    """Read the receipt for a family delivery received by Maxwell."""
    return handoffs.incoming_receipt(body.request_id)


class SavedStudies(BaseModel):
    record_id: str | None = None
    limit: int = 50


def read_studies(body: SavedStudies):
    """List saved studies with family addresses, or read one with its magnitudes, conditions and source geometry."""
    if body.record_id is None:
        return service.records(body.limit)
    try:
        return service.record(body.record_id)
    except KeyError:
        return {"status": "invalid", "error": f"unknown record {body.record_id}"}


class Health(BaseModel):
    pass


def health_status(_: Health):
    """Report that the solver answers, with its version. Opens no study and solves nothing."""
    return {"ok": True, "service": "maxwell-hoard", "version": service.VERSION}


class AgentCall(BaseModel):
    tool: str = ""
    name: str = ""
    arguments: dict


AGENT_TOOLS = {
    "maxwell_from_variant": (handoffs.VariantDelivery, receive_variant, False),
    "family_delivery_get": (ReceiptRequest, get_delivery, True),
    "maxwell_records": (SavedStudies, read_studies, True),
    "maxwell_health": (Health, health_status, True),
}


READING = {"maxwell_examples", "maxwell_materials", "maxwell_check", "maxwell_compare_saved", "maxwell_replay_solve", "maxwell_project_choices",
           "maxwell_study_report", "maxwell_refinement_csv"}


@lru_cache(maxsize=1)
def tool_table() -> dict:
    """Every tool of the stdio server, called here by the same name: its arguments come from the function itself."""
    from . import mcp_server

    table = dict(AGENT_TOOLS)
    for name, function in vars(mcp_server).items():
        if not name.startswith("maxwell_") or name in table or not callable(function):
            continue
        hints = get_type_hints(function)
        fields = {key: (hints[key], ... if item.default is inspect.Parameter.empty else item.default) for key, item in inspect.signature(function).parameters.items()}

        def handler(body, function=function):
            return function(**{key: getattr(body, key) for key in type(body).model_fields})

        handler.__doc__ = inspect.getdoc(function)
        table[name] = (create_model(name, **fields), handler, name in READING)
    return table


@router.get("/api/agent/tools")
def agent_tools():
    return {"contract": "shared", "app": "maxwell", "tools": [
        {"name": name, "description": handler.__doc__,
         "inputSchema": schema.model_json_schema(), "annotations": {"readOnlyHint": read_only}}
        for name, (schema, handler, read_only) in tool_table().items()
    ]}


@lru_cache(maxsize=4)
def history(folder) -> fam_undo.Changes:
    """What agents did in this app: who, in which conversation and with what."""
    return fam_undo.Changes(folder, app="maxwell")


@router.get("/api/agent/changes")
def agent_changes(request: Request):
    return JSONResponse(*fam_undo.serve(history(service.data_dir()), "GET", "/api/agent/changes", request.url.query))


@router.post("/api/agent/call")
def agent_call(call: AgentCall, request: Request):
    name = call.tool or call.name
    target = tool_table().get(name)
    if target is None:
        raise HTTPException(404, "Unknown tool")
    schema, handler, read_only = target
    try:
        arguments = schema.model_validate(call.arguments)
    except ValidationError:
        raise HTTPException(422, "Invalid tool arguments") from None
    if read_only:
        return handler(arguments)
    agent, session = (agent_journal.clean_identity(request.headers.get(header)) for header in ("x-agent-id", "x-agent-session"))
    return history(service.data_dir()).around(name, call.arguments, lambda: handler(arguments), agent=agent, session=session)


@router.get("/api/studies/projects")
def study_projects(q: str = ""):
    return handoffs.project_choices(q)


@router.post("/api/studies/{record_id}/send/{action}")
def send_saved_study(record_id: str, action: str, body: handoffs.StudySend):
    try:
        return handoffs.send_study(record_id, action, body, language=request_language.get())
    except KeyError:
        return JSONResponse({"status": "failed", "code": "missing"}, status_code=404)



@router.post("/api/studies/comparison/dataset")
def send_saved_comparison(body: handoffs.ComparisonSend):
    try:
        return handoffs.send_comparison(body)
    except KeyError:
        raise HTTPException(404, "Saved study not found.") from None
    except ProblemError as error:
        raise HTTPException(422, str(error)) from None


@router.get("/api/records/{record_id}/refinement.csv")
def download_refinement(record_id: str):
    try:
        record = service.record(record_id)
    except KeyError:
        raise HTTPException(404, "Saved study not found.") from None
    if record["kind"] != "refinement":
        raise HTTPException(404, "This study has no refinement measurements.")
    return Response(handoffs.refinement_csv(record), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="maxwell-refinement.csv"',
    })


@router.get("/api/records/{record_id}/report.md")
def download_study_report(record_id: str):
    try:
        record = service.record(record_id)
    except KeyError:
        raise HTTPException(404, "Saved study not found.") from None
    return Response(study_report(record, language=request_language.get()), media_type="text/markdown", headers={
        "Content-Disposition": 'attachment; filename="maxwell-study.md"',
    })


@router.get("/api/records/{record_id}/geometry.stl")
def exact_geometry(record_id: str):
    try:
        asset = geometry_asset(service.record(record_id))
    except KeyError:
        asset = None
    if not asset:
        raise HTTPException(404, "This study has no saved STL revision.")
    try:
        data = handoffs.exact_mesh(handoffs.Asset.model_validate(asset))
    except httpx.HTTPError:
        raise HTTPException(502, "The geometry source is unavailable.") from None
    if data is None:
        raise HTTPException(409, "The recorded STL revision is no longer available.")
    return Response(data, media_type="model/stl", headers={
        "Content-Disposition": 'attachment; filename="maxwell-geometry.stl"',
    })
