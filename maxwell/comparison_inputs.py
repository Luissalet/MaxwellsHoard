"""Diff the physical inputs of two saved solves."""

PHYSICAL_KEYS = (
    "domain", "thickness", "material", "materials", "mesh", "regions", "boundary", "face_convection",
    "gravity", "probes", "requirements",
)
MISSING = object()


def physical_input(record: dict) -> dict:
    inputs = record.get("input") or {}
    problem = inputs.get("problem") or {}
    model = {key: problem[key] for key in PHYSICAL_KEYS if key in problem}
    model["refine"] = inputs.get("refine", 1.0)
    return model


def indexed_rows(base: list, candidate: list) -> tuple[dict, dict]:
    for key in ("id", "label", "quantity"):
        if not all(isinstance(item, dict) and isinstance(item.get(key), str) and item[key]
                   for item in (*base, *candidate)):
            continue
        left = {item[key]: item for item in base}
        right = {item[key]: item for item in candidate}
        if len(left) == len(base) and len(right) == len(candidate):
            return left, right
    return dict(enumerate(base)), dict(enumerate(candidate))


def differences(base, candidate, path: str = "") -> list[dict]:
    if base == candidate:
        return []
    if isinstance(base, list) and isinstance(candidate, list):
        base, candidate = indexed_rows(base, candidate)
    if isinstance(base, dict) and isinstance(candidate, dict):
        rows = []
        for key in dict.fromkeys((*base, *candidate)):
            field = f"{path}.{key}" if path else str(key)
            rows.extend(differences(base.get(key, MISSING), candidate.get(key, MISSING), field))
        return rows
    kind = "added" if base is MISSING else "removed" if candidate is MISSING else "changed"
    return [{"path": path, "change": kind, "base": None if base is MISSING else base,
             "candidate": None if candidate is MISSING else candidate}]


def input_differences(base: dict, candidate: dict) -> list[dict]:
    return differences(physical_input(base), physical_input(candidate))
