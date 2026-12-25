"""A run of type set on a curve, and every option that decides where it sits, each over its path pulled straight.

A path is the baseline of each run. A glyph is stood on the curve where its
middle lies, and turned to the way the curve heads there. The thin line
under a run is the path it is set on, and red is where ``start_offset``
falls on it. At the foot of a field is the same path pulled straight, with a
mark for the middle of every letter and how far along the first and the last stand.

The large ring shows how a path is counted: in shares of its length, from
where it begins and the way it is drawn. The rows under it are where along
it a run stands, by its start, its middle or its end, on a closed path that
goes round again; how far off it, which way up, and along the radius; and
how a run lies on a path with two ends, or is fitted to the whole of one, by
the size of its type or by stretching every advance.

The last row turns each glyph to the nearest of a ladder of angles, and
then to the tangent itself. The same large letter is drawn both ways and
compared pixel by pixel, and the place the two part most is shown from
each. Nothing moves.

EDIT THESE FIRST
  RING, SMALLER, ACROSS — the side of the square a ring is inscribed in, a smaller one and the large one.
  LABEL, LARGE, DISPLAY, DETAIL — the running size, that on the large ring, the display size and the compared letter's.
  MAGNIFICATION — how far the compared place is enlarged.
"""

from math import atan2, cos, degrees, sin, tau

from sigil import Graphics, io, kit, motion, render_cpu, shapes, sketch
from sigil.color import rgba
from sigil.elements import Tree, box, image, row
from sigil.geometry import Transform
from sigil.text import layout

INK, RED, GREY, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky"))
CELL, PICTURE, RING, SMALLER = 288, 262, 184, 150
WIDE, HIGH, ACROSS = 801, 616, 430  # the field of the large ring, and that ring
LABEL, LARGE, DISPLAY, DETAIL = 17, 52, 64, 260
OVAL, SHOWN = (212, 172), 1.5  # what the word at the display size is set on, and how many times as large it is shown
RASTER = 328, 420
MAGNIFICATION, LOW = 8, 128
CROP = CELL // MAGNIFICATION, LOW // MAGNIFICATION  # as many of the letter's pixels as fill a field so LOW
BEGINS, UNDER, WHOLE = "BEGINS HERE AND RUNS ON", "UNDER THE RING", "ROUND THE WHOLE RING · "
FACE = "'Iowan Old Style', Georgia, 'Times New Roman', serif"

# Every advance stretched by as much, until the run is as long as its path.
SPACED = dict(text_length="100%", length_adjust="spacingAndGlyphs")

CIRCLE = shapes.inscribed(shapes.circle(), object_fit="fill")
ARC = shapes.inscribed(shapes.sector(start="200deg", end="540deg", inner_radius=1))
SPIRAL = shapes.inscribed(shapes.spiral(3.2, start=0))


def rungs(size):
    """How many angles a turn is divided into: more of them the larger the type."""
    return motion.clamp(round(size * 16), 64, 2048)


def run(words, path, *, size=LABEL, ladder=True, **placing):
    """Words as they are laid out, and where each glyph goes on a path as ``placing`` says.

    ``ladder`` turns each glyph to the nearest of a set of angles. However
    far apart the letters are brought, each stays as wide as it is set.
    """
    setting = layout(words, font_family=FACE, font_size=size)
    step, placed = tau / rungs(size), []
    for place in setting.on_path(path, **placing):
        turn, middle = heading(place), half(setting, place)
        if ladder:
            turn = round(turn / step) * step
        placed.append(place._replace(transform=Transform.translate(*place.transform.apply(middle, 0))
                                     @ Transform.rotate(turn) @ Transform.translate(-middle, 0)))
    return setting, placed


def heading(place):
    """The angle a placed glyph is turned to."""
    across, down, *_ = place.transform.coefficients
    return atan2(down, across)


def half(setting, place):
    """Half the advance of a placed glyph."""
    return next(glyph.advance for glyph in setting.glyphs if (glyph.run, glyph.index) == (place.run, place.index)) / 2


def standing(setting, placed, path):
    """Each letter of a run, and how far along the path its middle stands, as a share of its length."""
    letters = {(glyph.run, glyph.index): setting.text[glyph.character] for glyph in setting.glyphs}
    return [(letters[place.run, place.index], path.nearest(*place.transform.apply(half(setting, place), 0))[2] / path.length())
            for place in placed if letters[place.run, place.index].strip()]


def fits(words, ring):
    """How many times over a run at the running size goes into the length of a ring."""
    return CIRCLE(ring, ring).length() / layout(words, font_family=FACE, font_size=LABEL).width


def crossing(graphics, path, share, near, far):
    """A line square to the path at a share of its length, from ``near`` to ``far`` on the right of travel."""
    x, y, angle = path.point_at_length(share % 1 * path.length())
    graphics.line(x - near * sin(angle), y + near * cos(angle), x - far * sin(angle), y + far * cos(angle))


def straightened(graphics, letters, offset, width, high):
    """A path pulled straight from 0 to 100%: a mark for each letter, and in red the offset."""
    graphics.no_stroke()
    graphics.fill(HAIR)
    graphics.rect(0, 0, width, 1)
    for end in (0, width - 1):
        graphics.rect(end, -high, 1, high)
    graphics.fill(INK)
    for _, share in letters:
        graphics.rect(round(share * width) - 1, -high, 2, high)
    graphics.fill(RED)
    graphics.rect(round(offset % 1 * width) - 1, -high - 4, 3, high + 8)


def cell(label, words, caption, *, shape=CIRCLE, ring=RING, size=LABEL, made=(), unsaid=(), figure=None, **placing):
    """A run on a path, over the path as a thin line and the same path pulled straight.

    The figure is the offset, unless it is given; ``made`` is what is said
    of the run before how it is placed, and ``unsaid`` names what is left
    out of that.
    """
    path = shape(ring, ring)
    setting, placed = run(words, path, size=size, **placing)
    letters = standing(setting, placed, path)
    offset = float(placing.get("start_offset", "0%").rstrip("%")) / 100
    stated = [f'{name}="{value}"' if isinstance(value, str) else f"{name}={value}" for name, value in placing.items()
              if name not in unsaid]
    # What reads the right way up under a ring stands inside it, and the mark of its place then outside.
    near, far = (-11, -2) if placing.get("side") == "auto" else (2, 11)
    # A spiral has its own turns where a ring has room.
    beside = (-38, 6) if shape is SPIRAL else (ring / 2, ring / 2)

    def draw(graphics):
        with graphics.state():
            graphics.translate((CELL - ring) / 2, (PICTURE - 40 - ring) / 2)
            graphics.no_fill()
            graphics.stroke(HAIR)
            graphics.path(path)
            graphics.stroke(RED)
            graphics.stroke_width(3)
            crossing(graphics, path, offset, near, far)
            graphics.no_stroke()
            graphics.fill(INK)
            graphics.glyphs(setting, placed)
            graphics.text_style(kit.SANS, 34, font_weight=500, letter_spacing=-0.7)
            graphics.text_align("left" if shape is SPIRAL else "center", "middle")
            graphics.text(figure or placing["start_offset"], *beside)
        width = CELL - 28
        graphics.translate(14, PICTURE - 24)
        straightened(graphics, letters, offset, width, 9)
        graphics.fill(GREY)
        graphics.text_style(kit.SANS, 10.5)
        graphics.text_align("center")
        for letter, share in (letters[0], letters[-1]):
            graphics.text(f"{letter} {share:.0%}", motion.clamp(share * width, 14, width - 14), 14)

    return kit.figure(kit.well(draw, height=PICTURE), label=label, caption=caption,
                      code=", ".join([*made, *stated, *("…" for _ in unsaid)]))


def close():
    """The first of the runs on a large ring marked off in hundredths of its length, and what it comes to."""
    path = CIRCLE(ACROSS, ACROSS)
    setting, placed = run(BEGINS, path, size=LARGE, ladder=False, start_offset="75%")
    letters = standing(setting, placed, path)
    (first, begins), (last, ends) = letters[0], letters[-1]
    x, y, angle = path.point_at_length(begins * path.length())

    def ring(graphics, thin=1.0):
        graphics.no_fill()
        graphics.stroke(INK)
        graphics.stroke_width(thin)
        graphics.path(path)
        for hundredth in range(100):
            crossing(graphics, path, hundredth / 100, 0, 13 if hundredth % 10 == 0 else 8 if hundredth % 5 == 0 else 4)
        graphics.stroke(RED)
        graphics.stroke_width(4 * thin)
        crossing(graphics, path, 0.75, 0, 36)
        graphics.no_stroke()
        graphics.fill(INK)
        graphics.glyphs(setting, placed)

    def whole(graphics):
        with graphics.state():
            graphics.translate(24, 56)
            ring(graphics)
            graphics.text_style(kit.SANS, 12)
            graphics.text_align("center", "middle")
            for tenth in range(10):
                x, y, angle = path.point_at_length(tenth / 10 * path.length())
                graphics.text(f"{tenth * 10}%", x - 29 * sin(angle), y + 29 * cos(angle))
        width = WIDE - 80
        graphics.translate(40, HIGH - 28)
        straightened(graphics, letters, 0.75, width, 6)
        graphics.fill(INK)
        graphics.text_style(FACE, LARGE * width / path.length())
        graphics.text_align("center")
        for letter, share in letters:
            graphics.text(letter, share * width, -12)
        graphics.fill(GREY)
        graphics.text_style(kit.SANS, 11)
        for tenth in range(11):
            graphics.text(f"{tenth * 10}%", tenth / 10 * width, 17)

    def enlarged(graphics):
        graphics.translate(172, 384)
        graphics.scale(6.8)
        graphics.translate(-x, -y)
        ring(graphics, 0.45)
        graphics.translate(x, y)
        graphics.rotate(angle)
        graphics.stroke(HAIR)
        graphics.stroke_width(0.25)
        graphics.line(-60, 0, 60, 0)
        graphics.line(0, -60, 0, 20)

    measured = [("The ring", path.length()), ("The run", setting.width),
                (f"To the middle of its first letter, {first}", begins * path.length()),
                (f"To the middle of its last, {last}", ends * path.length())]
    return (
        kit.section("One run on a ring", kit.well(
            whole,
            box(kit.numeral("75%", font_size=130), position="absolute", left=24, width=ACROSS, top=56, height=ACROSS,
                align_items="center", justify_content="center"),
            box("The ring is the baseline. A small tick is a hundredth of its length, and below it is pulled straight.",
                (kit.section(words, row(kit.numeral(f"{length:,.0f}", "px", minor=True, font_size=28),
                                        kit.numeral(f"{length / path.length() * 100:.1f}", "%", minor=True, font_size=28),
                                        justify_content="space-between"), minor=True) for words, length in measured),
                position="absolute", left=WIDE - 16 - 230, top=14, bottom=132, width=230, font_size=12, justify_content="space-between"),
            height=HIGH, position="relative"),
            note="A ring begins at the right and goes round clockwise.", code='start_offset="75%"'),
        kit.section("How it is made", kit.listing(
            f"setting = layout(words, font_size={LARGE}, …)", "placed = setting.on_path(", '    ring, start_offset="75%")',
            "graphics.glyphs(setting, placed)", marked="start_offset"),
            kit.section("Where a letter stands", kit.figure(
                kit.well(enlarged, height=HIGH - 158),
                caption=f"By its middle, turned to the way the ring heads there, {degrees(angle):.1f}° at the {first}."),
                minor=True)),
    )


def display(ladder):
    """A word at the display size inside an oval, as it is laid out, placed and drawn."""
    setting, placed = run("Ravello", CIRCLE(*OVAL), start_offset="75%", text_anchor="middle",
                          baseline_shift=-45, size=DISPLAY, ladder=ladder)

    def draw(graphics):
        graphics.translate((CELL - SHOWN * OVAL[0]) / 2, 10)
        graphics.scale(SHOWN)
        graphics.fill(INK)
        graphics.glyphs(setting, placed)

    return setting, placed, kit.well(draw, height=LOW)


def letter(ladder):
    """The compared letter's pixels, on an oval and inside it."""
    width, height = RASTER
    graphics = Graphics(width, height)
    graphics.translate(4, 114)
    graphics.fill(INK)
    graphics.glyphs(*run("R", CIRCLE(width - 8, height - 8), start_offset="78%", text_anchor="middle", baseline_shift=-140,
                         size=DETAIL, ladder=ladder))
    return io.to_array(render_cpu(graphics.finish(), width, height))


def compared():
    """The two ways of turning a glyph beside each other: a word, a letter's pixels, and the angles of the word."""
    (setting, snapped, first), (_, exact, second) = display(True), display(False)
    drawings = letter(True), letter(False)
    apart = io.difference(*drawings, channels="a")
    left = motion.clamp(apart.x - CROP[0] // 2, 0, RASTER[0] - CROP[0])
    top = motion.clamp(apart.y - CROP[1] // 2, 0, RASTER[1] - CROP[1])

    # The letter in grey, with every pixel the two do not share in red, by its middle in a field as high as
    # the two beside it and the words between them.
    marked, high = drawings[1].copy(), 2 * LOW + 64
    marked[..., :3] = [round(255 * part) for part in rgba(HAIR)[:3]]
    marked[drawings[0][..., 3] != drawings[1][..., 3]] = [round(255 * part) for part in rgba(RED)]
    rows, places = drawings[1][..., 3].nonzero()
    aside, down = (CELL - int(places.min() + places.max())) // 2, (high - int(rows.min() + rows.max())) // 2

    def enlarged(drawing, label):
        crop = drawing[top:top + CROP[1], left:left + CROP[0]]
        return kit.figure(kit.well(
            image(io.image(crop), image_rendering="pixelated", width=CELL, height=CROP[1] * MAGNIFICATION),
            box(position="absolute", left=(apart.x - left) * MAGNIFICATION - 2, top=(apart.y - top) * MAGNIFICATION - 2,
                width=MAGNIFICATION + 4, height=MAGNIFICATION + 4, border=(2, "solid", RED)), position="relative"),
            label=f"{label}, {MAGNIFICATION} times", code=f"alpha {drawing[apart.y, apart.x, 3]} in the red square")

    turns = [(name, *(degrees(heading(way[index])) for way in (exact, snapped))) for index, name in enumerate(setting.text)]
    return (
        [kit.figure(first, label="Snapped", code=f"{DISPLAY} px, {SHOWN} times, ladder=True"),
         kit.figure(second, label="Exact", code=f"{DISPLAY} px, {SHOWN} times, ladder=False")],
        kit.figure(kit.well(
            image(io.image(marked), position="absolute", left=aside, top=down, width=RASTER[0], height=RASTER[1]),
            box(position="absolute", left=left + aside, top=top + down, width=CROP[0], height=CROP[1], border=(1, "solid", INK)),
            height=high, position="relative"), label=f"Where the two part, {DETAIL} px",
            caption="In red, what differs. The frame is what is enlarged."),
        [enlarged(drawings[0], "Snapped"), enlarged(drawings[1], "Exact")],
        [kit.numeral(f"{apart.differing:,}", label="Pixels that differ", color=INK, font_size=96, gap=12,
                     caption=f"of the R, by {apart.widest} of 255 at the widest"),
         kit.table([(words, f"{one:.2f}°", f"{other:.2f}°", f"{abs(one - other):.2f}°") for words, one, other in turns],
                   heads=("Ravello", "tangent", "nearest rung", "apart"))],
    )


@sketch(size=(1292, 2482), capture_at=0.05, tags=("Typography/Lettering",))
class TextOnPath:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        middle = dict(text_anchor="middle")
        self.tree.render(kit.stage(
            kit.columns(*close(), spans=(8, 4)),
            kit.section("Where along it", kit.comparison(
                cell("Start", BEGINS, "The run begins at the offset.", start_offset="75%", text_anchor="start"),
                cell("Middle", BEGINS, "The run straddles the offset.", start_offset="75%", **middle),
                cell("End", BEGINS, "The run ends at the offset.", start_offset="75%", text_anchor="end"),
                cell("Wrapped", "ROUND AND ROUND", "A closed path goes round again: 160% is 60%.", start_offset="160%", **middle),
            ), index=1, note="start_offset is a share of the path, and text_anchor the part of the run that stands there. "
                             "Under each ring, the same pulled straight, with its first letter and its last."),
            kit.section("Off the baseline", kit.comparison(
                cell("Outward", "RIDING OUTSIDE", "Above 0 is left of travel: outside a clockwise ring.", ring=SMALLER,
                     figure="14 px", start_offset="75%", **middle, baseline_shift=14),
                cell("As engraved", UNDER, "Every letter points outward, here upside down.", start_offset="25%", **middle, side="left"),
                cell("Flipped", UNDER, "Turned over where it stands, as signs are lettered.", start_offset="25%", **middle,
                     side="auto"),
                cell("Along the radius", "NORTH · EAST · SOUTH · WEST · ", "Each letter is a spoke, as on a compass rose.",
                     figure="−90°", unsaid=["length_adjust"], offset_rotate="auto -90deg", **SPACED),
            ), index=2, note="How far from the path, which way up below it, and a quarter turn from the way it heads."),
            kit.section("Open paths, and fit", kit.comparison(
                cell("An open arc", "OVER THE ARCH OF THE DOOR", "From its own start. A letter past the end is left out.", shape=ARC,
                     made=['sector(start="200deg", end="540deg", inner_radius=1)'], start_offset="0%"),
                cell("A spiral", "a tight spiral carries its whole run", "All its turns are one length, and the run winds in.",
                     shape=SPIRAL, made=["spiral(3.2, start=0)"], start_offset="42%", **middle),
                cell("Fitted by size", WHOLE, "The type grows until the run closes on its own seam.", ring=SMALLER,
                     size=LABEL * fits(WHOLE, SMALLER), figure=f"{LABEL * fits(WHOLE, SMALLER):.0f} px",
                     made=[f"font_size={LABEL} * path.length() / setting.width"]),
                cell("Fitted by spacing", WHOLE, "The size holds, and every advance is stretched.",
                     figure=f"× {fits(WHOLE, RING):.2f}", **SPACED),
            ), index=3, note="A path with two ends, and a run brought to the length of a ring."),
            kit.section("On a ladder of angles, and exact", kit.columns(*compared()), index=4, code="round(turn / step) * step",
                        note=f"A turn has {rungs(DISPLAY):,} rungs at {DISPLAY} px. "
                             "A letter takes the nearest, as in the rows above, or its tangent as it is."),
            title="Type on a curve",
            subtitle="One run, one baseline. Each option moves the run along it, off it or round it. "
                     "Red is where start_offset falls.",
            footer="Each run is one layout, placed by on_path() and drawn by glyphs().",
        ))

    def draw(self):
        return self.tree
