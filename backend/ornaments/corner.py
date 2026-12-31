"""The square where two borders meet: horns that grow from the inner corner to the outer one."""

from random import Random

import shapely
from shapely import Polygon

from .choice import choose
from .curves import Motif, seams, stitch, transform
from .growing import grow
from .horns import GAP, Cut
from .shapes import DIAGONAL, FAR, balance, mirrored, rhombus, soften, void

_TRIES = 12
_BELOW_DIAGONAL = Polygon([(-FAR, -FAR), (FAR, -FAR), (FAR, FAR)])


def _candidate(rng: Random, cut: Cut, side: float) -> tuple[Polygon, int]:
    room = shapely.box(GAP, GAP, side - GAP, side - GAP)
    # This reflection puts the diagonal on the x axis, where figures grow.
    start, end = rng.uniform(1.5, 0.5 * side), side * 2**0.5 - 3 * GAP
    growth = grow(rng, cut, mirrored(room, DIAGONAL / 2), start, end, rng.choice([1, 2, 2]))
    half = mirrored(growth.shape, DIAGONAL / 2)
    figure = _with_stones(half | mirrored(half, DIAGONAL), shapely.box(0, 0, side, side))
    return soften(figure, cut), growth.pairs


def _with_stones(figure: Polygon, square: Polygon) -> Polygon:
    for _ in range(2):
        centre, radius = void(square - figure)
        size = min(radius - GAP * 0.85, 1.6)
        if size < 0.8:
            break
        x, y = centre.x, centre.y
        if abs(x - y) < 2 * size:
            # It would run into its own reflection, so it moves onto the diagonal.
            x = y = (x + y) / 2
        stone = rhombus(x, y, size)
        figure = figure | stone | mirrored(stone, DIAGONAL)
    return figure


def _flaw(figure: Polygon, pairs: int, square: Polygon) -> float:
    # A single pair of horns looks like a tool on such a small square.
    return void(square - figure)[1] + (pairs == 1) if pairs else float("inf")


def corner(rng: Random, cut: Cut, side: float) -> Motif:
    """Fills the square from 0 to side."""
    square = shapely.box(0, 0, side, side)
    figure, pairs = choose(
        rng, lambda: _candidate(rng, cut, side), lambda found: _flaw(*found, square), _TRIES
    )
    half = seams(balance(figure, square, cut), _BELOW_DIAGONAL)
    outline = stitch([*half, *transform(half, ((0, 1), (1, 0)))])
    return Motif(outline, outline, pairs)
