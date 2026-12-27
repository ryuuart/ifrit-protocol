"""The finishes: each is a list of coats, from the back to the front, and goes on any outline.

A slope, a round, a glow and a shade are shares of how thick the outline is
at its thickest, which of a pill is its height. Of the height of a letter it
would say nothing: a thin one and a heavy one are as tall. A tube of neon,
the walls of a forme and a line drawn round a thing keep their own width.
"""

from functools import partial

from sigil import kit
from sigil.color import mix, with_alpha
from sigil.elements import Shadow, box, paint

from finish_on_outline.coats import by_distance, domed, glazed, glinted, mirrored, pressed, tube
from finish_on_outline.edges import deepest

INK, PAPER, RED, NIGHT = kit.PALETTE.figure, kit.PALETTE.background, kit.PALETTE.warm, kit.DARK.background
STONE, STOCK = "#8d8880", kit.PALETTE.cell      # chrome is lost on black and on white, and on stone both ends of it read
ENAMEL, GAS, SILVER, BRASS = "#a5060a", "#ff3a2a", "#b9bcc0", "#ffe9b8"


def chrome(thick: float, fold: float = 0.17) -> list:
    """A folded sheet with a chiselled rim: every tone in it is the room's."""
    return [
        paint.shadow(Shadow(1, 1.5, 2, color="#000000b0"), Shadow(0.05 * thick, 0.09 * thick, 0.12 * thick, color="#0000006b")),
        mirrored(lean=0, crown=(0.06, 0.34), fold=fold),
        paint.shadow(Shadow(0, 0.05 * thick, 0.09 * thick, color="#00000073", inset=True)),
        mirrored(section="chisel", width=0.15 * thick, lean=0.85, rim=True),
        paint.stroke("#17181a", align="outside"),
    ]


TINT = (0.10, 0.64, 0.96)
PALE = (0.78, 0.96, 1)
# What the resin is from its top to its foot: how far down, and how much of what is mixed into the tint.
BODY = [(0, 0.82, "black"), (0.18, 0.52, "black"), (0.49, 0.22, "black"), (0.68, 0, "black"), (0.88, 0.52, PALE), (1, 0.60, "black")]
SHARES = {
    "round, in": 0.50,
    "halo, down": 0.14,
    "halo, blur": 0.22,
    "vignette, in": 0.30,
    "recess, down": 0.06,
    "recess, in": 0.12,
}
SKIN = {"lean": 0.8, "clear": 0.16}             # how steep the round is at its rim, and how much of the room lies on it
tint = partial(mix, TINT, space="srgb")


def gel(thick: float, crown=(0.62, 0.0), turn=0.0) -> list:
    """A dome of clear resin: its colour on the ground, its body, light at its foot, a dark rim, and the room in its skin."""
    _, down, blur, vignette, fallen, recess = (share * thick for share in SHARES.values())
    glow = [("#ffffff00", 0), ("#ffffff00", 0.55), (with_alpha(tint("white", 0.7), 0.5), 0.865), (with_alpha(tint("white", 0.25), 0.154), 1)]
    dark = (0.015, 0.035, 0.09)
    return [
        paint.shadow(Shadow(0, down, blur, color=with_alpha(tint("white", 0.1), 0.6))),
        domed(*((tint(other, amount), at) for at, amount, other in BODY)),
        paint.layer(domed(*glow), blend_mode="screen"),
        by_distance(((*dark, 0), -vignette), ((*dark, 0.06), -0.4 * vignette), ((*dark, 0.36), 0), cut=True),
        paint.stroke(with_alpha(tint("black", 0.7), 0.8), align="inside"),
        by_distance(((*dark, 0), -recess), ((*dark, 0.42), 0), y=fallen, cut=True),
        glinted(crown=crown, turn=turn, **SKIN),
    ]


def bevel(thick: float) -> list:
    """Flat metal whose edge the library lights: one side pale and the other dark."""
    return [
        paint.shadow(Shadow(1, 2, 4, color="#00000080")),
        paint.fill(SILVER),
        paint.bevel(depth=0.035 * thick + 0.6, size=0.05 * thick + 0.6),
    ]


def enamel(thick: float) -> list:
    """Glass in a cell, and the wall of the cell left bare and polished: that is the keyline."""
    wall = 0.05 * thick + 0.7
    return [
        paint.shadow(Shadow(1, 2, 3, color="#00000090")),
        mirrored(lean=0, crown=(0.2, 0.5), tint=BRASS),
        glazed(ENAMEL, within=wall, width=0.2 * thick, rays=36, crown=(0.4, 0.5)),
    ]


def neon(thick: float) -> list:
    """A tube along the middle of a stroke as thin as itself, and otherwise along the edge."""
    return [tube(GAS)]


def letterpress(thick: float) -> list:
    """Ink at the bottom of what the forme pressed into the paper."""
    return [pressed(INK)]


def inset(thick: float) -> list:
    """A pocket with no ink: a shade under its upper edge, and a light on its lower lip."""
    return [
        paint.shadow(Shadow(0, 1.2, color="#ffffffe0")),
        paint.fill("#d3cdbd"),
        paint.shadow(Shadow(1, 0.05 * thick + 1.2, 0.09 * thick + 1.6, color="#14141099", inset=True)),
    ]


def dressed(finish, outline, **declared):
    """An element as large as an outline, in a finish."""
    _, _, width, height = outline.bounds()
    return box(width=width, height=height, flex_shrink=0, border_shape=outline, paint=finish(2 * deepest(outline)), **declared)
