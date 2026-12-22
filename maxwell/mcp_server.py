"""MCP tools. Discovery is static: listing tools neither solves nor writes."""
from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations

from . import asks, handoffs, saved_studies, service

mcp = MCPServer("Maxwell's Hoard")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_health() -> dict:
    """Report that the solver answers, with its version. Opens no study and solves nothing."""
    return {"ok": True, "service": "maxwell-hoard", "version": service.VERSION}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_examples(example_id: str | None = None) -> dict | list:
    """List the worked commissions with family addresses or return one with its problem, variants and search setup."""
    return service.example(example_id) if example_id else service.example_list()


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_materials() -> list[dict]:
    """Nominal material library (E, nu, density, conductivity k, yield). Values are typical, not certified."""
    return service.materials()


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_check(problem: dict) -> dict:
    """Validate a problem without solving. Missing supports, materials or heat paths come back as concrete questions."""
    return service.check(problem)


@mcp.tool()
def maxwell_solve(problem: dict, refine: float = 1.0) -> dict:
    """Solve steady heat conduction ('thermal') or plane-stress linear elasticity ('elastic') on a rectangular profile with
    rectangular regions (materials, voids, heat sources, face convection). SI units, temperatures in C.
    Returns summary quantities, probes, requirement verdicts, energy/force balance and the assumptions. A safety-factor
    requirement needs yield strength for every material; zero convection does not anchor temperature. Saved as a record."""
    res = service.solve(problem, refine, field=False)
    return res


@mcp.tool()
def maxwell_stands_heat(path: str, power_w: float, material: str = "petg", ambient_c: float = 25.0, limit_c: float | None = None,
                        title: str = "", about: str | None = None) -> dict:
    """Does this part stand the heat? path: an STL of constant thickness in millimetres. Spreads power_w over the part, cools it with still
    air on both faces and compares its peak temperature with limit_c (by default, where the material stops being usable).
    Returns answer {verdict yes|partly|no|unknown, text {es, en}, facts} and saves the study."""
    return asks.stands_heat(path, power_w, material, ambient_c, limit_c, title, about)


@mcp.tool()
def maxwell_holds_weight(path: str, load_kg: float, material: str = "petg", held: str = "left", title: str = "", about: str | None = None) -> dict:
    """Does this part hold the weight? path: an STL of constant thickness in millimetres. Clamps one side of the profile
    (held: left, right, top or bottom), hangs load_kg from the opposite one in the plane of the plate and asks for a safety factor of 2.
    Returns answer {verdict yes|partly|no|unknown, text {es, en}, facts} and saves the study."""
    return asks.holds_weight(path, load_kg, material, held, title, about)


@mcp.tool()
def maxwell_refinement(problem: dict, quantities: list[str] | None = None, levels: list[float] | None = None) -> dict:
    """Mesh-refinement study: strictly increasing levels must produce finer meshes. Returns values, observed order,
    extrapolation, and whether a peak is converging or singular; repeated meshes do not establish convergence."""
    return service.study_refinement(problem, quantities, levels or [1, 2, 4])


@mcp.tool()
def maxwell_compare(problem: dict, variants: list[dict], refine: float = 1.0) -> dict:
    """Solve variants of a base problem. Each variant is {name, changes: {dotted.path: value}}; list items are addressed by id
    or label (e.g. 'regions.vent.x0', 'boundary.equipment.fy'). Returns verdicts against the problem requirements."""
    return service.study_compare(problem, variants, refine)


@mcp.tool()
def maxwell_design_search(problem: dict, parameters: list[dict], objective: dict, holdout: list[dict] | None = None,
                          finalists: int = 3, tradeoff: str | None = None) -> dict:
    """Inverse design over 1-3 meaningful parameters ({path, min, max, steps} or {path, values}). Searches on a coarse mesh,
    re-checks the best feasible candidates on a finer mesh and on held-out load cases, and returns a trade-off frontier."""
    return service.study_search(problem, parameters, objective, holdout, 1.0, 2.0, finalists, tradeoff)


@mcp.tool()
def maxwell_verify_reference(case: str | None = None, refine: float = 1.0) -> dict | list:
    """Run an analytical reference (cantilever, heated_plate, convective_wall) and report relative errors; without a case, list them with family addresses."""
    return service.verify(case, refine) if case else service.references()


@mcp.tool()
def maxwell_import_geometry(model_id: str | None = None, stl_path: str | None = None, problem: dict | None = None,
                            resolution_mm: float | None = None, thin_axis: str | None = None, units: str = "mm") -> dict:
    """Import a constant-thickness part as a Maxwell profile, from a Vulcan's Hoard model id (STL, fetched from its local
    API) or a local STL path. Openings become void regions at the stated resolution; the result merges into `problem`
    (keeping its physics, materials and conditions) and reports volume agreement and through-thickness consistency."""
    if bool(model_id) == bool(stl_path):
        return {"status": "invalid", "error": "give either model_id or stl_path", "questions": []}
    if model_id:
        return service.import_vulcan(model_id, problem, resolution_mm, thin_axis)
    import pathlib
    p = pathlib.Path(stl_path)
    if p.suffix.lower() != ".stl" or not p.is_file():
        return {"status": "invalid", "error": f"{stl_path} is not an existing .stl file", "questions": []}
    return service.import_stl(p.read_bytes(), problem, resolution_mm, thin_axis, units, p.stem)


@mcp.tool()
def maxwell_records(record_id: str | None = None, limit: int = 50) -> dict | list:
    """List saved studies with family addresses, or read one with its exact input, output and assumptions."""
    if record_id:
        try:
            from .saved_studies import editable_problem

            record = service.record(record_id)
            return {**record, "editable_problem": editable_problem(record)}
        except KeyError:
            return {"status": "invalid", "error": f"unknown record {record_id}"}
    return service.records(limit)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_compare_saved(base_id: str, candidate_id: str) -> dict:
    """Compare two saved solves without running the solver. Includes geometry references and metric units."""
    from .saved_studies import compare_saved

    try:
        return service._guard(lambda: compare_saved(base_id, candidate_id))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_replay_solve(record_id: str, field: bool = False) -> dict:
    """Recompute a saved solve using its original problem and mesh without creating a record."""
    from .saved_studies import replay_solve

    try:
        return service._guard(lambda: replay_solve(record_id, field))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool()
def maxwell_solve_variant(record_id: str, variant_id: int | None = None) -> dict:
    """Solve a saved comparison variant or search finalist. By default use the recommended finalist when available."""
    try:
        return service._guard(lambda: saved_studies.solve_study_variant(record_id, variant_id))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool()
def maxwell_thermal_case(record_id: str, power_w: float, area_mm: saved_studies.ThermalWindow | None = None,
                         name: str = "") -> dict:
    """Add a thermal load in watts to a saved solve. Optional rectangle coordinates are in millimetres."""
    case = saved_studies.ThermalCase(power_w=power_w, area_mm=area_mm, name=name)
    try:
        return service._guard(lambda: saved_studies.solve_thermal_case(record_id, case))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool()
def maxwell_refine_saved(record_id: str, levels: list[float] | None = None,
                         quantities: list[str] | None = None) -> dict:
    """Save a convergence study for a saved solve. Default levels include its recorded refinement factor."""
    setup = saved_studies.SavedRefinement(levels=levels, quantities=quantities)
    try:
        return service._guard(lambda: saved_studies.refine_saved_solve(record_id, setup))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool()
def maxwell_power_sweep(record_id: str, powers_w: list[float]) -> dict:
    """Compare additional whole-plate heat loads in watts without saving individual solves."""
    sweep = saved_studies.PowerSweep(powers_w=powers_w)
    try:
        return service._guard(lambda: saved_studies.solve_power_sweep(record_id, sweep))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool()
def maxwell_elastic_case(record_id: str, edge: str, fx: float = 0, fy: float = 0,
                         from_mm: float | None = None, to_mm: float | None = None, name: str = "") -> dict:
    """Add a force in newtons to an edge or segment of a saved elastic solve, preserving its supports."""
    case = saved_studies.ElasticCase(edge=edge, fx=fx, fy=fy, from_mm=from_mm, to_mm=to_mm, name=name)
    try:
        return service._guard(lambda: saved_studies.solve_elastic_case(record_id, case))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool()
def maxwell_publish_study(record_id: str) -> dict:
    """Publish a saved study's address, title and summary in central memory."""
    from .family import publish_record

    try:
        return publish_record(record_id)
    except KeyError:
        return {"ok": False, "kind": "missing"}


@mcp.tool()
def maxwell_from_variant(v: int, request_id: str, flow_id: str, origin: handoffs.Ref,
                         scope: dict, project: handoffs.Ref, payload: handoffs.Variant) -> dict:
    """Import an Atlas STL revision and save its ambient-temperature reference solve."""
    return handoffs.receive_variant(handoffs.VariantDelivery(
        v=v, request_id=request_id, flow_id=flow_id, origin=origin, scope=scope, project=project, payload=payload,
    ))


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def family_delivery_get(request_id: str) -> dict:
    """Read the receipt for a family delivery received by Maxwell."""
    return handoffs.incoming_receipt(request_id)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def maxwell_project_choices(query: str = "") -> dict:
    """Find active projects by name and return their family references and scope for a study handoff."""
    return handoffs.project_choices(query)


@mcp.tool()
def maxwell_send_study(record_id: str, action: str, project: handoffs.Ref | None = None,
                       scope: dict | None = None, design: handoffs.Ref | None = None) -> dict:
    """Send a saved study as a dataset, enclosure attachment, or Markdown project report."""
    try:
        return handoffs.send_study(record_id, action, handoffs.StudySend(project=project, scope=scope, design=design))
    except KeyError:
        return {"status": "failed", "code": "missing"}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_study_report(record_id: str, language: str = "es") -> dict:
    """Get a portable Markdown report for a saved study, including exact input and output."""
    try:
        record = service.record(record_id)
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}
    return {"uri": record["uri"], "markdown": saved_studies.study_report(record, language=language)}


@mcp.tool()
def maxwell_save_comparison(base_id: str, candidate_id: str) -> dict:
    """Save a comparison as a shareable study holding its measurements and input changes."""
    try:
        return service._guard(lambda: saved_studies.save_comparison(base_id, candidate_id))
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def maxwell_refinement_csv(record_id: str) -> dict:
    """Get CSV measurements with units and mesh details for a saved refinement study."""
    try:
        record = service.record(record_id)
    except KeyError:
        return {"status": "invalid", "error": "Saved study not found."}
    if record["kind"] != "refinement":
        return {"status": "invalid", "error": "This study has no refinement measurements."}
    return {"uri": record["uri"], "csv": handoffs.refinement_csv(record).decode()}


@mcp.tool()
def maxwell_send_comparison(base_id: str, candidate_id: str, project: handoffs.Ref | None = None,
                            scope: dict | None = None) -> dict:
    """Send a saved comparison with both revisions to the project's dataset service."""
    body = handoffs.ComparisonSend(base_id=base_id, candidate_id=candidate_id, project=project, scope=scope)
    try:
        return handoffs.send_comparison(body)
    except KeyError:
        return {"status": "failed", "code": "missing"}
    except saved_studies.ProblemError as error:
        return {"status": "failed", "code": "incompatible", "error": str(error)}


try:  # the skills this app carries, for the agent that connects
    from maxwell.hoard_link import skills as _family_skills
    _family_skills.attach(mcp, 'maxwell', root=__file__)
except Exception:  # noqa: BLE001 - the bridge works without them
    pass


def application():
    """The app's own routes by themselves, for the calls that arrive while it is closed. Making them writes nothing."""
    from fastapi import FastAPI

    from maxwell.family import router
    app = FastAPI()
    app.include_router(router)
    return app


def main() -> None:
    """Serve over stdio through the app's own route: in the running app when it is open, here when it is closed. Either way what
    an agent does is in the history of the app."""
    import os
    from pathlib import Path

    from maxwell.hoard_link.bridge import CatalogBridge
    CatalogBridge(app="maxwell", service="maxwell-hoard", package="maxwell", default_port=5243, title="Maxwell's Hoard", root=__file__,
                  token_file=Path(os.environ.get("MAXWELL_DATA") or Path(__file__).resolve().parents[1] / "data") / "mcp-token", default_timeout=3600, local=application).run_bridge()


if __name__ == "__main__":
    main()
