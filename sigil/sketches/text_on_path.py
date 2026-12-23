"""A run of type set on a curve, and every option that decides where it sits.

A path is the baseline of each run. A glyph is stood on the curve where its
middle lies, and turned to the way the curve heads there. The faint guide
under a run is the path it is set on.

Where along it: a share of the path's length, and which part of the run
stands there, its start, its middle or its end. A closed path goes round
again. Off it: a distance to the left of travel, which is outward on a
clockwise ring. The lower half of a ring reads upside down until the run is
flipped, and then the whole run walks the ring the other way. Set along the
radius, each glyph stands like a spoke. A run is fitted to its path by the
size of its type, or by stretching every advance.

The last row turns each glyph to the nearest of a ladder of angles, and
then to the tangent itself. The same large letter is drawn both ways and
compared pixel by pixel, and the place the two part most is shown from
each. Nothing moves.

EDIT THESE FIRST
  RING — the side of the square every ring is inscribed in.
  LABEL, DISPLAY, DETAIL — the running size, the display size and the compared letter's.
  MAGNIFICATION — how far the compared place is enlarged.
"""

from math import cos, pi, sin, tau

import numpy

from sigil import Graphics, io, kit, motion, render_cpu, shapes, sketch
from sigil.elements import Tree, image, rule
from sigil.geometry import Transform
from sigil.text import layout

CELL, PICTURE, RING = 240, 200, 160
LABEL, DISPLAY, DETAIL = 15, 64, 260
RASTER = 328, 420
CROP = 26, 20
MAGNIFICATION = 8
FACE = "'Iowan Old Style', Georgia, 'Times New Roman', serif"

START, CENTER, END = 0, 0.5, 1  # the share of a run that stands at its place on the path

CIRCLE = shapes.inscribed(shapes.circle(), object_fit="fill")
ARC = shapes.inscribed(shapes.sector(start="200deg", stop="540deg", inner=1))
SPIRAL = shapes.inscribed(shapes.spiral(3.2, start=0))

SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", family="system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=26),
    rule(".well", width=CELL, height=PICTURE),
]


def run(graphics, words, path, *, at=0.0, align=START, offset=0.0, size=LABEL, flip=False, radial=False, fit=None,
        ladder=True):
    """Words set on a path in the pen's fill, the ``align`` share of the run standing ``at`` a share of the path.

    ``ladder`` turns each glyph to the nearest of a set of angles, more of
    them the larger the type.
    """
    length = path.length()

    def set_at(size):
        setting = layout(words, family=FACE, size=size)
        return setting, setting.glyphs[-1].x + setting.glyphs[-1].advance

    setting, width = set_at(size)
    if fit == "size":
        size *= length / width
        setting, width = set_at(size)
    stretch = length / width if fit == "spacing" else 1
    if flip:
        path, at, align = path.reversed(), 1 - at, 1 - align
    steps = motion.clamp(round(size * 16), 64, 2048)
    placed = []
    for glyph in setting.glyphs:
        distance = at * length + stretch * (glyph.x + glyph.advance / 2 - align * width)
        if path.is_closed():
            distance %= length
        elif not 0 <= distance <= length:
            continue
        x, y, angle = path.sample(distance)
        turn = angle - pi / 2 if radial else angle
        if ladder:
            turn = round(turn * steps / tau) * tau / steps
        placed.append(setting.rest(glyph)._replace(
            transform=Transform.translate(x + offset * sin(angle), y - offset * cos(angle)) @ Transform.rotate(turn)
            @ Transform.translate(-glyph.advance / 2, 0)))
    graphics.glyphs(setting, placed)


def cell(label, code, caption, words, shape=CIRCLE, **setting):
    """A run on a path in the ring's square, over the path as a faint line."""
    def draw(graphics):
        graphics.translate((CELL - RING) / 2, (PICTURE - RING) / 2)
        path = shape(RING, RING)
        graphics.no_fill()
        graphics.stroke(kit.PALETTE.rule)
        graphics.path(path)
        graphics.no_stroke()
        graphics.fill(kit.PALETTE.figure)
        run(graphics, words, path, **setting)

    return kit.figure(kit.well(draw), label=label, code=code, caption=caption)


def display(ladder):
    def draw(graphics):
        graphics.translate(14, 14)
        graphics.fill(kit.PALETTE.figure)
        run(graphics, "Ravello", CIRCLE(CELL - 28, PICTURE - 28), at=0.75, align=CENTER, offset=-45, size=DISPLAY,
            ladder=ladder)

    return kit.well(draw)


def letter(ladder):
    """The compared letter's pixels, on an oval and inside it."""
    width, height = RASTER
    graphics = Graphics(width, height)
    graphics.translate(4, 114)
    graphics.fill("white")
    run(graphics, "R", CIRCLE(width - 8, height - 8), at=0.78, align=CENTER, offset=-140, size=DETAIL, ladder=ladder)
    return io.to_array(render_cpu(graphics.finish(), width, height))


def compared():
    """What the two settings of the letter come to, and each one's pixels round the place they part most."""
    drawings = letter(True), letter(False)
    apart = abs(drawings[0][..., 3].astype(int) - drawings[1][..., 3])
    down, across = numpy.unravel_index(apart.argmax(), apart.shape)
    left = motion.clamp(int(across) - CROP[0] // 2, 0, RASTER[0] - CROP[0])
    top = motion.clamp(int(down) - CROP[1] // 2, 0, RASTER[1] - CROP[1])
    wells = [kit.well(image(io.image(drawing[top:top + CROP[1], left:left + CROP[0]]), image_rendering="pixelated",
                            width=CROP[0] * MAGNIFICATION, height=CROP[1] * MAGNIFICATION), place="center")
             for drawing in drawings]
    return f"{numpy.count_nonzero(apart)} pixels differ · widest gap {apart.max()} of 255", *wells


@sketch(size=(1100, 1560), capture_at=0.05, tags=("Typography/Lettering",))
class TextOnPath:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        begins, under, whole = "BEGINS HERE AND RUNS ON", "UNDER THE RING", "ROUND THE WHOLE RING · "
        parted, snapped, exact = compared()
        self.tree.render(kit.stage(
            kit.section("01  WHERE ALONG IT", kit.comparison(
                cell("START", "at 0.75 · Align::Start", "The run begins at the fraction.", begins, at=0.75),
                cell("CENTRE", "at 0.75 · Align::Center", "The run straddles it.", begins, at=0.75, align=CENTER),
                cell("END", "at 0.75 · Align::End", "The run finishes at it.", begins, at=0.75, align=END),
                cell("WRAPPED", "at 1.6 · Align::Center", "A closed path wraps the fraction: 1.6 is 0.6.",
                     "ROUND AND ROUND", at=1.6, align=CENTER),
            ), note="at = 0.75 on a closed ring · what align pins there"),
            kit.section("02  OFF THE BASELINE", kit.comparison(
                cell("OUTWARD", "offset = 12", "Positive is left of travel: outside a clockwise ring.",
                     "RIDING OUTSIDE", at=0.75, align=CENTER, offset=12),
                cell("AS ENGRAVED", "at 0.25 · autoFlip off",
                     "Glyph-up points outward everywhere, so the lower half reads inverted.",
                     under, at=0.25, align=CENTER),
                cell("FLIPPED", "at 0.25 · autoFlip = true",
                     "The lower half turned to read right way up, as signage sets it.",
                     under, at=0.25, align=CENTER, flip=True),
                cell("ALONG THE RADIUS", "orient = Radial",
                     "Each glyph stands like a spoke, the way a compass rose is lettered.",
                     "NORTH · EAST · SOUTH · WEST · ", radial=True, fit="spacing"),
            ), note="Offset · the lower half, as engraved and flipped · the radius"),
            kit.section("03  OPEN PATHS AND FIT", kit.comparison(
                cell("AN OPEN ARC", "arc(200°, 340°) · Start",
                     "Walked from its own start; glyphs past the end are dropped.", "OVER THE ARCH OF THE DOOR", ARC),
                cell("A SPIRAL", "spiral(3.2) · at 0.42", "Every turn is one coordinate; the run winds in.",
                     "a tight spiral carries its whole run", SPIRAL, at=0.42, align=CENTER),
                cell("FITTED BY SIZE", "fit = Size", "The type grows until the run closes on its own seam.",
                     whole, fit="size"),
                cell("FITTED BY SPACING", "fit = Spacing",
                     "The size holds; every advance stretches to close the ring.", whole, fit="spacing"),
            ), note="An arc and a spiral walked end to end · a run fitted to a ring"),
            kit.section("04  EXACT TANGENT", kit.comparison(
                kit.figure(display(True), label="SNAPPED", code="64 px · exactTangent = false",
                           caption="The default: each turn on the rotation ladder."),
                kit.figure(display(False), label="EXACT", code="64 px · exactTangent = true",
                           caption="The same letters on continuous tangents."),
                kit.figure(snapped, label="SNAPPED, ENLARGED", code="260 px · where they part most",
                           caption="The edge where the two differ most, eight times."),
                kit.figure(exact, label="EXACT, ENLARGED", code="260 px · the same pixels",
                           caption="The same crop of the exact letter: its edge stands a pixel over."),
            ), note=parted),
            title="Type on a curve",
            subtitle="One run, one baseline. Each option moves the run along it, off it, or round it.",
            footer="The baseline resolves against the text node's own box; the faint guide is the same generator in "
                   "the same box.",
        ))

    def draw(self):
        return self.tree
