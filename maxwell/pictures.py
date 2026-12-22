"""The colour map of a solved field as a PNG, drawn with NumPy alone."""
from __future__ import annotations

from functools import lru_cache
import struct
import zlib

import numpy as np

from . import service
from .saved_studies import replay_solve

STOPS = np.array([[0, 0, 4], [59, 15, 112], [140, 41, 129], [222, 73, 104], [254, 159, 109], [252, 253, 191]], float)


def png(pixels: np.ndarray) -> bytes:
    height, width, _ = pixels.shape
    rows = np.concatenate([np.zeros((height, 1), np.uint8), pixels.reshape(height, -1)], axis=1).tobytes()
    chunk = lambda name, body: struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b"")


def field_png(field: dict, quantity: str | None = None, width: int = 720) -> bytes:
    """The mesh is a grid with holes: the values go to the grid and are read between its lines."""
    values = np.asarray(field["values"][quantity or ("temperature" if "temperature" in field["values"] else "von_mises")], float)
    x, y = np.asarray(field["x"]), np.asarray(field["y"])
    xs, ys = np.unique(x), np.unique(y)
    grid = np.full((len(ys), len(xs)), np.nan)
    grid[np.searchsorted(ys, y), np.searchsorted(xs, x)] = values
    height = max(24, min(900, round(width * field["height"] / field["width"])))
    px, py = (np.arange(width) + .5) / width * field["width"], (1 - (np.arange(height) + .5) / height) * field["height"]
    i, j = np.clip(np.searchsorted(xs, px) - 1, 0, len(xs) - 2), np.clip(np.searchsorted(ys, py) - 1, 0, len(ys) - 2)
    u, v = (px - xs[i]) / (xs[i + 1] - xs[i]), ((py - ys[j]) / (ys[j + 1] - ys[j]))[:, None]
    shown = (grid[j][:, i] * (1 - u) + grid[j][:, i + 1] * u) * (1 - v) + (grid[j + 1][:, i] * (1 - u) + grid[j + 1][:, i + 1] * u) * v
    for region in field.get("regions") or []:
        if region.get("void"):
            shown[np.ix_((py > region["y0"]) & (py < region["y1"]), (px > region["x0"]) & (px < region["x1"]))] = np.nan
    low, high = np.nanmin(values), np.nanmax(values)
    level = np.clip((shown - low) / ((high - low) or 1), 0, 1)
    solid = np.isfinite(level)
    level = np.where(solid, level, 0) * (len(STOPS) - 1)
    base = np.minimum(level.astype(int), len(STOPS) - 2)
    colour = STOPS[base] + (STOPS[base + 1] - STOPS[base]) * (level - base)[..., None]
    return png(np.dstack([colour, np.where(solid, 255, 0)]).round().astype(np.uint8))


@lru_cache(maxsize=64)
def _saved(folder: str, record_id: str) -> bytes | None:
    result = replay_solve(record_id, True)
    return field_png(result["field"]) if result.get("field") else None


def record_png(record_id: str) -> bytes | None:
    """A saved solve keeps its input, not its map: the map is solved again and kept in memory."""
    return _saved(str(service.data_dir()), record_id)
