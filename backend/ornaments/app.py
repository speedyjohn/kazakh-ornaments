from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .design import Design, Detail, Layout, Order, Part, create
from .felts import PALETTES
from .horns import Cut
from .names import Name, name_of
from .svg import cut_svg, felt_svg

FRONTEND = Path(__file__).parents[2] / "frontend" / "dist"
Seed = Annotated[int, Field(ge=1, le=999_999)]

app = FastAPI(title="Kazakh Ornaments", docs_url=None, redoc_url=None, openapi_url=None)


class OrnamentQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    layout: Layout = "rug"
    cut: Cut = "round"
    detail: Detail = "medium"
    count: Annotated[int, Field(ge=1, le=12)] = 3
    centre: Seed = 1
    border: Seed = 1

    def design(self) -> Design:
        order = Order(self.layout, self.cut, self.detail, self.count, self.centre, self.border)
        return create(order)


class FileQuery(OrnamentQuery):
    palette: Literal[tuple(PALETTES)] = "madder"  # type: ignore[valid-type]
    twin: bool = False
    width: Annotated[float, Field(ge=2, le=1000)] = 100
    """In centimetres."""
    lines: bool = False
    """Only the cutting lines, without colours."""


class Ornament(BaseModel):
    svg: str
    names: dict[Part, Name]


@app.get("/api/ornament")
def ornament(query: Annotated[OrnamentQuery, Query()]) -> Ornament:
    design = query.design()
    names = {piece.part: name for piece in design.pieces if (name := name_of(piece, query.cut))}
    return Ornament(svg=felt_svg(design, PALETTES["madder"], 100), names=names)


@app.get("/api/palettes")
def palettes() -> dict[str, dict[str, str]]:
    return {name: vars(felts) for name, felts in PALETTES.items()}


@app.get("/api/ornament.svg")
def file(query: Annotated[FileQuery, Query()]) -> Response:
    design = query.design()
    if query.lines:
        svg = cut_svg(design, query.width)
    else:
        svg = felt_svg(design, PALETTES[query.palette], query.width, query.twin)
    kind = "lines" if query.lines else "felt"
    name = f"kazakh-{query.layout}-{query.centre}-{query.border}-{kind}.svg"
    return Response(
        svg, media_type="image/svg+xml", headers={"Content-Disposition": f'inline; filename="{name}"'}
    )


if FRONTEND.is_dir():
    # Locally the server hosts the frontend itself, on Vercel the CDN does it.
    @app.get("/{path:path}", include_in_schema=False)
    async def frontend(path: str) -> FileResponse:
        asset = (FRONTEND / path).resolve()
        is_asset = asset.is_relative_to(FRONTEND.resolve()) and asset.is_file()
        return FileResponse(asset if is_asset else FRONTEND / "index.html")
