"""Reopen saved solves and compare their recorded outputs."""

import hashlib
import json

from pydantic import BaseModel

from . import service
from .comparison_inputs import input_differences
from .model import ProblemError, apply_changes

METRICS = {
    "thermal": (
        ("min_temperature", "°C", "Minimum temperature", "Temperatura mínima"),
        ("max_temperature", "°C", "Maximum temperature", "Temperatura máxima"),
    ),
    "elastic": (
        ("max_displacement", "m", "Maximum displacement", "Desplazamiento máximo"),
        ("max_von_mises", "Pa", "Peak von Mises stress", "Tensión máxima de von Mises"),
        ("mass", "kg", "Mass", "Masa"),
        ("safety_factor", "", "Yield safety factor", "Factor de seguridad frente al límite elástico"),
    ),
}


def record_address(record_id: str) -> str:
    return service.item_uri("record", record_id)


def geometry_ref(record: dict) -> dict | None:
    problem = (record.get("input") or {}).get("problem") or {}
    domain = problem.get("domain") or {}
    return domain.get("source_ref") or ({"uri": domain["source_uri"]} if domain.get("source_uri") else None)


def geometry_asset(record: dict) -> dict | None:
    inputs = record.get("input") or {}
    domain = (inputs.get("problem") or {}).get("domain") or {}
    delivery = inputs.get("delivery") or {}
    return domain.get("source_asset") or (delivery.get("payload") or {}).get("mesh")


def study_context(record: dict) -> dict:
    inputs = record.get("input") or {}
    problem = inputs.get("problem") or {}
    delivery = inputs.get("delivery") or {}
    return problem.get("project_context") or inputs.get("project_context") or {key: delivery[key] for key in ("project", "scope") if key in delivery}


def editable_problem(record: dict) -> dict | None:
    inputs = record.get("input") or {}
    problem = inputs.get("problem")
    if not problem or not inputs.get("delivery"):
        return problem
    delivery = inputs["delivery"]
    domain = {**(problem.get("domain") or {}), "source_asset": geometry_asset(record),
              "source_unit": delivery["payload"]["unit"]}
    return {**problem, "domain": domain, "project_context": study_context(record)}


def descriptor(record: dict) -> dict:
    return {**{key: record.get(key) for key in ("id", "kind", "name", "created")},
            "uri": record_address(record["id"]), "geometry": geometry_ref(record),
            "geometry_asset": geometry_asset(record), "designs": attached_designs(record["id"])}


def attached_designs(record_id: str) -> list[dict]:
    """The electronics records this study was attached to, as the receiving app confirmed them."""
    from .handoffs import sent_receipts

    return [receipt["result"] for receipt in sent_receipts(record_id, "enclosure")]


def compare_saved(base_id: str, candidate_id: str) -> dict:
    base, candidate = service.record(base_id), service.record(candidate_id)
    outputs = [record["output"] for record in (base, candidate)]
    physics = outputs[0].get("physics")
    if (base["kind"] != "solve" or candidate["kind"] != "solve"
            or physics not in METRICS or physics != outputs[1].get("physics")):
        raise ProblemError("Select two saved solves with the same physics.")

    before, after = (output.get("summary", {}) for output in outputs)
    metrics = list(METRICS[physics])
    if physics == "thermal":
        common_regions = before.get("region_avg_temperature", {}).keys() & after.get("region_avg_temperature", {}).keys()
        metrics.extend((f"region_avg_temperature:{key}", "°C", f"Mean in {key}", f"Media en {key}")
                       for key in sorted(common_regions))
        before, after = ({**summary, **{f"region_avg_temperature:{key}": value
                                       for key, value in summary.get("region_avg_temperature", {}).items()}}
                         for summary in (before, after))
    rows = []
    for key, unit, english, spanish in metrics:
        first, second = before.get(key), after.get(key)
        if first is not None and second is not None:
            rows.append({"quantity": key, "unit": unit, "labels": {"en": english, "es": spanish},
                         "base": first, "candidate": second, "delta": second - first})
    return {"base": descriptor(base), "candidate": descriptor(candidate), "physics": physics,
            "metrics": rows, "input_changes": input_differences(base, candidate)}



def save_comparison(base_id: str, candidate_id: str) -> dict:
    key = hashlib.sha256(json.dumps([base_id, candidate_id]).encode()).hexdigest()
    record_id = f"pair-{key}"
    try:
        existing = service.record(record_id)
    except KeyError:
        result = compare_saved(base_id, candidate_id)
        base, candidate = service.record(base_id), service.record(candidate_id)
        inputs = {"base_id": base_id, "candidate_id": candidate_id}
        context = study_context(base)
        if context and context == study_context(candidate):
            inputs["project_context"] = context
        if base.get("private") or candidate.get("private"):
            inputs["problem"] = {"private": True}
        result["name"] = f'{base["name"]} ↔ {candidate["name"]}'
        service._save("pair", inputs, result, record_id=record_id)
        existing = service.record(record_id)
    return descriptor(existing)


def replay_solve(record_id: str, field: bool = True) -> dict:
    record = service.record(record_id)
    inputs = record.get("input") or {}
    if record.get("kind") != "solve" or not inputs.get("problem"):
        raise ProblemError("This record does not contain a saved solve.")
    result = service.solve(inputs["problem"], refine=inputs.get("refine", 1.0), field=field, save=False)
    if result["status"] == "solved":
        result.update(record_id=record_id, replayed=True)
    return result



class ThermalWindow(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float


class ThermalCase(BaseModel):
    power_w: float
    area_mm: ThermalWindow | None = None
    name: str = ""


def solve_thermal_case(record_id: str, case: ThermalCase) -> dict:
    record = service.record(record_id)
    problem = editable_problem(record)
    if record.get("kind") != "solve" or not problem or problem.get("physics") != "thermal":
        raise ProblemError("Choose a saved thermal solve as the base.")
    source = thermal_source(problem, case.area_mm, case.power_w)
    variant = {**problem, "regions": [*(problem.get("regions") or []), source]}
    return solve_load_case(record, variant, case.name.strip() or f'{record["name"]} · {case.power_w:+g} W')


def thermal_source(problem: dict, area_mm: ThermalWindow | None, power_w: float) -> dict:
    if area_mm is not None:
        area = {key: value / 1000 for key, value in area_mm.model_dump().items()}
    else:
        area = {"x0": 0.0, "y0": 0.0, "x1": problem["domain"]["width"], "y1": problem["domain"]["height"]}
    ids = {region.get("id") for region in problem.get("regions") or []}
    source_id = "added-heat"
    while source_id in ids:
        source_id += "-next"
    return {"id": source_id, **area, "power": power_w}


class PowerSweep(BaseModel):
    powers_w: list[float]


def solve_power_sweep(record_id: str, sweep: PowerSweep) -> dict:
    record = service.record(record_id)
    problem = editable_problem(record)
    if record.get("kind") != "solve" or not problem or problem.get("physics") != "thermal":
        raise ProblemError("Choose a saved thermal solve as the base.")
    source = thermal_source(problem, None, 0)
    problem = {**problem, "regions": [*(problem.get("regions") or []), source],
               "power_sweep": {"base_id": record_id, "base_uri": record_address(record_id), "powers_w": sweep.powers_w}}
    path = f'regions.{source["id"]}.power'
    variants = [{"name": f"{power:+g} W", "changes": {path: power}} for power in sweep.powers_w]
    return service.study_compare(problem, variants, refine=record["input"].get("refine", 1.0))



class ElasticCase(BaseModel):
    edge: str
    fx: float = 0.0
    fy: float = 0.0
    from_mm: float | None = None
    to_mm: float | None = None
    name: str = ""


def solve_elastic_case(record_id: str, case: ElasticCase) -> dict:
    record = service.record(record_id)
    problem = editable_problem(record)
    if record.get("kind") != "solve" or not problem or problem.get("physics") != "elastic":
        raise ProblemError("Choose a saved elastic solve as the base.")
    boundaries = problem.get("boundary") or []
    force = {"type": "force", "label": f"added-force-{len(boundaries) + 1}",
             "edge": case.edge, "fx": case.fx, "fy": case.fy}
    for key, value in (("from", case.from_mm), ("to", case.to_mm)):
        if value is not None:
            force[key] = value / 1000
    variant = {**problem, "boundary": [*boundaries, force]}
    label = case.name.strip() or f'{record["name"]} · ({case.fx:+g}, {case.fy:+g}) N'
    return solve_load_case(record, variant, label)


def solve_load_case(record: dict, variant: dict, name: str) -> dict:
    record_id = record["id"]
    variant["name"] = name
    variant["derived_from"] = {"id": record_id, "uri": record_address(record_id)}
    result = service.solve(variant, refine=record["input"].get("refine", 1.0), field=False)
    return {**result, "base_id": record_id}


def study_variants(record: dict) -> list[dict]:
    inputs = record.get("input") or {}
    output = record.get("output") or {}
    if record.get("kind") == "compare":
        return [{"id": index, "name": variant.get("name"), "changes": variant.get("changes") or {}}
                for index, variant in enumerate(inputs.get("variants") or [])]
    if record.get("kind") == "search":
        recommended = output.get("recommended")
        finalists = output.get("finalists") or []
        if recommended:
            return [recommended, *(row for row in finalists if row["id"] != recommended["id"])]
        return finalists
    return []


def solve_study_variant(record_id: str, variant_id: int | None = None) -> dict:
    record = service.record(record_id)
    choices = study_variants(record)
    if not choices:
        raise ProblemError("This study has no saved variants to solve.")
    variant = choices[0] if variant_id is None else next((row for row in choices if row["id"] == variant_id), None)
    if variant is None:
        raise ProblemError("This variant is not part of the saved study.")
    inputs = record["input"]
    problem = apply_changes(editable_problem(record), variant["changes"])
    label = variant.get("name") or f'#{variant["id"] + 1}'
    problem["name"] = f'{record["name"]} · {label}'
    problem["from_study"] = {"id": record_id, "uri": record_address(record_id), "variant_id": variant["id"],
                             "changes": variant["changes"]}
    refine = inputs.get("check_refine", 2.0) if record["kind"] == "search" else inputs.get("refine", 1.0)
    return service.solve(problem, refine=refine, field=False)



def study_report(record: dict, language: str = "es") -> str:
    spanish = language == "es"
    output = record.get("output") or {}
    title = str(record.get("name") or record["id"]).replace("\n", " ").replace("\r", " ")
    address = record_address(record["id"])
    source = geometry_ref(record)
    asset = geometry_asset(record)
    inputs = record.get("input") or {}
    problem = inputs.get("problem") or {}
    parent = problem.get("derived_from") or problem.get("from_study") or {}
    parts = [f"# {title}", "", f"`{address}`", ""]
    if record.get("created"):
        parts += [str(record["created"]), ""]
    links = (
        ("Estudio de origen" if spanish else "Source study", parent),
        ("Modelo de origen" if spanish else "Source model", source),
        ("Archivo de geometría" if spanish else "Geometry file", asset["file"] if asset else None),
    )
    for caption, ref in links:
        if ref and ref.get("uri"):
            identity = " · ".join(str(ref[key]) for key in ("uri", "revision", "locator") if ref.get(key))
            parts.append(f"- {caption} · `{identity}`")
    values = output.get("summary") or {}
    rows = [(es if spanish else en, values[key], unit)
            for key, unit, en, es in METRICS.get(output.get("physics"), ()) if values.get(key) is not None]
    if rows:
        headings = ("Magnitud", "Valor", "Unidad") if spanish else ("Quantity", "Value", "Unit")
        parts += ["", "| " + " | ".join(headings) + " |", "| --- | ---: | --- |"]
        parts.extend(f"| {label} | {value:.10g} | {unit} |" for label, value, unit in rows)
    if output.get("metrics"):
        headings = ("Magnitud", "Base", "Candidato", "Diferencia", "Unidad") if spanish else (
            "Quantity", "Base", "Candidate", "Difference", "Unit")
        parts += ["", "| " + " | ".join(headings) + " |", "| --- | ---: | ---: | ---: | --- |"]
        lang = "es" if spanish else "en"
        parts.extend(
            f'| {row["labels"][lang]} | {row["base"]:.10g} | {row["candidate"]:.10g} | {row["delta"]:.10g} | {row["unit"]} |'
            for row in output["metrics"])
    for caption, value in (("Entrada" if spanish else "Input", inputs), ("Resultado" if spanish else "Result", output)):
        parts += ["", f"## {caption}", "", "```json", json.dumps(value, ensure_ascii=False, indent=2), "```"]
    return "\n".join(parts) + "\n"



class SavedRefinement(BaseModel):
    levels: list[float] | None = None
    quantities: list[str] | None = None


def default_refinement_levels(record: dict) -> list[float]:
    scale = record["input"].get("refine", 1.0)
    first = scale if scale <= 2 else scale / 4
    return [first, 2 * first, 4 * first]


def refine_saved_solve(record_id: str, setup: SavedRefinement) -> dict:
    record = service.record(record_id)
    problem = editable_problem(record)
    if record.get("kind") != "solve" or not problem:
        raise ProblemError("Choose a saved solve as the base.")
    problem = {**problem, "refinement_source": {"id": record_id, "uri": record_address(record_id)}}
    levels = default_refinement_levels(record) if setup.levels is None else setup.levels
    return service.study_refinement(problem, quantities=setup.quantities, levels=levels)


def refinement_quantity(quantity: str, lang: str = "en") -> tuple[str, str]:
    for values in METRICS.values():
        for key, unit, english, spanish in values:
            if key == quantity:
                return (spanish if lang == "es" else english), unit
    kind = quantity.split(":", 1)[0]
    if kind == "probe":
        kind = quantity.rsplit(":", 1)[-1]
    units = {"region_avg_temperature": "°C", "probe_temperature": "°C", "temperature": "°C",
             "probe_displacement": "m", "displacement": "m", "max_abs_ux": "m", "max_abs_uy": "m",
             "probe_von_mises": "Pa", "von_mises": "Pa", "ux": "m", "uy": "m"}
    return quantity, units.get(kind, "")
