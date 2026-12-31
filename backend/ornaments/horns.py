"""Ram's horns, the shape nearly every Kazakh ornament is made of.

Everything is measured in strip widths: the strip of felt that makes a horn is about 1 wide.
"""

from collections.abc import Iterator
from functools import lru_cache
from itertools import product
from typing import Literal

import numpy as np
import shapely

Cut = Literal["round", "broken"]

GAP = 1.0
"""The space between two strips."""
HALF = 0.5
"""Half the width of a strip."""

_STEPS = 44
_LENGTHS = np.geomspace(4.5, 26, 16)


def _round_horn(length: float, start: float, turn: float, tightening: float) -> np.ndarray:
    along = np.linspace(0, 1, _STEPS)
    heading = start + turn * along**tightening
    step = np.c_[np.cos(heading), np.sin(heading)] * length / (_STEPS - 1)
    centre = np.concatenate([[[0, 0]], np.cumsum((step[1:] + step[:-1]) / 2, axis=0)])
    # The strip narrows towards the tip and ends in a knob.
    knob = np.exp(-(((along - 1) * length / 1.1) ** 2))
    radius = HALF - 0.09 * along + 0.24 * knob
    side = np.c_[-np.sin(heading), np.cos(heading)] * radius[:, None]
    around = heading[-1] - np.pi / 2 + np.linspace(0, np.pi, 13)[1:-1]
    tip = centre[-1] + radius[-1] * np.c_[np.cos(around), np.sin(around)]
    return np.concatenate([centre - side, tip, (centre + side)[::-1]])


def _broken_horn(length: float, sideways: bool, shrink: float, segments: int) -> np.ndarray:
    """A horn as weavers make it, from straight strips and right angles."""
    first = np.pi / 2 if sideways else np.pi / 4
    heading = first + np.pi / 2 * np.arange(segments)
    size = length / 3 * np.array([1, 1, shrink, shrink - 1.5 / length, shrink - 3 / length])[:segments]
    centre = np.concatenate(
        [[[0, 0]], np.cumsum(np.c_[np.cos(heading), np.sin(heading)] * size[:, None], axis=0)]
    )
    normal = np.c_[-np.sin(heading), np.cos(heading)] * HALF
    # At a right angle the mitre is the sum of both normals.
    side = np.concatenate([normal[:1], normal[:-1] + normal[1:], normal[-1:]])
    outline = np.concatenate([centre - side, (centre + side)[::-1]])
    # All outlines of a cut need the same number of points.
    return np.concatenate([outline, np.repeat(outline[-1:], 12 - len(outline), axis=0)])


def _candidates(cut: Cut) -> Iterator[np.ndarray]:
    if cut == "round":
        shapes = product(_LENGTHS, (0.3, 0.6, 0.9, 1.2), (3.6, 4.2, 4.8, 5.4, 6.2), (1.1, 1.35, 1.6))
        yield from (_round_horn(*shape) for shape in shapes)
    else:
        shapes = product(_LENGTHS, (True, False), (0.55, 0.7, 0.85), (3, 4, 5))
        yield from (_broken_horn(*shape) for shape in shapes)


def _curls_freely(outline: np.ndarray) -> bool:
    """True if the ground reaches into the curl, and the tip stays away from the horn and its stem."""
    horn = shapely.Polygon(outline)
    if not horn.is_valid:
        return False
    grown = horn | shapely.box(-60, -HALF, 0, HALF)
    closed = grown.buffer(GAP * 0.45, 4).buffer(-GAP * 0.45, 4)
    if not isinstance(closed, shapely.Polygon) or closed.interiors or closed.area - grown.area > 0.6:
        return False
    curl = horn.convex_hull - horn
    return shapely.maximum_inscribed_circle(curl, 0.1).length > GAP / 2


@lru_cache
def horns(cut: Cut) -> np.ndarray:
    """Every horn that can be cut: horns x points x 2. They leave the origin and curl to the left."""
    return np.array([outline for outline in _candidates(cut) if _curls_freely(outline)])
