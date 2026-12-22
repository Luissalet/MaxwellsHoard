"""HTTP API and the workbench page."""
from __future__ import annotations

import pathlib
import os
import re
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import family, family_materials, pictures, service
from .hoard_link import fam_gestures, fam_known, fam_open, fam_related
from .hoard_link.copilot import install_copilot
from .saved_studies import (
    ElasticCase, PowerSweep, SavedRefinement, ThermalCase, editable_problem, refine_saved_solve, replay_solve,
    solve_elastic_case, solve_power_sweep, solve_study_variant, solve_thermal_case,
)
from .saved_studies_ui import install_saved_studies
from .localization import preferred_language, request_language

STATIC = pathlib.Path(__file__).resolve().parent / "static"
app = FastAPI(title="Maxwell's Hoard", version=service.VERSION)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.include_router(family.router)
fam_open.install_fastapi(app)
family_materials.install(app)
fam_known.install_fastapi(app, scope=fam_related.DEFAULT_SCOPE, ask=family.known_about, write_note=family.note_about)
family.hub.configure("maxwell", os.environ.get("MAXWELL_DATA", str(STATIC.parents[1] / "data")))  # the page reaches the Hub with this token from its first request
fam_gestures.install_fastapi(app, root=STATIC.parent)
install_copilot(app, "maxwell", os.environ.get("MAXWELL_DATA", str(STATIC.parents[1] / "data")), app_name="Maxwell's Hoard")


@app.middleware("http")
async def select_request_language(request: Request, call_next):
    token = request_language.set(preferred_language(request.headers.get("Accept-Language", "")))
    try:
        return await call_next(request)
    finally:
        request_language.reset(token)


class SolveIn(BaseModel):
    problem: dict[str, Any]
    refine: float = Field(1.0, gt=0, le=8)
    field: bool = True
    save: bool = True


class ReplayIn(BaseModel):
    field: bool = True


class VariantSolveIn(BaseModel):
    variant_id: int | None = None


class RefineIn(BaseModel):
    problem: dict[str, Any]
    quantities: list[str] | None = None
    levels: list[float] = [1, 2, 4]


class CompareIn(BaseModel):
    problem: dict[str, Any]
    variants: list[dict[str, Any]]
    refine: float = Field(1.0, gt=0, le=8)


class ImportIn(BaseModel):
    model_id: str | None = None
    stl_base64: str | None = None
    name: str = "uploaded STL"
    problem: dict[str, Any] | None = None
    resolution_mm: float | None = Field(None, gt=0)
    thin_axis: str | None = Field(None, pattern="^[xyz]$")
    units: str = "mm"


class SearchIn(BaseModel):
    problem: dict[str, Any]
    parameters: list[dict[str, Any]]
    objective: dict[str, Any]
    holdout: list[dict[str, Any]] | None = None
    search_refine: float = Field(1.0, gt=0, le=4)
    check_refine: float = Field(2.0, gt=0, le=8)
    finalists: int = Field(3, ge=1, le=8)
    tradeoff: str | None = None


def _ok(res):
    if isinstance(res, dict) and res.get("status") in ("invalid", "needs-input"):
        raise HTTPException(422, res)
    return res


@app.get("/")
def home(record: str | None = None):
    if record and re.fullmatch(r"pair-[a-f0-9]{64}", record):
        return RedirectResponse(f"/studies/{record}?arrival=family")
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    language = request_language.get()
    return HTMLResponse(page.replace('<html lang="en"', f'<html lang="{language}"', 1),
                        headers={"Content-Language": language, "Vary": "Accept-Language"})


@app.get("/api/health")
def health():
    return {"service": "maxwell-hoard", "version": service.VERSION}


@app.get("/api/materials")
def materials():
    return service.materials()


@app.get("/api/examples")
def examples():
    return service.example_list()


@app.get("/api/examples/{example_id}")
def example(example_id: str):
    try:
        return service.example(example_id)
    except KeyError:
        raise HTTPException(404, "unknown example")


@app.post("/api/check")
def check(body: dict[str, Any]):
    return service.check(body.get("problem", body))


@app.post("/api/solve")
def solve(body: SolveIn):
    return _ok(service.solve(body.problem, body.refine, body.field, body.save))


@app.post("/api/refinement")
def refinement(body: RefineIn):
    return _ok(service.study_refinement(body.problem, body.quantities, body.levels))


@app.post("/api/compare")
def compare(body: CompareIn):
    return _ok(service.study_compare(body.problem, body.variants, body.refine))


@app.post("/api/search")
def search(body: SearchIn):
    return _ok(service.study_search(body.problem, body.parameters, body.objective, body.holdout,
                                    body.search_refine, body.check_refine, body.finalists, body.tradeoff))


@app.post("/api/import")
def import_geometry(body: ImportIn):
    if bool(body.model_id) == bool(body.stl_base64):
        raise HTTPException(422, {"status": "invalid", "error": "give either model_id (Vulcan) or stl_base64", "questions": []})
    if body.model_id:
        return _ok(service.import_vulcan(body.model_id, body.problem, body.resolution_mm, body.thin_axis))
    import base64
    import binascii
    try:
        data = base64.b64decode(body.stl_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(422, {"status": "invalid", "error": "stl_base64 is not valid base64", "questions": []})
    return _ok(service.import_stl(data, body.problem, body.resolution_mm, body.thin_axis, body.units, body.name))


@app.get("/api/references")
def references():
    return service.references()


@app.post("/api/references/{case}")
def verify(case: str, refine: float = Query(1.0, gt=0, le=8)):
    return _ok(service.verify(case, refine))


@app.get("/api/records")
def records(limit: int = 100):
    return service.records(limit)


@app.post("/api/records/{record_id}/replay")
def replay_record(record_id: str, body: ReplayIn):
    try:
        return _ok(service._guard(lambda: replay_solve(record_id, body.field)))
    except KeyError:
        raise HTTPException(404, "unknown record") from None


@app.post("/api/records/{record_id}/thermal-case")
def thermal_case(record_id: str, body: ThermalCase):
    try:
        return _ok(service._guard(lambda: solve_thermal_case(record_id, body)))
    except KeyError:
        raise HTTPException(404, "unknown record") from None


@app.post("/api/records/{record_id}/mesh-study")
def saved_mesh_study(record_id: str, body: SavedRefinement):
    try:
        return _ok(service._guard(lambda: refine_saved_solve(record_id, body)))
    except KeyError:
        raise HTTPException(404, "unknown record") from None


@app.post("/api/records/{record_id}/power-sweep")
def power_sweep(record_id: str, body: PowerSweep):
    try:
        return _ok(service._guard(lambda: solve_power_sweep(record_id, body)))
    except KeyError:
        raise HTTPException(404, "unknown record") from None


@app.post("/api/records/{record_id}/elastic-case")
def elastic_case(record_id: str, body: ElasticCase):
    try:
        return _ok(service._guard(lambda: solve_elastic_case(record_id, body)))
    except KeyError:
        raise HTTPException(404, "unknown record") from None


@app.post("/api/records/{record_id}/variant-solve")
def saved_variant(record_id: str, body: VariantSolveIn):
    try:
        return _ok(service._guard(lambda: solve_study_variant(record_id, body.variant_id)))
    except KeyError:
        raise HTTPException(404, "unknown record") from None


@app.get("/api/records/{record_id}/field.png")
def record_picture(record_id: str):
    try:
        picture = pictures.record_png(record_id)
    except (KeyError, service.ProblemError):
        picture = None
    if picture is None:
        raise HTTPException(404, "This study has no field map.")
    return Response(picture, media_type="image/png", headers={"Cache-Control": "private, max-age=86400"})


@app.get("/api/records/{record_id}")
def record(record_id: str, response: Response):
    try:
        record = service.record(record_id)
    except KeyError:
        raise HTTPException(404, "unknown record") from None
    except (OSError, ValueError):
        raise HTTPException(500, "saved record could not be read") from None
    response.headers["Cache-Control"] = "no-store"
    return {**record, "editable_problem": editable_problem(record), "related": family.related_title(record) is not None}


install_saved_studies(app)
