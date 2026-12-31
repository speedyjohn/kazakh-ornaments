import numpy as np
import shapely

from ornaments.curves import Chain, points_on

ALONG = np.linspace(0, 1, 12)


def area(chains: list[Chain]) -> float:
    """What the closed chains enclose, where a chain inside another one is a hole."""
    shape = shapely.Polygon()
    for chain in chains:
        ring = shapely.Polygon(line(chain))
        assert ring.is_valid
        shape = shape ^ ring
    return shape.area


def line(chain: Chain) -> np.ndarray:
    return np.concatenate([points_on(curve, ALONG) for curve in chain])
