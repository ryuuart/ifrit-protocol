"""Finishes: what a sheet is where something was printed, stamped, gilded, varnished or pressed on it."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal, get_args

from sigil import color as colors
from sigil._checked import number, numbers
from sigil.color import Color
from sigil.compositor import Shader

__all__ = ["BLIND_EMBOSS", "BURNISHED_LEAF", "CLAY", "DEBOSS", "FILMED_FOIL", "FOIL", "Finish", "INK", "MATT_LEAF",
           "METALLIC_INK", "RAISED_FOIL", "Skin", "VARNISH", "OWN", "PRINTED"]

#: What the face of a film is shaped as: by flakes that lie every way in a varnish, by the pull of the carrier that foil
#: came off, by the creases of leaf, or by the strokes of the stone that burnished it.
Skin = Literal["flakes", "pull", "creases", "strokes"]

#: The colour of a finish that is laid in the colours the drawing or the element has.
OWN = "currentcolor"

# What of a finish is a share, from none of it to all.
_SHARES = ("metallic", "roughness", "pressed", "clearcoat", "anisotropy")


@dataclass(frozen=True)
class Finish:
    """What a sheet is where a die touched it: its colour, how metal and how smooth it is, and how it is shaped.

    A finish is a value, and another is made of one by
    ``dataclasses.replace(FOIL, color="#d98a5f")``. The heights are in
    units of the drawing, and the other amounts from 0 to 1. What a finish
    leaves unsaid leaves the sheet as it was.
    """

    #: Of the ink or the metal, and as opaque as that lies. ``None`` lays nothing on the sheet, as a blind emboss does,
    #: and ``"currentcolor"`` is the colours of the drawing that is laid.
    color: Color | None = None
    metallic: float = 0.0
    roughness: float = 0.95
    #: How far a die and its counter push the sheet itself up, or down where it is less than 0, with a round shoulder.
    raised: float = 0.0
    #: How far the film lies over the sheet, or under it where it is less than 0, with a sharp edge.
    struck: float = 0.0
    #: How much the face leans away at the rim, as a rise of so many units in one, so that light travels over it.
    bowed: float = 0.0
    #: How much of the grain of the sheet the die has flattened.
    pressed: float = 0.0
    #: How far below the middle of the grain a film reaches, in units: where the grain is lower it breaks and the sheet
    #: shows. ``None`` is all the way down, as an ink sinks.
    reach: float | None = None
    #: What the face of a film is shaped as. A shader of :mod:`sigil.fills` is one of the author's own, half grey where
    #: the face is level and a unit from black to white.
    skin: Skin | Shader | None = None
    #: Of clear varnish.
    clearcoat: float = 0.0
    #: How far a shine is drawn out across the strokes of a burnisher.
    anisotropy: float = 0.0
    #: The least and the most of a clear film on the metal, in nanometres, whose thickness is the colour it has.
    film: tuple[float, float] | None = None
    #: How many units wide the squares of leaf are that it is laid in by hand, over clay; ``None`` lays it whole.
    leaf: float | None = None
    #: The colour of the clay under leaf, which is seen where a square is torn.
    clay: Color = "#7d2f1c"
    #: Which way the leaves happened to lie, and to tear.
    seed: int = 0

    def __post_init__(self) -> None:
        if self.color is not None and self.color != OWN:
            _plain("color", self.color)
        _plain("clay", self.clay)
        for name in _SHARES:
            number(name, getattr(self, name), "an amount from 0 to 1", least=0.0, most=1.0)
        numbers(raised=self.raised, struck=self.struck, bowed=self.bowed)
        if self.reach is not None:
            number("reach", self.reach, "how many units down a film reaches, such as 0.1, or None for all the way", least=0.0)
        if not (self.skin is None or isinstance(self.skin, Shader) or self.skin in get_args(Skin)):
            raise ValueError(f"'skin' takes {', '.join(get_args(Skin))}, None or a shader of sigil.fills, not {self.skin!r}")
        if self.leaf is not None and not number("leaf", self.leaf) > 0:
            raise ValueError(f"'leaf' takes how many units wide a leaf is, such as 60, or None for one that covers all, not {self.leaf!r}")
        if self.film is not None:
            try:
                least, most = self.film
            except (TypeError, ValueError):
                raise TypeError(f"'film' takes the least and the most nanometres, such as (150, 300), not {self.film!r}") from None
            number("film", least, "nanometres from 0", least=0.0)
            number("film", most, "nanometres from the least to the most", least=least)
        if self.color is None and (self.metallic or self.clearcoat or self.film or self.reach is not None or self.leaf):
            raise ValueError("a finish with no color lays nothing on the sheet, so it is no metal, no varnish and no film: "
                             "give it a color")


def _plain(name: str, color: object) -> None:
    """Refuses what is no single colour. A finish is one amount of each thing in one place, so its colour is one too."""
    if not isinstance(color, str) and not (isinstance(color, (tuple, list)) and all(hasattr(each, "__float__") for each in color)):
        raise TypeError(f"the {name!r} of a finish is one colour, such as '#ffd679', and not {color!r}: a mark that is to "
                        f"run from one colour to another is printed in ink, in a colour that no finish is named for")
    colors.rgba(color)


#: Ink that sank into the sheet.
INK = Finish("#1c1b18", roughness=0.8)
#: The bronze of a metallic ink: flakes in a varnish, which shine and never mirror.
METALLIC_INK = Finish("#b29866", metallic=0.6, roughness=0.6, skin="flakes")
#: Gold foil pressed off its carrier by a hot die, a hair under the sheet, which stays off the valleys of a rough grain.
FOIL = Finish("#ffd679", metallic=1, roughness=0.17, struck=-0.7, bowed=0.07, pressed=0.92, reach=0.1, skin="pull")
#: Foil over an embossing die.
RAISED_FOIL = replace(FOIL, raised=3, struck=0, bowed=0.14)
#: Red clay on a cushion of gesso, as it stands before leaf is laid on it.
CLAY = Finish("#7d2f1c", roughness=0.5, raised=3, bowed=0.16, pressed=1)
#: Gold leaf laid by hand over that clay, as it is before it is burnished.
MATT_LEAF = replace(CLAY, color="#ffd679", metallic=1, roughness=0.36, skin="creases", leaf=60)
#: Leaf rubbed to a mirror with a stone.
BURNISHED_LEAF = replace(MATT_LEAF, roughness=0.08, skin="strokes", anisotropy=0.7)
#: Clear varnish on one place: a gloss that darkens a little what it is laid on.
VARNISH = Finish("#5c42181c", bowed=0.16, clearcoat=1)
#: The sheet pushed up, with nothing printed.
BLIND_EMBOSS = Finish(raised=4, bowed=0.03, pressed=0.93)
#: The sheet pushed down, with nothing printed.
DEBOSS = Finish(raised=-4, bowed=-0.03, pressed=0.93)
#: Silver foil under a clear film that parts light into colours.
FILMED_FOIL = replace(FOIL, color="#b4bac5", reach=0.17, film=(150, 300))

#: What of a page is given no finish: ink in the colours it is drawn in.
PRINTED = replace(INK, color=OWN)
