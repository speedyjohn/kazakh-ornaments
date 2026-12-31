"""An endless band where the ornament and the ground are the same shape, turned upside down.

Two felts are cut along one line. The horns of one felt are the gaps in the other, so nothing is
thrown away. Only a quarter of one repeat is grown, a half-turn makes the same quarter of the ground.
"""

from dataclasses import dataclass
from itertools import pairwise
from math import pi
from random import Random

import numpy as np
import shapely
from shapely import Polygon

from .choice import choose
from .curves import Chain, Motif, fit, is_closed, seams, stitch, straight, transform
from .growing import grow
from .horns import GAP, HALF, Cut
from .shapes import DIAGONAL, FAR, mirrored, soften, void

_TRIES = 12


def _transposed(shape: Polygon) -> Polygon:
    return mirrored(shape, DIAGONAL)


def _root(rng: Random, cut: Cut, period: float, half: float) -> Polygon:
    """Widens the stem until, in the middle of the band, it is as wide as the stem of the ground."""
    quarter = period / 4
    height = half * rng.uniform(0.15, 0.4 if cut == "round" else 0.25)
    if cut == "round":
        up = np.linspace(-1, 1, 41)
        slope = np.sign(up) * (1 - (1 - abs(up)) ** 2)
    elif rng.random() < 0.5:
        up = slope = np.array([-1, 1])
    else:
        up, slope = np.array([-1, -1, 1, 1]), np.array([-1, 0, 0, 1])
    x = quarter - slope * (quarter - HALF)
    # Reaches far down, so that rounding its lower end does not move the middle.
    return Polygon([(0, -half), (x[0], -half), *zip(x, up * height, strict=True), (0, height)])


def _quarter(rng: Random, cut: Cut, period: float, half: float) -> tuple[Polygon, int]:
    """The figure for 0 < x < period / 2 and 0 < y < half, standing on the x axis."""
    root = _root(rng, cut, period, half)
    wide_part = root - shapely.box(-FAR, -FAR, HALF + 0.3, FAR)
    room = shapely.box(-FAR, GAP / 2, period / 2 - HALF, half - GAP * 0.8) - wide_part.buffer(GAP * 0.8)
    # Turned, because figures grow to the right.
    growth = grow(rng, cut, _transposed(room), 0, half - GAP, rng.choice([1, 1, 2]))
    figure = root | _transposed(growth.shape)
    return soften(figure | mirrored(figure, pi / 2), cut), growth.pairs


def _flaw(figure: Polygon, pairs: int, quarter: Polygon) -> float:
    _, _, right, _ = (figure & shapely.LineString([(0, 0), (FAR, 0)])).bounds
    # Both felts have to be equally wide in the middle, or their outlines do not meet.
    if pairs == 0 or abs(right - quarter.bounds[2] / 2) > 1e-3:
        return float("inf")
    return void(quarter - figure)[1] + void(quarter & figure)[1]


@dataclass
class Band:
    """One quarter of a repeat, enough to make a band of any length."""

    quarter: list[Chain]
    period: float
    half: float
    pairs: int

    def motif(self, length: float) -> Motif:
        """A band from (0, -half) to (length, half), stretched a little to fit whole repeats."""
        repeats = max(1, round(length / self.period))
        half = [*self.quarter, *transform(self.quarter, ((-1, 0), (0, -1)), (self.period / 2, 0))]
        whole = [*half, *transform(half, ((-1, 0), (0, 1)), (self.period, 0))]
        line = [chain + np.array([self.period * k, 0]) for k in range(repeats) for chain in whole]
        stretch = length / (repeats * self.period)
        cuts = transform(stitch(line), ((stretch, 0), (0, 1)))
        return Motif(cuts, [chain if is_closed(chain) else self._closed(chain) for chain in cuts], self.pairs)

    def _closed(self, chain: Chain) -> Chain:
        start, end = chain[0, 0], chain[-1, 3]
        below = [np.array([end[0], -self.half]), np.array([start[0], -self.half])]
        sides = [straight(a, b) for a, b in pairwise([end, *below, start])]
        return np.concatenate([chain, sides])


def horn_band(rng: Random, cut: Cut, period: float, half: float) -> Band:
    area = shapely.box(0, 0, period / 2, half)
    figure, pairs = choose(
        rng, lambda: _quarter(rng, cut, period, half), lambda found: _flaw(*found, area), _TRIES
    )
    return Band(seams(figure, area), period, half, pairs)


def wave_band(cut: Cut, period: float, half: float, height: float) -> Band:
    """A narrow zigzag, or a wave if the cut is round."""
    across = np.linspace(0, period / 4, 30)
    if cut == "round":
        line = np.c_[across, height * np.cos(across / period * 2 * pi)]
    else:
        line = np.c_[across, height * (1 - across / period * 4)]
    return Band([fit(line)], period, half, 0)
