"""Grows a figure along a mirror line. Only one half is made, the other is its reflection."""

from dataclasses import dataclass
from random import Random

import numpy as np
import shapely
from shapely import Polygon

from .horns import GAP, HALF, Cut, horns


@dataclass
class Growth:
    shape: Polygon
    """Stands on the x axis and uses the room above it."""
    pairs: int
    """How many pairs of horns there are once it is mirrored."""


def _largest_horn(rng: Random, cut: Cut, base: float, room: Polygon) -> Polygon | None:
    candidates = shapely.polygons(horns(cut) + np.array([base, 0]))
    shapely.prepare(room)
    fitting = candidates[shapely.contains_properly(room, candidates)]
    if not len(fitting):
        return None
    sizes = shapely.area(fitting)
    return rng.choice(list(fitting[sizes > 0.8 * sizes.max()]))


def grow(rng: Random, cut: Cut, room: Polygon, start: float, end: float, tiers: int) -> Growth:
    """A stem between start and end with horns on it, each as large as the room allows."""
    found: list[Polygon] = []
    top = start
    lowest = start + (end - start) * rng.uniform(0.3, 0.5)
    for base in np.linspace(end - rng.uniform(0, 0.4) * (end - start), lowest, tiers):
        horn = _largest_horn(rng, cut, float(base), room)
        if horn is not None:
            found.append(horn)
            top = max(top, float(base))
            room = room - horn.buffer(GAP, 4)
    if not found:
        return Growth(Polygon(), 0)
    stem = shapely.box(start, -HALF, top + 0.1, HALF)
    return Growth(shapely.unary_union([*found, stem]), len(found))
