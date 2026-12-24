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
  RING, SMALLER — the side of the square a ring is inscribed in, and of one whose type stands far outside it.
  LABEL, DISPLAY, DETAIL — the running size, the display size and the compared letter's.
  MAGNIFICATION — how far the compared place is enlarged.
"""

from math import atan2, tau

from sigil import Graphics, io, kit, motion, render_cpu, shapes, sketch
from sigil.elements import Tree, image, rule
from sigil.geometry import Transform
from sigil.text import layout

CELL, PICTURE, RING, SMALLER = 240, 200, 160, 130
LABEL, DISPLAY, DETAIL = 15, 64, 260
RASTER = 328, 420
CROP = 26, 20
MAGNIFICATION = 8
FACE = "'Iowan Old Style', Georgia, 'Times New Roman', serif"

# Every advance stretched by as much, until the run is as long as its path.
SPACED = dict(text_length="100%", length_adjust="spacingAndGlyphs")

CIRCLE = shapes.inscribed(shapes.circle(), object_fit="fill")
ARC = shapes.inscribed(shapes.sector(start="200deg", end="540deg", inner_radius=1))
SPIRAL = shapes.inscribed(shapes.spiral(3.2, start=0))

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=26),
    rule(".well", width=CELL, height=PICTURE),
]


def run(graphics, words, path, *, size=LABEL, fitted=False, ladder=True, **placing):
    """Words set on a path as ``placing`` says, in the pen's fill, their type ``fitted`` to its length where asked for.

    ``ladder`` turns each glyph to the nearest of a set of angles, more of
    them the larger the type. However far apart the letters are brought,
    each stays as wide as it is set.
    """
    setting = layout(words, font_family=FACE, font_size=size)
    if fitted:
        size *= path.length() / setting.width
        setting = layout(words, font_family=FACE, font_size=size)
    steps = motion.clamp(round(size * 16), 64, 2048)
    middles = {(glyph.run, glyph.index): glyph.advance / 2 for glyph in setting.glyphs}
    placed = []
    for place in setting.on_path(path, **placing):
        across, down, *_ = place.transform.coefficients
        turn = atan2(down, across)
        if ladder:
            turn = round(turn * steps / tau) * tau / steps
        middle = middles[place.run, place.index]
        placed.append(place._replace(transform=Transform.translate(*place.transform.apply(middle, 0))
                                     @ Transform.rotate(turn) @ Transform.translate(-middle, 0)))
    graphics.glyphs(setting, placed)


def cell(label, code, caption, words, shape=CIRCLE, ring=RING, **setting):
    """A run on a path in the ring's square, over the path as a faint line."""
    def draw(graphics):
        graphics.translate((CELL - ring) / 2, (PICTURE - ring) / 2)
        path = shape(ring, ring)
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
        run(graphics, "Ravello", CIRCLE(CELL - 28, PICTURE - 28), start_offset="75%", text_anchor="middle",
            baseline_shift=-45, size=DISPLAY, ladder=ladder)

    return kit.well(draw)


def letter(ladder):
    """The compared letter's pixels, on an oval and inside it."""
    width, height = RASTER
    graphics = Graphics(width, height)
    graphics.translate(4, 114)
    graphics.fill("white")
    run(graphics, "R", CIRCLE(width - 8, height - 8), start_offset="78%", text_anchor="middle", baseline_shift=-140,
        size=DETAIL, ladder=ladder)
    return io.to_array(render_cpu(graphics.finish(), width, height))


def compared():
    """What the two settings of the letter come to, and each one's pixels round the place they part most."""
    drawings = letter(True), letter(False)
    apart = io.difference(*drawings, channels="a")
    left = motion.clamp(apart.x - CROP[0] // 2, 0, RASTER[0] - CROP[0])
    top = motion.clamp(apart.y - CROP[1] // 2, 0, RASTER[1] - CROP[1])
    wells = [kit.well(image(io.image(drawing[top:top + CROP[1], left:left + CROP[0]]), image_rendering="pixelated",
                            width=CROP[0] * MAGNIFICATION, height=CROP[1] * MAGNIFICATION), place="center")
             for drawing in drawings]
    return f"{apart.differing} pixels differ · widest gap {apart.widest} of 255", *wells


@sketch(size=(1100, 1560), capture_at=0.05, tags=("Typography/Lettering",))
class TextOnPath:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        begins, under, whole = "BEGINS HERE AND RUNS ON", "UNDER THE RING", "ROUND THE WHOLE RING · "
        parted, snapped, exact = compared()
        self.tree.render(kit.stage(
            kit.section("01  WHERE ALONG IT", kit.comparison(
                cell("START", "75% · text_anchor = start", "The run begins at the fraction.", begins,
                     start_offset="75%"),
                cell("CENTRE", "75% · text_anchor = middle", "The run straddles it.", begins, start_offset="75%",
                     text_anchor="middle"),
                cell("END", "75% · text_anchor = end", "The run finishes at it.", begins, start_offset="75%",
                     text_anchor="end"),
                cell("WRAPPED", "160% · text_anchor = middle", "A closed path wraps the fraction: 1.6 is 0.6.",
                     "ROUND AND ROUND", start_offset="160%", text_anchor="middle"),
            ), note="start_offset = 75% on a closed ring · what text_anchor pins there"),
            kit.section("02  OFF THE BASELINE", kit.comparison(
                cell("OUTWARD", "baseline_shift = 12", "Positive is left of travel: outside a clockwise ring.",
                     "RIDING OUTSIDE", start_offset="75%", text_anchor="middle", baseline_shift=12, ring=SMALLER),
                cell("AS ENGRAVED", "25% · side = left",
                     "Glyph-up points outward everywhere, so the lower half reads inverted.",
                     under, start_offset="25%", text_anchor="middle"),
                cell("FLIPPED", "25% · side = auto",
                     "The lower half turned to read right way up, as signage sets it.",
                     under, start_offset="25%", text_anchor="middle", side="auto"),
                cell("ALONG THE RADIUS", "offset_rotate = auto -90deg",
                     "Each glyph stands like a spoke, the way a compass rose is lettered.",
                     "NORTH · EAST · SOUTH · WEST · ", offset_rotate="auto -90deg", **SPACED),
            ), note="Offset · the lower half, as engraved and flipped · the radius"),
            kit.section("03  OPEN PATHS AND FIT", kit.comparison(
                cell("AN OPEN ARC", "sector · 200deg to 540deg",
                     "Walked from its own start; glyphs past the end are dropped.", "OVER THE ARCH OF THE DOOR", ARC),
                cell("A SPIRAL", "spiral(3.2) · start_offset = 42%", "Every turn is one coordinate; the run winds in.",
                     "a tight spiral carries its whole run", SPIRAL, start_offset="42%", text_anchor="middle"),
                cell("FITTED BY SIZE", "size × length / width", "The type grows until the run closes on its own seam.",
                     whole, fitted=True, ring=SMALLER),
                cell("FITTED BY SPACING", "text_length = 100%",
                     "The size holds; every advance stretches to close the ring.", whole, **SPACED),
            ), note="An arc and a spiral walked end to end · a run fitted to a ring"),
            kit.section("04  EXACT TANGENT", kit.comparison(
                kit.figure(display(True), label="SNAPPED", code="64 px · ladder = True",
                           caption="Each turn on the nearest rung of the ladder."),
                kit.figure(display(False), label="EXACT", code="64 px · ladder = False",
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
