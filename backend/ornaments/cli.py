from argparse import ArgumentParser
from pathlib import Path
from random import randint
from typing import get_args

from .design import Detail, Layout, Order, create
from .felts import PALETTES
from .horns import Cut
from .svg import cut_svg, felt_svg


def main() -> None:
    parser = ArgumentParser(description="Generates a Kazakh ornament and saves it as SVG")
    parser.add_argument("file", type=Path, nargs="?", default=Path("ornament.svg"))
    parser.add_argument("--layout", choices=get_args(Layout), default="rug")
    parser.add_argument("--cut", choices=get_args(Cut), default="round", help="round horns or broken ones")
    parser.add_argument("--detail", choices=get_args(Detail), default="medium")
    parser.add_argument("--count", type=int, choices=range(1, 13), default=3, help="medallions or repeats")
    parser.add_argument("--centre", type=int, help="number of the medallion, random if left out")
    parser.add_argument("--border", type=int, help="number of the border, random if left out")
    parser.add_argument("--palette", choices=PALETTES, default="madder")
    parser.add_argument("--width", type=float, default=100, help="in centimetres")
    parser.add_argument("--twin", action="store_true", help="swap the two felts")
    parser.add_argument("--lines", action="store_true", help="only the cutting lines")
    options = parser.parse_args()
    if options.width <= 0:
        parser.error("the width must be above zero")

    centre = randint(1, 999_999) if options.centre is None else options.centre
    border = randint(1, 999_999) if options.border is None else options.border
    design = create(Order(options.layout, options.cut, options.detail, options.count, centre, border))
    if options.lines:
        svg = cut_svg(design, options.width)
    else:
        svg = felt_svg(design, PALETTES[options.palette], options.width, options.twin)
    options.file.write_text(svg, encoding="utf-8")
    print(f"{options.file}: --centre {centre} --border {border}")
