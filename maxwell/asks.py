"""Does it stand the heat, does it hold the weight? A plain answer about a part another app is showing."""
from __future__ import annotations

import pathlib

from . import service
from .geometry_import import profile_from_stl
from .model import MATERIALS, ProblemError

# Where a part of each material stops being usable, for a first answer; it can be given in the question.
LIMIT_C = {"abs": 85.0, "pla": 55.0, "petg": 70.0, "fr4_board": 105.0, "aluminium_6061_t6": 150.0, "steel_s235": 300.0, "copper": 150.0}
STILL_AIR = {"h": 8.0, "sides": 2}
SAFETY = 2.0
GRAVITY = 9.81
OPPOSITE = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}
SIDES = {"left": ("por la izquierda", "on the left"), "right": ("por la derecha", "on the right"), "top": ("por arriba", "at the top"), "bottom": ("por abajo", "at the bottom")}


def _es(value: float, digits: int = 0) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _sure(value: float) -> tuple[str, str]:
    digits = 0 if abs(value) >= 10 else 1
    return _es(value, digits), f"{value:.{digits}f}"


def _answer(verdict: str, es: str, en: str, facts=()) -> dict:
    return {"verdict": verdict, "text": {"es": es, "en": en}, "facts": [{"label": {"es": a, "en": b}, "value": value} for a, b, value in facts]}


def _material(key: str) -> str:
    name = str(key or "").strip().lower()
    if name in MATERIALS:
        return name
    found = [known for known, row in MATERIALS.items() if name and (known.startswith(name) or name in row["label"].lower())]
    if not found:
        raise ProblemError(f"unknown material '{key}'", ["Pick one of: " + ", ".join(sorted(MATERIALS))])
    return found[0]


def _part(path: str, title: str, about: str | None) -> dict:
    file = pathlib.Path(path)
    if file.suffix.lower() != ".stl" or not file.is_file():
        raise ProblemError(f"{path} is not an existing .stl file")
    problem = service.merge_profile({}, profile_from_stl(file.read_bytes(), name=title or file.stem)["profile"])
    if about:
        problem["domain"]["source_uri"] = about
    return problem


def _refused(error: ProblemError) -> dict:
    """The part or the question is outside what this calculation can say."""
    plate = "constant-thickness" in str(error)
    es = "No se puede decir: la pieza no es una placa de grosor constante." if plate else f"No se puede decir: {error}."
    en = "It cannot say: the part is not a plate of constant thickness." if plate else f"It cannot say: {error}."
    return {"status": "invalid", "error": str(error), "questions": error.questions, "answer": _answer("unknown", es, en)}


def _done(result: dict, answer: dict) -> dict:
    return {**{key: result[key] for key in ("status", "name", "record_id", "summary", "requirements", "verdict", "assumptions")},
            "uri": service.item_uri("record", result["record_id"]), "answer": answer}


def stands_heat(path: str, power_w: float, material: str = "petg", ambient_c: float = 25.0, limit_c: float | None = None, title: str = "", about: str | None = None) -> dict:
    try:
        if not power_w > 0:
            raise ProblemError("the power must be above zero")
        material = _material(material)
        limit = float(limit_c) if limit_c is not None else LIMIT_C.get(material, 100.0)
        problem = _part(path, title, about)
        size = problem["domain"]
        problem = {**problem, "physics": "thermal", "material": material, "name": f"{problem['name']}, {power_w:g} W",
                   "face_convection": {**STILL_AIR, "t_inf": ambient_c}, "requirements": [{"quantity": "max_temperature", "max": limit}],
                   "regions": [*problem["regions"], {"id": "heat", "x0": 0.0, "y0": 0.0, "x1": size["width"], "y1": size["height"], "power": power_w}]}
        result = service.solve(problem, field=False)
        if result["status"] != "solved":
            raise ProblemError(result["error"], result["questions"])
    except ProblemError as error:
        return _refused(error)
    peak = result["summary"]["max_temperature"]
    most = power_w * (limit - ambient_c) / (peak - ambient_c)
    verdict = "no" if peak > limit else "partly" if peak > limit - 10 else "yes"
    (hot_es, hot_en), (most_es, most_en) = _sure(peak), _sure(most)
    es = {"yes": f"Aguanta: con {_es(power_w, 1 if power_w % 1 else 0)} W se queda en {hot_es} °C.", "partly": f"Aguanta por poco: llega a {hot_es} °C y el límite son {_es(limit)} °C.",
          "no": f"No aguanta: llega a {hot_es} °C y el límite son {_es(limit)} °C."}[verdict]
    en = {"yes": f"It stands it: with {power_w:g} W it stays at {hot_en} °C.", "partly": f"Only just: it reaches {hot_en} °C and the limit is {limit:.0f} °C.",
          "no": f"It does not: it reaches {hot_en} °C and the limit is {limit:.0f} °C."}[verdict]
    label = MATERIALS[material]["label"]
    return _done(result, _answer(verdict, es, en, [("Aguanta hasta", "Stands up to", f"{most_en} W"), ("Material", "Material", label), ("Aire", "Air", f"{ambient_c:g} °C")]))


def holds_weight(path: str, load_kg: float, material: str = "petg", held: str = "left", title: str = "", about: str | None = None) -> dict:
    try:
        if not load_kg > 0:
            raise ProblemError("the weight must be above zero")
        if held not in OPPOSITE:
            raise ProblemError("held must be left, right, top or bottom")
        material = _material(material)
        problem = _part(path, title, about)
        problem = {**problem, "physics": "elastic", "material": material, "name": f"{problem['name']}, {load_kg:g} kg", "gravity": GRAVITY,
                   "requirements": [{"quantity": "safety_factor", "min": SAFETY}],
                   "boundary": [{"edge": held, "type": "fixed", "label": "support"}, {"edge": OPPOSITE[held], "type": "force", "fy": -load_kg * GRAVITY, "label": "weight"}]}
        result = service.solve(problem, field=False)
        if result["status"] != "solved":
            raise ProblemError(result["error"], result["questions"])
    except ProblemError as error:
        return _refused(error)
    factor, bend = result["summary"]["safety_factor"], result["summary"]["max_displacement"] * 1000
    most = load_kg * factor / SAFETY
    verdict = "no" if factor < 1 else "partly" if factor < SAFETY else "yes"
    (most_es, most_en), side = _sure(most), SIDES[held]
    kg_es = _es(load_kg, 1 if load_kg % 1 else 0)
    es = {"yes": f"Aguanta {kg_es} kg sujeta {side[0]}.", "partly": f"Aguanta {kg_es} kg por poco: con margen, solo {most_es} kg.", "no": f"No aguanta {kg_es} kg: con margen, solo {most_es} kg."}[verdict]
    en = {"yes": f"It holds {load_kg:g} kg fixed {side[1]}.", "partly": f"It only just holds {load_kg:g} kg: with some margin, {most_en} kg.", "no": f"It does not hold {load_kg:g} kg: with some margin, only {most_en} kg."}[verdict]
    return _done(result, _answer(verdict, es, en, [("Aguanta hasta", "Holds up to", f"{most_en} kg"), ("Se dobla", "It bends", f"{bend:.2g} mm"), ("Material", "Material", MATERIALS[material]["label"])]))
