"""Room made in running text before it is broken: a box that stands in the line, and a band beside every line.

A red box is one unbreakable word of its paragraph, and its drop is how far
its foot hangs below the baseline. Every line of the paragraph is as deep as
the box or the type asks, whichever is more, so a tall box opens the lines it
does not stand in too: one of them stands large, with what it is measured
by, and beside it is how deep a line comes to be for every drop. Under these
the same words have room reserved over each line or under it. Pale red is
the room that was made, on the block the paragraph comes to, and the table
adds up all six.

Nothing moves.

EDIT THESE FIRST
  MEASURE — the width every paragraph is set in.
  BOXES — the width, the height and the drop of the box in each paragraph.
  BANDS — the room before and after every line of each.
"""

from collections import Counter
from typing import NamedTuple

from sigil import kit, sketch
from sigil.elements import Tree, box, canvas, row, rule, text
from sigil.text import InlineBox, TextLayout, layout

MEASURE = 288
BOXES = [("On the baseline", "The foot of the box is on the baseline.", (34, 16, 0)),
         ("Lowered into the line", "The same box, four pixels down, where the type already reaches.", (34, 16, 4)),
         ("Taller than the type", "Every line opens, those without the box too.", (40, 32, 4))]
BANDS = [("No room reserved", "The lines are as deep as their type.", (0, 0)),
         ("Room above", "Over every line, the first among them.", (14, 0)),
         ("Room below", "Under every line that another follows.", (0, 14))]
INK, RED, ROSE, GREY, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "rule"))
PAPER = kit.PALETTE.background
# Spaced as the interface face asks at this size.
TYPE = dict(font_family="system-ui", font_size=14, letter_spacing=0.15)
TIMES = 4.28  # how much larger two of the lines are shown, which ends the field between two words of each
STYLESHEET = [kit.STYLESHEET, rule(".measured", justify_content="center", white_space="nowrap")]

SLOT = "\ufffc"
PLACE = f"Place {SLOT} into the line. It moves with the words and keeps its full width when the paragraph wraps."
RESERVE = ("The same words occupy the same measure. Reserve room before a line for a reading, "
           "or after it for an annotation.")

# How far the type itself reaches over its baseline and under it.
LINE = layout("x", **TYPE)
ASCENT, DESCENT = LINE.baseline, LINE.height - LINE.baseline


class Paragraph(NamedTuple):
    """A paragraph as it was set: the baseline of each line, how deep it all is, and the room made in it.

    ``room`` is where the room lies, each strip a top and a depth, and ``added`` what it adds, line by line.
    """
    setting: TextLayout
    baselines: list[float]
    depth: float
    room: list[tuple[float, float]]
    added: list[float]
    box: tuple[float, float, float, float] | None = None


def reach(height, drop):
    """How far a line goes over its baseline and under it, with a box in it whose foot is ``drop`` below."""
    return max(ASCENT, height - drop), max(DESCENT, drop)


def slotted(width, height, drop):
    """The paragraph with a box in its line, the box's foot ``drop`` below the baseline."""
    above, below = reach(height, drop)
    # The slot has no height, so that its line opens no further than the others, and the letter spacing ends it.
    setting = layout(PLACE, width=MEASURE, line_height=(above + below) / TYPE["font_size"],
                     inline_boxes=[InlineBox(width - TYPE["letter_spacing"], 0)], **TYPE)
    [slot] = setting.inline_boxes
    baselines = [above + line.baseline - setting.baseline for line in setting.lines]
    room = [strip for y in baselines for strip in ((y - above, above - ASCENT), (y + DESCENT, below - DESCENT))]
    return Paragraph(setting, baselines, setting.height, room, [above + below - LINE.height] * len(baselines),
                     (slot.x, baselines[slot.line] + drop - height, width, height))


def reserved(before, after):
    """The paragraph with room ``before`` and ``after`` every line; none is left under the last."""
    setting = layout(RESERVE, width=MEASURE, line_margin=(before, after), **TYPE)
    room = [(line.top - before, before) for line in setting.lines] + [(line.bottom, after) for line in setting.lines[:-1]]
    return Paragraph(setting, [line.baseline for line in setting.lines], setting.height, room, [depth for _, depth in room])


def drawn(pen, paragraph, hair=1, color=HAIR, before=0):
    """A paragraph on the block it comes to, begun some way before it, with the room made in it, its baselines and its box."""
    pen.no_stroke()
    pen.fill(PAPER)
    pen.rect(-before, 0, before + MEASURE, paragraph.depth)
    pen.fill(ROSE)
    for top, depth in paragraph.room:
        pen.rect(-before, top, before + MEASURE, depth)
    pen.fill(color)
    for y in paragraph.baselines:
        pen.rect(-before, y, before + MEASURE, hair)
    if paragraph.box:
        pen.fill(RED)
        pen.rect(*paragraph.box)
    pen.fill(INK)
    pen.text(paragraph.setting, 0, paragraph.baselines[0])


def specimen(paragraph):
    """A paragraph as large as it is set, with how deep each line is beside it, and each room reserved."""
    def draw(pen):
        drawn(pen, paragraph)
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        pen.text_align("right")
        opened = max(paragraph.added) > 0
        for y in paragraph.baselines:
            pen.fill(RED if paragraph.box and opened else GREY)
            pen.text(f"{paragraph.depth / len(paragraph.baselines) if paragraph.box else LINE.height:.1f}", pen.width, y)
        pen.fill(RED)
        for top, depth in () if paragraph.box else paragraph.room:
            if depth > 0:
                pen.text(f"{depth}", pen.width, top + depth / 2 + 4)

    return canvas(draw, width=MEASURE + 44, height=paragraph.depth)


def enlarged(paragraph, size=TIMES):
    """The first two lines ``size`` times as large, running off the field, beside what each is measured by."""
    left, top, drop = 164, 34, BOXES[-1][2][2]
    (above, below), [opened, *_] = reach(*BOXES[-1][2][1:]), paragraph.added

    def draw(pen):
        with pen.state():
            pen.translate(left, top)
            pen.scale(size)
            drawn(pen, paragraph, 1 / size, GREY, 12 / size)
        pen.no_stroke()
        x, y, width, height = (value * size for value in paragraph.box)
        baseline = top + paragraph.baselines[0] * size
        pen.fill(PAPER)
        pen.rect(left + x, baseline, width, 1)
        pen.text_style(kit.SANS, 34, font_weight=500, letter_spacing=-0.7)
        pen.text_align("center")
        pen.text(f"{width / size:.0f} × {height / size:.0f}", left + x + width / 2, top + y + height / 2 + 4)
        pen.text_style(kit.SANS, 11, font_weight=500, letter_spacing=0)
        pen.text(f"drop {drop}", left + x + width / 2, baseline + 12)

        def measured(over, under, value, name, color):
            pen.fill(color)
            pen.rect(left - 24, over, 1.5, under - over)
            pen.rect(left - 28, over, 9, 1)
            pen.rect(left - 28, under, 9, 1)
            pen.text_style(kit.SANS, 17, font_weight=500, font_variant_numeric="tabular-nums")
            pen.text_align("right")
            pen.text(value, left - 36, (over + under) / 2 + 6)
            pen.text_style(kit.SANS, 11, font_weight=400)
            pen.text_align("left")
            pen.text(name, 14, (over + under) / 2 + 5)

        # From line to line: what the type reaches, and between its reach and that of the next line all that was made.
        edge = top
        for depth, name, color in parts:
            measured(edge, edge + depth * size, f"{depth:.1f}", name, color)
            edge += depth * size

    parts = [(above, "height − drop" if above > ASCENT else "ascent", INK), (DESCENT, "descent", INK), (opened, "room made", RED),
             (ASCENT, "ascent", INK), (DESCENT, "descent", INK), (opened, "room made", RED)]
    return kit.well(draw, height=370)


def by_drop(least=-8, most=22):
    """How deep a line is for every drop of the smaller and the taller box, with the three paragraphs on their lines."""
    small, tall = BOXES[0][2][1], BOXES[-1][2][1]

    def draw(pen):
        right, foot, low, high = pen.width - 34, pen.height - 24, LINE.height - 1.5, tall - least + 4

        def at(drop, depth):
            return (drop - least) / (most - least) * right, foot - (depth - low) / (high - low) * (foot - 6)

        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        pen.no_stroke()
        for depth, words in ((LINE.height, f"{LINE.height:.1f}"), (tall, f"{tall}"), (tall - least, f"{tall - least}")):
            y = at(0, depth)[1]
            pen.fill(kit.PALETTE.rule)
            pen.rect(0, y, right, 1)
            pen.fill(GREY)
            pen.text_align("right")
            pen.text(words, pen.width, y + 4)
        pen.fill(INK)
        pen.rect(0, foot, right, 1.5)
        pen.text_align("center")
        for drop in range(least, most + 1, 2):
            named = drop % 4 == 0
            pen.fill(INK)
            pen.rect(at(drop, 0)[0], foot, 1, 7 if named else 4)
            pen.fill(GREY)
            if named:
                pen.text(f"{drop}".replace("-", "−"), max(6, at(drop, 0)[0]), foot + 19)
        pen.fill(INK)
        pen.text_align("right")
        pen.text("drop", pen.width, foot + 19)
        pen.no_fill()
        for height, color, wide in ((small, INK, 2), (tall, RED, 3)):
            pen.stroke(color)
            pen.stroke_width(wide)
            pen.polygon([at(step / 4, sum(reach(height, step / 4))) for step in range(4 * least, 4 * most + 1)],
                        closed=False)
        pen.no_stroke()
        for index, (_, _, (_, height, drop)) in enumerate(BOXES, 1):
            x, y = at(drop, sum(reach(height, drop)))
            pen.fill(RED if height == tall else INK)
            pen.rect(x - 8, y - 8, 16, 16)
            pen.fill(PAPER)
            pen.text_style(font_weight=700)
            pen.text_align("center")
            pen.text(f"{index}", x, y + 4)

    return canvas(draw, height=162)


def sums(paragraph, longest):
    """A paragraph's depth as a bar, on the scale of the ``longest``: what its type asks in ink, and the room made in red."""
    asked = LINE.height * len(paragraph.baselines)

    def draw(pen):
        unit = pen.width / longest
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(0, 0, asked * unit, 9)
        pen.fill(RED)
        pen.rect(asked * unit, 0, (paragraph.depth - asked) * unit, 9)

    return canvas(draw, width="100%", height=9)


def counted(paragraph):
    """What the room of a paragraph is made of: how many strips of it, and how deep each is."""
    strips = Counter(f"{depth:.1f}" for depth in paragraph.added if depth > 0)
    return " + ".join(f"{count} × {depth}" for depth, count in strips.items()) or "none"


def added(index, label, paragraph, longest):
    """The row of a paragraph: its lines at the depth of their type, the room made among them, and what that comes to."""
    lines, asked = len(paragraph.baselines), len(paragraph.baselines) * LINE.height
    return (row(text(f"{index}", classes="index"), text(label), gap=10), f"{lines} × {LINE.height:.1f}", f"{asked:.1f}",
            counted(paragraph), f"{paragraph.depth - asked:.1f}", f"{paragraph.depth:.1f}", sums(paragraph, longest))


def cases(heading, note, code, given, paragraphs, call, first):
    deepest = max(paragraph.depth for paragraph in paragraphs)
    return kit.section(heading, kit.comparison(
        kit.figure(kit.figure(kit.well(specimen(paragraph), place="start", padding=14, height=round(deepest) + 28),
                              index=f"{index}", label=label),
                   row(text(call(*values), classes="code"), kit.numeral(f"{paragraph.depth:.1f}", "px deep", minor=True, font_size=26),
                       justify_content="space-between", align_items="baseline", height=28), caption=caption)
        for index, ((label, caption, values), paragraph) in enumerate(zip(given, paragraphs), first)), note=note, code=code)


@sketch(size=(1200, 1400), capture_at=0.05)
class RichSlotReserve:
    def setup(self):
        boxed, banded = [slotted(*values) for *_, values in BOXES], [reserved(*values) for *_, values in BANDS]
        deep = sum(reach(*BOXES[-1][2][1:]))
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("A box taller than the type", enlarged(boxed[-1]),
                            note=f"Two lines of paragraph 3, {TIMES} times as large. The second holds no box, and opens as far."),
                kit.section("What it adds to every line", kit.numeral(
                    f"{deep - LINE.height:.1f}", "px",
                    caption=f"over the {LINE.height:.1f} px its type asks. Below, how deep a line is for each drop of the box: "
                            f"{BOXES[0][2][1]} px high in black, {BOXES[-1][2][1]} in red."),
                            by_drop(), code="deep - LINE.height", gap=14),
                spans=(8, 4)),
            cases("A box in the line",
                  "Beside each line, how deep it is, in red where the box opened it; under them, what they come to.",
                  "layout(PLACE, line_height=…, inline_boxes=[InlineBox(…, 0)])", BOXES, boxed,
                  "slotted({}, {}, drop={})".format, 1),
            cases("Room beside every line", "Beside each line, how deep its type is, and in red the room.",
                  "layout(RESERVE, line_margin=(before, after))",
                  BANDS, banded, "line_margin=({}, {})".format, 4),
            kit.section("What each paragraph comes to", kit.table(
                [added(index, label, paragraph, max(each.depth for each in boxed + banded))
                 for index, ((label, *_), paragraph) in enumerate(zip(BOXES + BANDS, boxed + banded), 1)],
                heads=("paragraph", "lines", "type, px", "strips", "room, px", "depth, px", ""), marked=2,
                grid_template_columns="minmax(0px, 1fr) 90px 64px 116px 64px 74px 534px"),
                note="Its type in black, and in red the room made in it."),
            title="Room in running text",
            subtitle="A box may stand in a line, and a band beside every line. Pale red is the room the text was set with.",
            footer="The depth of a paragraph is read from it once it is laid out",
        ))

    def draw(self):
        return self.tree
