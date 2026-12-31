"""What the ornaments are called. The name depends on how many horns were grown."""

from typing import NamedTuple

from .design import Piece
from .horns import Cut


class Name(NamedTuple):
    kazakh: str
    english: str
    about: str


KOSHKAR = Name("Koshkar muiz", "Ram's horn", "The root of most Kazakh patterns, read as strength and plenty.")
KOS = Name("Kos muiz", "Double horn", "Two pairs of horns in every quarter.")
KYRYK = Name("Kyryk muiz", "Forty horns", "Three pairs or more in every quarter. Forty stands for many.")
SYNYK = Name("Synyk muiz", "Broken horn", "The horn in straight lines and right angles.")
IREK = Name("Irek", "Zigzag", "A winding line, read as water and as the path of a life.")
_IN_BORDER = "It stands both ways up, the gaps between the horns are horns too."


def name_of(piece: Piece, cut: Cut) -> Name | None:
    if piece.motif is None:
        return None
    if piece.part == "wave":
        return IREK
    name = SYNYK if cut == "broken" else {1: KOSHKAR, 2: KOS}.get(piece.motif.pairs, KYRYK)
    return name._replace(about=_IN_BORDER) if piece.part == "border" else name
