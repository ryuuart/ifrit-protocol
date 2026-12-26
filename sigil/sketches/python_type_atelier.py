"""A typography atelier: what a run of words can carry, a story through two frames, and a line that is no straight one.

One sentence is set three times: one span of it speaks in italic, an object
stands in the line, and a range is given weight and a colour behind it. Under
every word is its width as it was set, so what one word takes is seen to move
all that come after.

Below, one story runs through two frames of one measure, and a run of italic
follows one cubic. The measure is drawn in and let out again, and at every
width the frames are as shallow as the story allows. The red thread leads from
where the first is full to the word the second begins with, which nobody
chose. Last is what came of it: that word by its number, for this measure and
for every other, and how far each letter on the curve is turned.

EDIT THESE FIRST
  PASSAGE, NAMED: the sentence, and the word in it that is spoken of.
  VOICE, STRESS, SIDE: what the span and the range are set in, and how large the object is.
  STORY, NARROWEST, WIDEST: the story, and what its measure goes between.
  CURVE, WORDS: the four points of the cubic, and what follows it.
  PERIOD: how many seconds the measure takes to be drawn in and let out.
"""

from functools import cache
from math import degrees
from operator import eq

from sigil import Frame, Graphics, Path, kit, on_mount, route, sketch, use_frame, use_time
from sigil.elements import box, canvas, row, rule, span, text
from sigil.motion import sine
from sigil.plot import dots, label
from sigil.signals import computed, signal
from sigil.text import InlineBox, hyphenate, layout

INK, RED, ROSE, GREY, HAIR, PAPER = (getattr(kit.PALETTE, name) for name in
                                     ("figure", "warm", "rose", "ash", "rule", "background"))
FACE = "'Hoefler Text', Baskerville, serif"
PERIOD = 16

PASSAGE, NAMED = "A small signal travels through the room.", "signal"
RUN = PASSAGE.index(NAMED), PASSAGE.index(NAMED) + len(NAMED)
NEXT = PASSAGE[RUN[1]:].split()[0]
WITH_OBJECT = PASSAGE.replace(NAMED, f"{NAMED} \ufffc")
VOICE = dict(font_style="italic", color=RED)
STRESS = dict(font_weight=700, color=RED, background=ROSE)
SIDE, DROP = 24, 4
TYPE = dict(font_family=FACE, font_size=33, line_height="66px", width=334)

STORY = hyphenate(
    "A sentence is more than a string of letters. It is a small journey: the eye finds a beginning, gathers a rhythm, "
    "and follows a thought across a measure. An object can join that journey without becoming a second layout. A change "
    "of voice can carry emphasis without splitting the passage into boxes.\n"
    "When this frame runs out of room, the next takes up the same story. No one chooses the last word of the first "
    "column. The native breaker finds it from the type, the measure, and the space that remains.")
NARROWEST, WIDEST, LEADING, MARGIN, GUTTER, FRAME = 240, 304, 26, 14, 40, 304
LENGTHS = [len(word) for word in STORY.replace("\u00ad", "").split()]

CURVE = "M 22 186 C 92 35, 245 266, 336 90"
WORDS = "Follow the line."
BASELINE = Path.from_svg(CURVE)

STYLESHEET = [
    kit.STYLESHEET,
    rule(".ring", background=RED, border_radius=SIDE / 2),
    rule(".eye", position="absolute", inset=7, background=PAPER, border_radius=SIDE / 2 - 7),
    rule(".sheet", background=PAPER, padding=MARGIN),
    # The room between the letters and the letters themselves give a little too, so that a narrow line has no holes in it.
    rule(".story", font_family=FACE, font_size=18, line_height=f"{LEADING}px", text_align="justify", lang="en-US",
         orphans=2, widows=2, hanging_marks={",.": (0, 0.7), "-": (0, 0.5)}, initial_letter_wrap="first",
         justification_limits=dict(word_spacing=(0.8, 1.3), letter_spacing=(-0.01, 0.03), horizontal_scale=(0.98, 1.02))),
]


def specimen(setting):
    """The passage on its baselines, as wide as it was set, with the width of every word under it."""
    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(HAIR)
        for line in setting.lines:
            pen.rect(0, line.baseline, pen.width, 1)
        pen.fill(INK)
        pen.text(setting, 0, setting.baseline)
        pen.text_style(kit.SANS, 10, font_variant_numeric="tabular-nums")
        pen.text_align("center")
        spoken = {glyph.word for glyph in setting.glyphs if RUN[0] <= glyph.character < RUN[1]}
        for word in setting.words:
            letters = [glyph for glyph in word if setting.text[glyph.character] not in " \ufffc"]
            if letters:
                measured(pen, letters[0].x, letters[-1].x + letters[-1].advance, setting.lines[letters[0].line].baseline,
                         letters[0].word in spoken and not setting.inline_boxes)
        for placed in setting.inline_boxes:
            measured(pen, placed.x, placed.x + placed.width, setting.lines[placed.line].baseline, True)

    # The layout keeps the room and says where it is; what stands there is an element that the stylesheet dresses.
    marks = [box(box(classes="eye"), classes="ring", position="absolute", left=placed.x, top=placed.y, width=placed.width, height=placed.height)
             for placed in setting.inline_boxes]
    return box(canvas(draw, position="absolute", inset=0), *marks, position="relative", width=TYPE["width"], height=132)


def measured(pen, left, right, baseline, spoken):
    """A width marked under the line, in the accent where it is what is spoken of."""
    pen.fill(RED if spoken else GREY)
    pen.rect(left, baseline + 15, right - left, 2 if spoken else 1)
    pen.text(f"{right - left:.1f}", (left + right) / 2, baseline + 29)


def follows(setting):
    """How far into its line the word after the named one begins."""
    return next(glyph.x for glyph in setting.glyphs if setting.text[glyph.character:].startswith(NEXT))


def runs():
    """The passage three times: a run in its own voice, an object in the line, and a range picked out."""
    plain, voiced, stressed = (layout(PASSAGE, spans=[(*RUN, style)], **TYPE) for style in ({}, VOICE, STRESS))
    held = layout(WITH_OBJECT, inline_boxes=[InlineBox(SIDE, SIDE, vertical_align=-DROP)], **TYPE)

    def carried(name, setting, code, caption):
        return kit.figure(
            kit.figure(kit.well(specimen(setting), height=166), label=name),
            row(text(code, classes="code"), kit.numeral(f"{follows(setting):.1f}", "px", minor=True, font_size=26),
                justify_content="space-between", align_items="baseline", height=28),
            caption=caption)

    return kit.section("What a run can carry", kit.comparison(
        carried("A run in its own voice", voiced, f'({RUN[0]}, {RUN[1]}, {{"font_style": "italic"}})',
                "One span speaks in italic, and what follows it moves up."),
        carried("An object in the line", held, f"InlineBox({SIDE}, {SIDE}, vertical_align=-{DROP})",
                "The object reserves space and travels with the words."),
        carried("A range picked out", stressed, f'({RUN[0]}, {RUN[1]}, {{"font_weight": 700, …}})',
                "A span lays weight and a highlight over its range."),
    ), index=1, note=f"Under each word is its width. The large number is where “{NEXT}” begins, "
                     f"{follows(plain):.1f} px where nothing is changed.",
        code="layout(PASSAGE, spans=[…])")


def heading(distance):
    """How steeply the curve climbs at a distance along it, in degrees."""
    return -degrees(BASELINE.point_at_length(distance)[2])


def journeys(time):
    """The story in its two frames with the thread between them, the run on its curve, and what came of both."""
    def opening(**said):
        return text(span(STORY[0], initial_letter=3, letter_spacing=4), STORY[1:], classes="story", paragraph_spacing=LEADING / 2, **said)

    first, second = opening(flow_into="story", flow_from="story"), text(flow_from="story", classes="story")
    # Frames that a story flows through are filled one after the other. Columns of one text are brought to one
    # height, so how deep two frames of a measure must be is asked of the story in two columns, which nobody sees.
    balanced = opening(column_count=2, column_gap=GUTTER, position="absolute", opacity=0)
    measure, join, seams, counted = signal(WIDEST), signal(1), signal([], equals=eq), signal((0, 0))
    found = signal([(NARROWEST, 1), (WIDEST, 1)])

    @cache
    def depth(width):
        return balanced.measure(2 * width + GUTTER)[1]

    def begins():
        """The first character of the second frame, and the number of the word it is in."""
        start = second.text.lines[0].start
        return start, len(STORY[:start + 1].split())

    def share(width):
        first.width = second.width = width
        first.height = second.height = depth(width)

    @on_mount
    def every_measure():
        joins = []
        for width in range(NARROWEST, WIDEST + 1):
            share(width)
            joins.append((width, begins()[1]))
        found.set(joins)

    @use_frame
    def go_on(frame: Frame):
        width = round(sine(frame.time, NARROWEST, WIDEST, period=PERIOD))
        share(width)
        start, word = begins()
        measure.set(width), join.set(word), counted.set((len(first.text.lines), len(second.text.lines)))
        last, end = first.text.lines[-1], start + len(STORY[start:].split()[0])
        full = last.start + len(STORY[last.start:last.end].rstrip())
        seams.set([field.to_local(spot.x, spot.y) + (spot.width, spot.height)
                   for spot in first.text_rects(STORY.rfind(" ", 0, full) + 1, full) + second.text_rects(start, end)])

    def thread(pen: Graphics):
        if len(seams()) < 2:
            return
        pen.no_stroke()
        pen.fill(ROSE)
        for seam in seams():
            pen.rect(*seam)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.5)
        (left, top, wide, high), (into, under, _, low) = seams()[0], seams()[-1]
        across = into - 2 * MARGIN - 10
        pen.path(route.through([(left + wide, top + high / 2), (across, top + high / 2), (across, under + low / 2),
                                (into, under + low / 2)], corner_radius=10))

    def framed(name, part, code, caption):
        return kit.figure(kit.well(box(part, classes="sheet"), height=FRAME, place="start", padding=MARGIN), label=name, code=code, caption=caption)

    line, place, letters = baseline(time)
    field = box(
        kit.comparison(
            framed("A story begins", first, 'text(STORY, flow_into="story", …)', "The initial letter belongs to the story’s first paragraph."),
            framed("And continues here", second, 'text(flow_from="story")', "Both frames share one story; the breaker chooses their join."),
            kit.figure(kit.well(line, height=FRAME, padding=0), label="A different baseline", code="pen.text_on_path(WORDS, BASELINE, …)",
                       caption="The words follow one contour, each letter by its own width.")),
        balanced, canvas(thread, position="absolute", inset=0, mix_blend_mode="multiply"), position="relative")

    def turned():
        middles = {place() + glyph.x + glyph.advance / 2: WORDS[glyph.character] for glyph in letters}
        # A name stands off its dot to the side the line falls away from, the further the steeper it falls.
        return [dots({at: heading(at) for at in middles}, radius=3, fill=RED),
                *(label(letter, at, heading(at), offset=(12 * (heading(at) - heading(at + 1)), -9), font_family=FACE,
                        font_size=14, font_style="italic") for at, letter in middles.items())]

    marks = computed(lambda: [(RED if word == join() else INK if word < join() else kit.PALETTE.sky, length / max(LENGTHS))
                              for word, length in enumerate(LENGTHS, 1)])
    return (
        kit.section("The same engine, two kinds of journey", field, index=2,
                    note=computed(lambda: f"18 on {LEADING} px, justified and hyphenated, to a measure of {measure()} px.")),
        kit.columns(
            kit.section("Where the story changes frame",
                        kit.columns(
                            kit.numeral(join, caption=f"Of {len(LENGTHS)} words, the one the second frame begins in.",
                                        aside=kit.table(computed(lambda: list(zip(("first", "second"), counted()))), heads=("frame", "lines"))),
                            kit.figure(kit.chart(found, at=measure, marked=True, curve="step-after", height=150),
                                       caption="That word, for every measure in px. It steps back where both frames can be shallower.")),
                        kit.strip(marks, height=54), note="Below, every word of it by its length."),
            kit.section("How each letter is turned", kit.figure(
                kit.chart([(at, heading(at)) for at in range(0, int(BASELINE.length()), 4)], computed(turned), height=226),
                caption="How many degrees the curve climbs, along its length in px. Each letter has that turn.")),
            spans=(8, 4)))


def baseline(time):
    """A run on the cubic, drawn; how far along it the run begins, in time; and its letters."""
    setting = layout(WORDS, font_family=FACE, font_size=26, font_style="italic", font_variant_ligatures="none")
    # The run stands at the middle when the measure is at its widest, and is as far to either side of it before and after.
    start = computed(lambda: (BASELINE.length() - setting.width) * sine(time(), 0.14, 0.86, period=PERIOD / 2))

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(GREY)
        pen.path(BASELINE)
        pen.no_stroke()
        pen.fill(RED)
        pen.text_on_path(setting, BASELINE, start())
        pen.text_style(kit.SANS, 12)
        pen.fill(INK)
        pen.text("PATH", MARGIN + 6, FRAME - 22)
        pen.fill(GREY)
        pen.text("one cubic, exact tangent", MARGIN + 52, FRAME - 22)

    return canvas(draw, width=360, height=FRAME), start, [glyph for glyph in setting.glyphs if not WORDS[glyph.character].isspace()]


@sketch(size=(1200, 1240), capture_at=4)
def python_type_atelier():
    time = use_time()
    return kit.stage(
        runs(), *journeys(time),
        title="Words, objects, and a place to go", subtitle="A typography atelier: spans, paragraph rules and geometry.",
        footer="Edit the words, the type or the measures.", stylesheet=STYLESHEET)
