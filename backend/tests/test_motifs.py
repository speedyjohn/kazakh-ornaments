from random import Random

import numpy as np
import pytest
from helpers import area, line

from ornaments.band import horn_band
from ornaments.corner import corner
from ornaments.curves import Motif, is_closed
from ornaments.horns import Cut, horns
from ornaments.medallion import medallion

CUTS: list[Cut] = ["round", "broken"]
# 103 and 174 once had curves that shot far out of the figure.
SEEDS = [1, 2, 3, 103, 174]


def points(motif: Motif) -> np.ndarray:
    return np.concatenate([line(chain) for chain in motif.seams])


def distances(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.array([np.hypot(*(b - point).T).min() for point in a])


@pytest.mark.parametrize("cut", CUTS)
def test_there_are_many_horns_to_choose_from(cut: Cut) -> None:
    assert len(horns(cut)) > 50


@pytest.mark.parametrize("cut", CUTS)
@pytest.mark.parametrize("seed", SEEDS)
def test_a_medallion_is_closed_symmetric_and_inside_its_square(cut: Cut, seed: int) -> None:
    motif = medallion(Random(f"centre {seed}"), cut, 13)
    assert motif.pairs >= 1
    assert all(is_closed(chain) for chain in motif.seams)
    outline = points(motif)
    assert abs(outline).max() < 13
    assert distances(outline[::7] * [-1, 1], outline).max() < 0.2
    assert distances(outline[::7, ::-1], outline).max() < 0.2


@pytest.mark.parametrize("cut", CUTS)
@pytest.mark.parametrize("seed", SEEDS)
def test_a_medallion_uses_about_as_much_of_both_felts(cut: Cut, seed: int) -> None:
    share = area(medallion(Random(f"centre {seed}"), cut, 10.5).figure) / 21**2
    assert 0.36 < share < 0.51


@pytest.mark.parametrize("cut", CUTS)
@pytest.mark.parametrize("seed", SEEDS)
def test_both_felts_of_a_band_have_the_same_shape(cut: Cut, seed: int) -> None:
    band = horn_band(Random(seed), cut, 14, 7)
    motif = band.motif(42)
    assert area(motif.figure) == pytest.approx(42 * 14 / 2, rel=0.002)
    outline = points(motif)
    # A half-turn puts the horns of one felt exactly into the gaps of the other.
    inner = outline[(outline[:, 0] > 7) & (outline[:, 0] < 28)]
    assert distances([35, 0] - inner[::5], outline).max() < 1e-6


def test_a_band_stretches_to_whole_repeats() -> None:
    motif = horn_band(Random(1), "round", 10, 5.6).motif(43)
    assert points(motif)[:, 0].min() == pytest.approx(0)
    assert points(motif)[:, 0].max() == pytest.approx(43)


@pytest.mark.parametrize("cut", CUTS)
def test_a_corner_is_symmetric_about_its_diagonal(cut: Cut) -> None:
    motif = corner(Random(1), cut, 14)
    outline = points(motif)
    assert outline.min() > 0
    assert outline.max() < 14
    assert distances(outline[::5, ::-1], outline).max() < 0.2
