"""Reopen saved solves and compare their recorded outputs."""

from . import service
from .model import ProblemError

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
    return problem.get("project_context") or {key: delivery[key] for key in ("project", "scope") if key in delivery}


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
            "geometry_asset": geometry_asset(record)}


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
    return {"base": descriptor(base), "candidate": descriptor(candidate), "physics": physics, "metrics": rows}



def replay_solve(record_id: str, field: bool = True) -> dict:
    record = service.record(record_id)
    inputs = record.get("input") or {}
    if record.get("kind") != "solve" or not inputs.get("problem"):
        raise ProblemError("This record does not contain a saved solve.")
    result = service.solve(inputs["problem"], refine=inputs.get("refine", 1.0), field=field, save=False)
    if result["status"] == "solved":
        result.update(record_id=record_id, replayed=True)
    return result
