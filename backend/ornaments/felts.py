"""The felts an ornament is cut from."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Felts:
    ground: str
    main: str
    second: str
    light: str
    cord: str


PALETTES = {
    "madder": Felts(ground="#1f2430", main="#b3282d", second="#d8932f", light="#efe2c6", cord="#f4ead4"),
    "wool": Felts(ground="#3b2a20", main="#e6d9c0", second="#8a6445", light="#bd9a6c", cord="#f6eedf"),
    "sky": Felts(ground="#12395f", main="#eef0ea", second="#2f9cc4", light="#ecbf4a", cord="#fbf7ea"),
    "meadow": Felts(ground="#1d3b2f", main="#d9572c", second="#7fa650", light="#f0dfb4", cord="#f6ecd2"),
    "night": Felts(ground="#241b3a", main="#1f9c98", second="#c8375d", light="#ecd9b8", cord="#f3e8d2"),
}
