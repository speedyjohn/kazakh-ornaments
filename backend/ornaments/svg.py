"""Draws a design as SVG, in felt colours or as bare lines for a cutter."""

import numpy as np
import shapely

from .curves import Chain, is_closed
from .design import Box, Design, Piece
from .felts import Felts

_CORD = 0.26


def _number(value: float) -> str:
    return f"{round(float(value), 2) + 0:g}"


def _points(points: np.ndarray) -> str:
    return " ".join(_number(value) for value in points.ravel())


def _is_straight(curve: np.ndarray) -> bool:
    (x, y), *handles = curve[3] - curve[0], curve[1] - curve[0], curve[2] - curve[0]
    return all(abs(x * v - y * u) < 0.01 * np.hypot(x, y) for u, v in handles)


def _path(chain: Chain) -> str:
    steps = [f"L{_points(curve[3])}" if _is_straight(curve) else f"C{_points(curve[1:])}" for curve in chain]
    return f"M{_points(chain[0, 0])}{''.join(steps)}{'Z' if is_closed(chain) else ''}"


def _paths(chains: list[Chain]) -> str:
    return "".join(_path(chain) for chain in chains)


def _rect(box: Box) -> str:
    left, top, right, bottom = box
    return (
        f'x="{_number(left)}" y="{_number(top)}" '
        f'width="{_number(right - left)}" height="{_number(bottom - top)}"'
    )


def _frames(design: Design) -> str:
    """The straight cuts between pieces. Neighbours share an edge, it must not be cut twice."""
    edges = shapely.union_all([shapely.box(*piece.box).exterior for piece in design.pieces])
    lines = shapely.get_parts(shapely.line_merge(shapely.simplify(edges, 0)))
    return "".join(f"M{_points(np.array(line.coords))}" for line in lines)


def _document(design: Design, width_cm: float, content: str) -> str:
    left, top, right, bottom = design.box
    width, height = right - left, bottom - top
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_number(width_cm * 10)}mm" '
        f'height="{_number(width_cm * 10 * height / width)}mm" '
        f'viewBox="{_points(np.array([left, top, width, height]))}">{content}</svg>\n'
    )


def _felt(piece: Piece, felts: Felts, twin: bool) -> str:
    figure, ground = (piece.ground, piece.figure) if twin else (piece.figure, piece.ground)
    shapes = f'<rect class="{ground}" fill="{getattr(felts, ground)}" {_rect(piece.box)}/>'
    if piece.motif:
        shapes += (
            f'<path class="{figure}" fill="{getattr(felts, figure)}" fill-rule="evenodd" '
            f'd="{_paths(piece.motif.figure)}"/>'
            f'<path class="cord" fill="none" stroke="{felts.cord}" d="{_paths(piece.motif.seams)}"/>'
        )
    return f'<g data-part="{piece.part}">{shapes}</g>'


def felt_svg(design: Design, felts: Felts, width_cm: float, twin: bool = False) -> str:
    """The finished ornament. The twin is what the leftovers of the same cut give."""
    pieces = "".join(_felt(piece, felts, twin) for piece in design.pieces)
    frames = f'<path class="cord" fill="none" stroke="{felts.cord}" d="{_frames(design)}"/>'
    return _document(
        design, width_cm, f'<g stroke-width="{_CORD}" stroke-linejoin="round">{pieces}{frames}</g>'
    )


def cut_svg(design: Design, width_cm: float) -> str:
    """Every cut exactly once, as thin lines."""
    left, _, right, _ = design.box
    hairline = 0.1 * (right - left) / (width_cm * 10)
    seams = "".join(_paths(piece.motif.seams) for piece in design.pieces if piece.motif)
    lines = f'<path d="{seams}"/><path d="{_frames(design)}"/>'
    return _document(
        design, width_cm, f'<g fill="none" stroke="#000" stroke-width="{hairline:.4f}">{lines}</g>'
    )
