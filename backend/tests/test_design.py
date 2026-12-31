import xml.etree.ElementTree as ET
from typing import get_args

import pytest
import shapely

from ornaments.design import Layout, Order, create
from ornaments.felts import PALETTES
from ornaments.names import name_of
from ornaments.svg import cut_svg, felt_svg

SVG = "{http://www.w3.org/2000/svg}"


@pytest.mark.parametrize("layout", get_args(Layout))
@pytest.mark.parametrize("cut", ["round", "broken"])
def test_the_pieces_cover_everything_without_overlaps(layout: Layout, cut: str) -> None:
    design = create(Order(layout, cut, count=2))
    pieces = [shapely.box(*piece.box) for piece in design.pieces if piece.part != "edge"]
    together = shapely.union_all(pieces, grid_size=1e-6)
    assert together.area == pytest.approx(sum(piece.area for piece in pieces))
    assert together.area == pytest.approx(together.envelope.area)


def test_the_same_order_gives_the_same_picture() -> None:
    order = Order(centre=5, border=6)
    first = felt_svg(create(order), PALETTES["wool"], 100)
    create.cache_clear()
    assert felt_svg(create(order), PALETTES["wool"], 100) == first


def test_the_file_has_the_real_size() -> None:
    root = ET.fromstring(felt_svg(create(Order("medallion")), PALETTES["sky"], 45))
    assert root.get("width") == root.get("height") == "450mm"


def test_the_twin_swaps_figure_and_ground() -> None:
    design = create(Order("border"))
    first, twin = (ET.fromstring(felt_svg(design, PALETTES["madder"], 100, twin)) for twin in (False, True))
    ground, figure = first.find(f".//{SVG}rect"), first.find(f".//{SVG}g/{SVG}path[@fill-rule]")
    twin_ground, twin_figure = twin.find(f".//{SVG}rect"), twin.find(f".//{SVG}g/{SVG}path[@fill-rule]")
    assert ground.get("fill") == twin_figure.get("fill")
    assert figure.get("fill") == twin_ground.get("fill")
    assert figure.get("d") == twin_figure.get("d")


def test_shared_edges_are_cut_once() -> None:
    root = ET.fromstring(cut_svg(create(Order("pattern")), 100))
    frames = root.findall(f".//{SVG}path")[-1].get("d")
    lines = [shapely.LineString(_points(part)) for part in frames.split("M") if part]
    # The outline of a 2 x 2 grid and one line across in both directions.
    assert sum(line.length for line in lines) == pytest.approx(6 * 42)
    assert shapely.union_all(lines).length == pytest.approx(6 * 42)


def _points(path: str) -> list[tuple[float, float]]:
    numbers = [float(number) for number in path.split()]
    return list(zip(numbers[::2], numbers[1::2], strict=True))


def test_broken_horns_are_named_so() -> None:
    names = {piece.part: name_of(piece, "broken") for piece in create(Order(cut="broken")).pieces}
    assert names["centre"].kazakh == names["border"].kazakh == "Synyk muiz"
    assert names["edge"] is None
