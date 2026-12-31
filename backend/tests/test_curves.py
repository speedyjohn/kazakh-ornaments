import numpy as np
import pytest
import shapely
from helpers import line

from ornaments.curves import fit, is_closed, seams, stitch, transform


def test_a_circle_becomes_a_few_curves() -> None:
    circle = shapely.Point(3, 4).buffer(5, 32)
    chain = fit(np.array(circle.exterior.coords))
    assert is_closed(chain)
    assert len(chain) <= 8
    assert np.hypot(*(line(chain) - [3, 4]).T) == pytest.approx(5, abs=0.04)


def test_corners_stay_sharp() -> None:
    square = shapely.box(0, 0, 10, 10)
    chain = fit(np.array(square.exterior.coords))
    assert len(chain) == 4
    assert {tuple(point) for point in chain[:, 0].round(6)} == {(0, 0), (10, 0), (10, 10), (0, 10)}


def test_halves_join_into_one_outline() -> None:
    right_half = seams(shapely.Point(0, 0).buffer(5, 16), shapely.box(0, -9, 9, 9))
    outline = stitch([*right_half, *transform(right_half, ((-1, 0), (0, 1)))])
    assert len(outline) == 1
    assert is_closed(outline[0])
