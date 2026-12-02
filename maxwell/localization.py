"""Language selection for the workbench's localized messages."""

from contextvars import ContextVar

from .model import ProblemError

request_language = ContextVar("request_language", default="en")


def preferred_language(accept_language: str) -> str:
    """Choose the best supported language, retaining the header order for ties."""
    preferred, best_quality = "en", 0.0
    for entry in accept_language.split(","):
        tag, _, parameters = entry.partition(";")
        language = tag.strip().lower().partition("-")[0]
        if language not in {"en", "es"}:
            continue
        name, _, value = parameters.partition("=")
        try:
            quality = float(value) if name.strip().lower() == "q" else 1.0
        except ValueError:
            continue
        if best_quality < quality <= 1:
            preferred, best_quality = language, quality
    return preferred


def temperature_conflict(first: dict, second: dict) -> ProblemError:
    edge = second["edge"]
    a = f"'{first['label']}' ({first['value']:g} °C)"
    b = f"'{second['label']}' ({second['value']:g} °C)"
    if request_language.get() == "es":
        side = {"left": "izquierdo", "right": "derecho", "bottom": "inferior", "top": "superior"}[edge]
        return ProblemError(
            f"Las condiciones de temperatura {a} y {b} se solapan en el borde {side}.",
            [f"¿Qué temperatura debe aplicarse en el tramo común del borde {side}?"],
        )
    return ProblemError(
        f"temperature conditions {a} and {b} overlap on the {edge} edge",
        [f"Which temperature should apply on the overlapping segment of the {edge} edge?"],
    )
