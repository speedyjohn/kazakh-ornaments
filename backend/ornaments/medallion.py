"""A square figure with the full symmetry of the square, grown from its centre."""

from collections.abc import Callable
from math import pi, sin
from random import Random
from typing import NamedTuple

import shapely
from shapely import Polygon

from .choice import choose
from .curves import Motif, seams, stitch, transform
from .growing import grow
from .horns import GAP, HALF, Cut
from .shapes import DIAGONAL, FAR, ORIGIN, balance, cross, dot, mirrored, rhombus, rotated, soften, void

Stone = Callable[[float, float, float], Polygon]

_TRIES = 12
_WEDGE_AREA = Polygon([(0, 0), (FAR, 0), (FAR, FAR)])
_FLIP = ((1, 0), (0, -1))
_TURNS = (((1, 0), (0, 1)), ((0, -1), (1, 0)), ((-1, 0), (0, -1)), ((0, 1), (-1, 0)))
_THREE_WEDGES = Polygon([(0, 0), (FAR, -FAR), (FAR, FAR), (0, FAR)])


class _Candidate(NamedTuple):
    figure: Polygon
    pairs: int
    stones: float
    """The share of the figure that is stones and not horns."""


def _free_spans(room: Polygon) -> list[tuple[float, float]]:
    """Where a stem has room on the x axis."""
    free = shapely.LineString([ORIGIN, (FAR, 0)]) & room.buffer(-HALF)
    parts = [part.bounds for part in shapely.get_parts(free)]
    return [(left, right) for left, _, right, _ in parts if right - left > 3]


def _stone(rng: Random, cut: Cut) -> Stone:
    if rng.random() < 0.75:
        return rhombus
    return dot if cut == "round" else cross


def _fill_voids(wedge: Polygon, half: float, stone: Stone) -> Polygon:
    """Sets a stone into every part of the ground that is too empty."""
    for _ in range(2):
        # The next reflections count as neighbours, so look at more than the wedge.
        around = shapely.unary_union([wedge, mirrored(wedge, 0), mirrored(wedge, DIAGONAL)])
        centre, radius = void((_THREE_WEDGES & shapely.box(-half, -half, half, half)) - around)
        size = min(radius - GAP * 0.85, 1.9)
        if size < 0.9:
            break
        x, y = max(centre.x, abs(centre.y)), min(centre.x, abs(centre.y))
        if y < size:
            y = 0
        elif (x - y) * sin(DIAGONAL) < size:
            x = y = (x + y) / 2
        wedge = wedge | stone(x, y, size)
    return wedge


def _candidate(rng: Random, cut: Cut, half: float) -> _Candidate:
    inside = shapely.box(-FAR, -FAR, half - GAP, half - GAP)
    below = rotated(shapely.box(-FAR, -FAR, FAR, -GAP / 2), DIAGONAL)
    placed: Polygon = Polygon()
    pairs = 0
    lines = [False, True]
    rng.shuffle(lines)
    for turn, diagonal in enumerate(lines):
        # Reflecting the wedge onto itself puts the diagonal on the x axis.
        room = inside - placed.buffer(GAP, 4)
        room = (mirrored(room, DIAGONAL / 2) if diagonal else room) & below
        spans = _free_spans(room)
        if not spans:
            continue
        start, end = spans[-turn]
        start = 0 if start < 1.2 * GAP / sin(DIAGONAL) + HALF else start + HALF
        growth = grow(rng, cut, room, start, end, rng.choice([1, 2, 2, 3] if turn == 0 else [1, 1, 2]))
        placed = placed | (mirrored(growth.shape, DIAGONAL / 2) if diagonal else growth.shape)
        pairs += growth.pairs
    if rng.random() < 0.5:
        placed = (placed | rhombus(0, 0, 2.8)) - rhombus(0, 0, 1.3)
    horns_only = placed.area
    placed = _fill_voids(placed, half, _stone(rng, cut))
    arm = placed | mirrored(placed, 0)
    figure = soften(shapely.unary_union([rotated(arm, k * pi / 2) for k in range(4)], grid_size=1e-6), cut)
    return _Candidate(figure, pairs, 8 * (placed.area - horns_only) / figure.area)


def _flaw(candidate: _Candidate, square: Polygon) -> float:
    """How far it is from the ideal: figure and ground are equal, and horns fill all the space."""
    if candidate.pairs == 0:
        return float("inf")
    imbalance = abs(candidate.figure.area / square.area - 0.5)
    return 14 * imbalance + 0.5 * void(square - candidate.figure)[1] + 9 * candidate.stones


def medallion(rng: Random, cut: Cut, half: float) -> Motif:
    """Fills the square from -half to half."""
    square = shapely.box(-half, -half, half, half)
    chosen = choose(rng, lambda: _candidate(rng, cut, half), lambda found: _flaw(found, square), _TRIES)
    wedge = seams(balance(chosen.figure, square, cut), _WEDGE_AREA)
    arm = [*wedge, *transform(wedge, _FLIP)]
    outline = stitch([chain for turn in _TURNS for chain in transform(arm, turn)])
    return Motif(outline, outline, chosen.pairs)
