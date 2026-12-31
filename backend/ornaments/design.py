"""Puts medallions and bands together into something that could lie on a floor."""

from dataclasses import dataclass
from functools import lru_cache
from random import Random
from typing import Literal, NamedTuple

from .band import Band, horn_band, wave_band
from .corner import corner
from .curves import Motif, transform
from .horns import Cut
from .medallion import medallion

Layout = Literal["rug", "medallion", "border", "pattern"]
Part = Literal["centre", "border", "corner", "wave", "edge"]
Felt = Literal["ground", "main", "second", "light"]
Detail = Literal["bold", "medium", "fine"]

_MEDALLION_HALF = {"bold": 8.5, "medium": 10.5, "fine": 13}
_BORDER_HALF = {"round": 5.6, "broken": 7}
_PROPORTION = {"round": 1.8, "broken": 2}
"""The length of a repeat against half the height of the border."""
_WAVE = 1.5
_EDGE = 1.6

_UPRIGHT = ((1, 0), (0, -1))
"""Motifs are drawn with y up, pages with y down."""
_SIDES = (((1, 0), (0, -1)), ((0, 1), (1, 0)), ((-1, 0), (0, 1)), ((0, -1), (-1, 0)))
"""Bands along the top, the right, the bottom and the left, all growing outwards."""


class Box(NamedTuple):
    left: float
    top: float
    right: float
    bottom: float

    def grown(self, by: float) -> "Box":
        return Box(self.left - by, self.top - by, self.right + by, self.bottom + by)


@dataclass(frozen=True)
class Order:
    """What the user wants. The same order always gives the same ornament."""

    layout: Layout = "rug"
    cut: Cut = "round"
    detail: Detail = "medium"
    count: int = 3
    centre: int = 1
    border: int = 1


@dataclass(frozen=True)
class Piece:
    part: Part
    box: Box
    motif: Motif | None
    figure: Felt
    ground: Felt


@dataclass(frozen=True)
class Design:
    pieces: list[Piece]

    @property
    def box(self) -> Box:
        boxes = [piece.box for piece in self.pieces]
        return Box(
            min(box.left for box in boxes),
            min(box.top for box in boxes),
            max(box.right for box in boxes),
            max(box.bottom for box in boxes),
        )


def _placed(motif: Motif, matrix: tuple, x: float, y: float) -> Motif:
    return Motif(transform(motif.seams, matrix, (x, y)), transform(motif.figure, matrix, (x, y)), motif.pairs)


def _square(part: Part, motif: Motif, x: float, y: float, half: float, colours: tuple[Felt, Felt]) -> Piece:
    box = Box(x - half, y - half, x + half, y + half)
    return Piece(part, box, _placed(motif, _UPRIGHT, x, y), *colours)


def _frame(part: Part, inner: Box, band: Band, colours: tuple[Felt, Felt]) -> list[Piece]:
    """Four bands around a box, without the corners."""
    outer = inner.grown(2 * band.half)
    middle = inner.grown(band.half)
    boxes = (
        Box(inner.left, outer.top, inner.right, inner.top),
        Box(inner.right, inner.top, outer.right, inner.bottom),
        Box(inner.left, inner.bottom, inner.right, outer.bottom),
        Box(outer.left, inner.top, inner.left, inner.bottom),
    )
    starts = (
        (inner.left, middle.top),
        (middle.right, inner.top),
        (inner.right, middle.bottom),
        (middle.left, inner.bottom),
    )
    lengths = (inner.right - inner.left, inner.bottom - inner.top) * 2
    return [
        Piece(part, box, _placed(band.motif(length), side, *start), *colours)
        for box, start, length, side in zip(boxes, starts, lengths, _SIDES, strict=True)
    ]


def _corners(inner: Box, side: float) -> list[tuple[Box, tuple, float, float]]:
    """The squares outside the corners of a box, and how a motif has to turn to grow outwards."""
    corners = []
    for x, inwards_x in ((inner.left, 1), (inner.right, -1)):
        for y, inwards_y in ((inner.top, 1), (inner.bottom, -1)):
            far_x, far_y = x - inwards_x * side, y - inwards_y * side
            box = Box(min(x, far_x), min(y, far_y), max(x, far_x), max(y, far_y))
            corners.append((box, ((-inwards_x, 0), (0, -inwards_y)), x, y))
    return corners


def _wave_frame(order: Order, inner: Box) -> list[Piece]:
    wave = wave_band(order.cut, 4.4, _WAVE, _WAVE * 0.55)
    corners = [Piece("wave", box, None, "second", "second") for box, *_ in _corners(inner, 2 * _WAVE)]
    return [*_frame("wave", inner, wave, ("second", "light")), *corners]


def _border(order: Order, side: float) -> Band:
    half = _BORDER_HALF[order.cut]
    period = side / max(1, round(side / (_PROPORTION[order.cut] * half)))
    return horn_band(Random(f"border {order.border}"), order.cut, period, half)


@lru_cache(64)
def create(order: Order) -> Design:
    half = _MEDALLION_HALF[order.detail]
    if order.layout == "border":
        band = _border(order, 2 * half)
        length = band.period * order.count
        box = Box(0, -band.half, length, band.half)
        return Design([Piece("border", box, _placed(band.motif(length), _UPRIGHT, 0, 0), "main", "light")])

    figure = medallion(Random(f"centre {order.centre}"), order.cut, half)
    columns, rows = {"rug": (order.count, 1), "medallion": (1, 1), "pattern": (2, 2)}[order.layout]
    pieces = [
        _square(
            "centre",
            figure,
            half * (2 * column + 1),
            half * (2 * row + 1),
            half,
            ("main", "ground") if (column + row) % 2 == 0 else ("ground", "main"),
        )
        for row in range(rows)
        for column in range(columns)
    ]
    if order.layout == "pattern":
        return Design(pieces)

    box = Box(0, 0, 2 * half * columns, 2 * half * rows)
    pieces += _wave_frame(order, box)
    box = box.grown(2 * _WAVE)
    if order.layout == "rug":
        band = _border(order, box.bottom - box.top)
        pieces += _frame("border", box, band, ("ground", "light"))
        figure = corner(Random(f"corner {order.border}"), order.cut, 2 * band.half)
        pieces += [
            Piece("corner", around, _placed(figure, matrix, x, y), "light", "main")
            for around, matrix, x, y in _corners(box, 2 * band.half)
        ]
        box = box.grown(2 * band.half)
    # Drawn first, everything else lies on top of it.
    edge = Piece("edge", box.grown(_EDGE), None, "second", "second")
    return Design([edge, *pieces])
