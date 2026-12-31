"""Turns the outline of a shape into few smooth Bezier curves."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
import shapely
from numpy.typing import ArrayLike
from shapely.geometry.base import BaseGeometry

Chain = np.ndarray
"""Connected cubic Bezier curves: curves x 4 control points x 2."""


@dataclass
class Motif:
    """An ornament that two felts are cut into."""

    seams: list[Chain]
    """Where to cut."""
    figure: list[Chain]
    """The outline of one felt, every chain is closed."""
    pairs: int
    """How many pairs of horns were grown before mirroring."""


_TOLERANCE = 0.02
_CORNER = np.radians(35)


def _unit(vector: np.ndarray) -> np.ndarray:
    return vector / (np.hypot(*vector) or 1)


def points_on(curve: np.ndarray, t: np.ndarray) -> np.ndarray:
    s = 1 - t
    return np.c_[s**3, 3 * s**2 * t, 3 * s * t**2, t**3] @ curve


def straight(start: np.ndarray, end: np.ndarray) -> np.ndarray:
    return np.array([start, start + (end - start) / 3, end - (end - start) / 3, end])


def _best_curve(points: np.ndarray, t: np.ndarray, leave: np.ndarray, arrive: np.ndarray) -> np.ndarray:
    """Least squares for the two handle lengths, the directions are given."""
    start, end = points[0], points[-1]
    s = 1 - t
    a = np.stack([leave * (3 * s**2 * t)[:, None], arrive * (3 * s * t**2)[:, None]])
    rest = points - start * (s**3 + 3 * s**2 * t)[:, None] - end * (t**3 + 3 * s * t**2)[:, None]
    gram = np.einsum("iks,jks->ij", a, a)
    size = np.hypot(*(end - start))
    length = np.hypot(*np.diff(points, axis=0).T).sum()
    handles = np.full(2, size / 3)
    if abs(np.linalg.det(gram)) > 1e-12:
        solved = np.linalg.solve(gram, np.einsum("iks,ks->i", a, rest))
        # Nearly parallel handles have wild solutions far outside of the shape.
        if solved.min() > 1e-3 * size and solved.max() < length:
            handles = solved
    return np.array([start, start + leave * handles[0], end + arrive * handles[1], end])


def _fit(points: np.ndarray, leave: np.ndarray, arrive: np.ndarray) -> list[np.ndarray]:
    """Schneider's algorithm: fit one curve, and split where it is furthest off."""
    if len(points) == 2:
        return [straight(*points)]
    steps = np.hypot(*np.diff(points, axis=0).T)
    t = np.concatenate([[0], np.cumsum(steps)]) / steps.sum()
    for _ in range(4):
        curve = _best_curve(points, t, leave, arrive)
        off = points_on(curve, t) - points
        distance = np.hypot(*off.T)
        if distance.max() < _TOLERANCE:
            return [curve]
        # One Newton step moves every parameter to the nearest place on the curve.
        first = 3 * np.diff(curve, axis=0)
        speed = np.c_[(1 - t) ** 2, 2 * (1 - t) * t, t**2] @ first
        bend = np.c_[1 - t, t] @ (2 * np.diff(first, axis=0))
        slope = (speed**2 + off * bend).sum(axis=1)
        t = np.clip(t - (off * speed).sum(axis=1) / np.where(abs(slope) < 1e-9, 1, slope), 0, 1)
        t = np.maximum.accumulate(t)
    split = int(np.clip(distance.argmax(), 1, len(points) - 2))
    along = _unit(points[split + 1] - points[split - 1])
    return [*_fit(points[: split + 1], leave, -along), *_fit(points[split:], along, arrive)]


def _smooth_run(points: np.ndarray) -> list[np.ndarray]:
    return _fit(points, _unit(points[1] - points[0]), _unit(points[-2] - points[-1]))


def fit(points: np.ndarray) -> Chain:
    """Curves through a line of points. A line that ends where it starts gives a closed chain."""
    keep = np.concatenate([[True], np.hypot(*np.diff(points, axis=0).T) > 1e-3])
    # The ends stay where they are, the reflections have to meet them.
    points = np.concatenate([points[keep][: -1 if keep[-1] else None], points[-1:]])
    # The fit only looks at the points, so long straight edges need some along the way.
    points = shapely.get_coordinates(shapely.segmentize(shapely.LineString(points), 0.25))
    closed = np.hypot(*(points[0] - points[-1])) < 2e-3
    steps = np.diff(points, axis=0)
    heading = np.arctan2(steps[:, 1], steps[:, 0])
    if closed:
        turn = np.angle(np.exp(1j * (heading - np.roll(heading, 1))))
        # Start at the sharpest corner, then the seam of the loop is not visible.
        first = int(abs(turn).argmax())
        points = np.concatenate([points[first:-1], points[: first + 1]])
        heading = np.roll(heading, -first)
    turns = np.angle(np.exp(1j * np.diff(heading)))
    corners = [0, *(np.flatnonzero(abs(turns) > _CORNER) + 1), len(points) - 1]
    runs = [points[a : b + 1] for a, b in pairwise(corners)]
    return np.array([curve for run in runs for curve in _smooth_run(run)])


def seams(figure: BaseGeometry, area: BaseGeometry) -> list[Chain]:
    """The outline of the figure inside the area, without the edges of the area itself."""
    lines = shapely.line_merge(shapely.union_all(shapely.get_parts(figure.boundary & area)))
    return [fit(np.array(line.coords)) for line in shapely.get_parts(lines) if line.length > 1e-3]


def stitch(chains: list[Chain]) -> list[Chain]:
    """Joins chains whose ends meet."""
    rest = list(chains)
    done = []
    while rest:
        chain = rest.pop()
        while not is_closed(chain):
            found = next((i for i, other in enumerate(rest) if _meet(chain, other)), None)
            if found is None:
                break
            chain = _join(chain, rest.pop(found))
        done.append(chain)
    return done


def transform(chains: list[Chain], matrix: ArrayLike, shift: ArrayLike = (0, 0)) -> list[Chain]:
    return [chain @ np.transpose(matrix) + np.asarray(shift) for chain in chains]


def _near(a: np.ndarray, b: np.ndarray) -> bool:
    return np.hypot(*(a - b)) < 1e-3


def is_closed(chain: Chain) -> bool:
    return _near(chain[0, 0], chain[-1, 3])


def _meet(a: Chain, b: Chain) -> bool:
    return any(_near(p, q) for p in (a[0, 0], a[-1, 3]) for q in (b[0, 0], b[-1, 3]))


def _reverse(chain: Chain) -> Chain:
    return chain[::-1, ::-1]


def _join(a: Chain, b: Chain) -> Chain:
    if not (_near(a[-1, 3], b[0, 0]) or _near(a[-1, 3], b[-1, 3])):
        a = _reverse(a)
    if not _near(a[-1, 3], b[0, 0]):
        b = _reverse(b)
    return np.concatenate([a, b])
