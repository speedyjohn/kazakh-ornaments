"""Small helpers for plane shapes."""

from math import cos, pi, sin

import shapely
from shapely import Polygon, affinity
from shapely.geometry.base import BaseGeometry

from .horns import Cut

ORIGIN = (0, 0)
FAR = 200
DIAGONAL = pi / 4


def rotated(shape: BaseGeometry, angle: float) -> BaseGeometry:
    return affinity.rotate(shape, angle, origin=ORIGIN, use_radians=True)


def mirrored(shape: BaseGeometry, line_angle: float) -> BaseGeometry:
    """The reflection in a line through the origin."""
    c, s = cos(2 * line_angle), sin(2 * line_angle)
    return affinity.affine_transform(shape, [c, s, s, -c, 0, 0])


def offset(shape: BaseGeometry, distance: float, cut: Cut) -> BaseGeometry:
    if cut == "broken":
        return shape.buffer(distance, join_style="mitre")
    return shape.buffer(distance, quad_segs=6)


def soften(shape: BaseGeometry, cut: Cut, radius: float = 0.3) -> BaseGeometry:
    """Fills cracks and removes spikes that no knife could follow. A round cut loses its corners too."""
    return offset(offset(offset(shape, radius, cut), -2 * radius, cut), radius, cut)


def balance(figure: Polygon, area: Polygon, cut: Cut) -> Polygon:
    """Makes all strips a bit wider or narrower, so that both felts cover the same area."""
    low, high = -0.12, 0.3
    for _ in range(9):
        middle = (low + high) / 2
        if offset(figure, middle, cut).area < area.area / 2:
            low = middle
        else:
            high = middle
    return offset(figure, low, cut)


def void(ground: BaseGeometry) -> tuple[shapely.Point, float]:
    """The centre and the radius of the largest empty circle."""
    spoke = shapely.maximum_inscribed_circle(ground, 0.2)
    return shapely.Point(spoke.coords[0]), spoke.length


def rhombus(x: float, y: float, radius: float) -> Polygon:
    return Polygon([(x + radius, y), (x, y + radius), (x - radius, y), (x, y - radius)])


def dot(x: float, y: float, radius: float) -> Polygon:
    return shapely.Point(x, y).buffer(radius * 0.85, 12)


def cross(x: float, y: float, radius: float) -> Polygon:
    long, short = radius, radius * 0.36
    return shapely.box(x - long, y - short, x + long, y + short) | shapely.box(
        x - short, y - long, x + short, y + long
    )
