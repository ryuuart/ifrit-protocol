"""What the sections share: a scene in a well with a drawing over it, arrows in space, and lines and words of the house on a drawing."""

import numpy as np

from sigil import Graphics, kit, solids
from sigil.elements import canvas
from sigil.world import instances, model

from along_a_curve.track import GREY, INK, RED, rods, turned

PALETTE = kit.PALETTE
HEAD = solids.lathe([(0, 1), (.36, 0), (0, 0)], segments=20)


def shown(stage, height, over=None):
    """A scene that fills a well, and what is drawn over it."""
    return kit.well(stage, None if over is None else canvas(over, position="absolute", inset=0), place="stretch", position="relative",
                    height=height)


def arrows(roots, ways, long, made, radius=.09):
    """An arrow from each root, along each way."""
    roots, ways = np.array(roots, float), np.array(ways, float)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    head = 7 * radius
    across = np.cross(ways, [.31, .17, .93])
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    return [rods(list(zip(roots, roots + (long - head) * ways)), radius, made),
            instances(model(HEAD, material=made), roots + (long - head) * ways,
                      rotation=np.array([turned(x, y) for x, y in zip(across, ways)]), scale=head)]


def triads(places, long=3.4, radius=.085):
    """The three ways of each place: ahead in ink, up in red and longer, right in grey."""
    roots = [place.position for place in places]
    return [arrows(roots, [place.forward for place in places], .8 * long, INK, radius),
            arrows(roots, [place.up for place in places], 1.25 * long, RED, radius),
            arrows(roots, [place.right for place in places], .8 * long, GREY, radius)]


def words(graphics: Graphics, said, x, y, *, color=PALETTE.foreground, size=11.0, weight=400, align="left"):
    """A line of words of the house on a drawing, its foot at y."""
    graphics.push()
    graphics.no_stroke()
    graphics.fill(color)
    graphics.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    graphics.text_align(align, "alphabetic")
    graphics.text(said, x, y)
    graphics.pop()


def pen(graphics: Graphics, color=PALETTE.foreground, width=1.0):
    """A line and no fill."""
    graphics.no_fill()
    graphics.stroke(color)
    graphics.stroke_width(width)


def dart(graphics: Graphics, x, y, dx, dy, color=PALETTE.foreground, width=2.0):
    """An arrow on a drawing, from a point, so far across and down."""
    long = (dx * dx + dy * dy) ** .5
    if long < 1:
        return
    ux, uy = dx / long, dy / long
    head = min(9, long)
    pen(graphics, color, width)
    graphics.stroke_linecap("butt")
    graphics.line(x, y, x + dx - ux * head * .8, y + dy - uy * head * .8)
    graphics.no_stroke()
    graphics.fill(color)
    tip, back = (x + dx, y + dy), (x + dx - ux * head, y + dy - uy * head)
    graphics.triangle(*tip, back[0] - uy * head * .42, back[1] + ux * head * .42, back[0] + uy * head * .42, back[1] - ux * head * .42)
