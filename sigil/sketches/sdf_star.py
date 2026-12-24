"""One star, and the layers its distance is dressed in.

A star is a few colours laid by how far its outline is: a fill inside, a
border centred on the edge, and a glow that dies away outside it. A drop
shadow is the same distance again, moved and laid under. The first row
changes the outline and the second what it is dressed in. The star is as
large as its box less the room its layers need. Nothing moves.

EDIT THESE FIRST
  SILHOUETTES, DRESSED — the calls, shown as they are written. A star takes
    its points, then a pointiness from 2, a plain polygon, up to the number of points.
  room() — how much of the box a star's layers are given.
"""

from math import cos, exp, pi, sin, tan

from sigil import kit, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import stack
from sigil.elements import Tree, box, rule, text
from sigil.fills import distance
from sigil.motion import smoothstep

WIDTH, HEIGHT = 240, 224
GOLD, BROWN, EMBER, CYAN = "#f7c75c", "#3d2914", "#fa8533", "#6bdbeb"


def room(*, border=2, glow=0, shadow=(0, 0, 0)):
    """How far a star's layers reach past its outline, and a unit over."""
    x, y, blur = shadow
    return border / 2 + max(glow * 3.2, max(abs(x), abs(y)) + blur * 1.5) + 1


def star(points, pointiness, *, border=2, line=BROWN, glow=0, shadow=(0, 0, 0)):
    """A star in the middle of its box, with its shadow, glow, fill and border."""
    reserved = room(border=border, glow=glow, shadow=shadow)
    outline = shapes.star(points, inner_radius=cos(pi / points) - sin(pi / points) / tan(pi / pointiness),
                          radius=min(WIDTH, HEIGHT) / 2 - reserved, x=WIDTH / 2, y=HEIGHT / 2)
    edge = border / 2
    layers = [(GOLD, -edge), (line, -edge), (line, edge)]
    if glow:
        reach = reserved - 1
        places = [edge + (reach - edge) * step / 24 for step in range(25)]
        layers += [(with_alpha(EMBER, exp(-away / glow) * (1 - away / reach)), away) for away in places]
    else:
        layers.append(("transparent", edge))
    x, y, blur = shadow
    if not blur:
        return distance(outline, *layers)
    shade = [(with_alpha("black", 0.8 * (1 - smoothstep(-1, 1, step / 8))), blur * step / 8) for step in range(-8, 9)]
    return stack(distance(outline, *shade, x=x, y=y), distance(outline, *layers))


SILHOUETTES = [
    ("SHALLOW", lambda: star(6, 2), "Six arms; the shallow end of the pointiness range."),
    ("DEEPER", lambda: star(6, 3.4), "Keep the point count; deepen the notches."),
    ("DEEPEST", lambda: star(6, 5), "The notches approach the point-count limit."),
    ("TWELVE POINTS", lambda: star(12, 3), "Twelve arms with pointiness held at three."),
]
DRESSED = [
    ("GLOW · 14 PX", lambda: star(6, 2.6, glow=14), "An exponential halo around the distance field."),
    ("GLOW · 22.4 PX", lambda: star(6, 2.6, glow=22.4), "A wider falloff also reserves more space inside the box."),
    ("DROP SHADOW", lambda: star(6, 2.6, shadow=(0, 9, 12)), "Offset and blur reserve room behind the silhouette."),
    ("BORDER · 9 PX", lambda: star(6, 2.6, border=9, line=CYAN),
     "The centred border uses space inside and outside the edge."),
]
RESERVED = (
    f"Reserved padding   glow {room(glow=14):.0f} px   /   wide glow {room(glow=22.4):.0f} px   /   "
    f"shadow {room(shadow=(0, 9, 12)):.0f} px\n"
    f"A 120 px interior with the wide glow needs a {120 + 2 * room(glow=22.4):.0f} px box."
)
STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.2),
    rule(".title", font_weight=400),
    rule(".subtitle", font_size=12),
    rule(".content", gap=24),
    rule(".footer", margin_top=26),
    rule(".heading", font_size=11.5, font_weight=400, font_family=kit.MONO, letter_spacing=1.4),
    rule(".well", border_radius=0),
]


def row_of(cases):
    return kit.comparison(
        kit.figure(kit.well(box(width=WIDTH, height=HEIGHT, background=call())), label=label, code=kit.source(call),
                   caption=caption)
        for label, call, caption in cases)


@sketch(size=(1100, 1000))
class SdfStar:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.section("THE SILHOUETTE", row_of(SILHOUETTES),
                        note="Pointiness 2 → 3.4 → 5 · then change the number of arms"),
            kit.section("FOUR WAYS TO DRESS ONE DISTANCE", row_of(DRESSED),
                        note="All four below use six points and pointiness 2.6."),
            kit.section("LAYOUT RESERVE IS VISIBLE"),
            text(RESERVED, classes="caption"),
            title="One distance, several layers",
            subtitle="Change the silhouette first; then compare shadow, glow, fill and border",
            footer="Padding protects the effect inside the box. Increasing it reduces the visible interior at a "
                   "fixed extent.",
        ))
        return self.tree
