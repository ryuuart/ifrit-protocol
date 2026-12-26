"""A typography atelier: what a run of words can carry, a story through two frames, and a line that is no straight one.

One sentence is set three times. In the first a named run speaks in italic,
in the second an object stands in the line and swells, and in the third a
range is given weight and a colour behind it. Under every word is its width
as it was set, so what one word takes is seen to move all that come after.

Below, one story runs through two frames that share a width and trade it.
Both are as shallow as the story allows, and the red thread leads from where
the first is full to the word the second begins with, which nobody chose:
the number of that word is the large figure, and the chart has it for every
width of the first frame. Last, a run slides along one cubic, each letter
turned to the way the curve heads under its middle.

EDIT THESE FIRST
  PASSAGE, NAMED: the sentence, and the word in it that is spoken of.
  VOICE, STRESS: what the named run and the found range are set in.
  STORY, SHARED, NARROWEST: the story, the width its two frames share and the least the first is given of it.
  CURVE, WORDS: the four points of the cubic, and what runs along it.
  PERIOD: how many seconds the frames take to trade their widths and trade them back.
"""

from math import cos, degrees, sin, tau
from operator import eq

from sigil import Frame, Graphics, Path, kit, on_mount, route, sketch, use_frame, use_time
from sigil.elements import box, canvas, row, rule, span, text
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
DROP = 4
TYPE = dict(font_family=FACE, font_size=33, line_height="66px", width=334)

STORY = hyphenate(
    "A sentence is more than a string of letters. It is a small journey: the eye finds a beginning, gathers a rhythm, "
    "and follows a thought across a measure. An object can join that journey without becoming a second layout. A change "
    "of voice can carry emphasis without splitting the passage into boxes.\n"
    "When this frame runs out of room, the next takes up the same story. No one chooses the last word of the first "
    "column. The native breaker finds it from the type, the measure, and the space that remains.")
SHARED, NARROWEST, LEADING, GUTTER, MARGIN = 604, 216, 26, 52, 14
LENGTHS = [len(word) for word in STORY.replace("\u00ad", "").split()]

CURVE = "M 26 236 C 176 20, 470 286, 712 66"
WORDS, LARGE = "Follow the line.", 72
BASELINE = Path.from_svg(CURVE)

STYLESHEET = [
    kit.STYLESHEET,
    rule(".sheet", background=PAPER, padding=(MARGIN, MARGIN, 10, MARGIN), flex_shrink=0),
    rule(".story", font_family=FACE, font_size=18, line_height=f"{LEADING}px", text_align="justify", lang="en-US",
         hanging_marks={",.": (0, 0.7), "-": (0, 0.5)}, initial_letter_wrap="first"),
]


def swing(time, period=PERIOD):
    """From -1 to 1 and back in a period."""
    return sin(time * tau / period)


def specimen(setting):
    """The passage on its baselines, as wide as it was set, with the width of every word under it."""
    def draw(pen: Graphics):
        set_as = setting()
        pen.no_stroke()
        pen.fill(HAIR)
        for line in set_as.lines:
            pen.rect(0, line.baseline, pen.width, 1)
        pen.fill(INK)
        pen.text(set_as, 0, set_as.baseline)
        pen.text_style(kit.SANS, 10, font_variant_numeric="tabular-nums")
        pen.text_align("center")
        spoken = {glyph.word for glyph in set_as.glyphs if RUN[0] <= glyph.character < RUN[1]}
        for word in set_as.words:
            letters = [glyph for glyph in word if set_as.text[glyph.character] not in " \ufffc"]
            if letters:
                measured(pen, letters[0].x, letters[-1].x + letters[-1].advance, set_as.lines[letters[0].line].baseline,
                         letters[0].word in spoken and not set_as.inline_boxes)
        for placed in set_as.inline_boxes:
            middle = placed.x + placed.width / 2, placed.y + placed.height / 2
            measured(pen, placed.x, placed.x + placed.width, set_as.lines[placed.line].baseline, True)
            pen.circle(*middle, placed.width / 2)
            pen.fill(PAPER)
            pen.circle(*middle, placed.width / 5)

    return canvas(draw, width=TYPE["width"], height=132)


def measured(pen, left, right, baseline, spoken):
    """A width marked under the line, in the accent where it is what is spoken of."""
    pen.fill(RED if spoken else GREY)
    pen.rect(left, baseline + 15, right - left, 2 if spoken else 1)
    pen.text(f"{right - left:.1f}", (left + right) / 2, baseline + 29)


def follows(setting):
    """How far into its line the word after the named one begins."""
    return next(glyph.x for glyph in setting.glyphs if setting.text[glyph.character:].startswith(NEXT))


def carried(index, name, setting, code, caption):
    begins = kit.numeral(computed(lambda: f"{follows(setting()):.1f}"), "px", minor=True, font_size=26)
    return kit.figure(
        kit.figure(kit.well(specimen(setting), height=166), index=index, label=name),
        row(text(code, classes="code"), begins, justify_content="space-between", align_items="baseline", height=28),
        caption=caption)


def runs(time):
    """The passage three times: a run in its own voice, an object in the line, and a range picked out."""
    size = computed(lambda: 24 + 12 * swing(time(), PERIOD / 2))
    plain, voiced, stressed = (layout(PASSAGE, spans=[(*RUN, style)], **TYPE) for style in ({}, VOICE, STRESS))
    held = computed(lambda: layout(WITH_OBJECT, inline_boxes=[InlineBox(size(), size(), vertical_align=-DROP)], **TYPE))
    return kit.section("What a run can carry", kit.comparison(
        carried(1, "A run in its own voice", lambda: voiced, 'font_style="italic"', "One named run; what follows it moves up."),
        carried(2, "An object in the line", held, computed(lambda: f"InlineBox({size():.0f}, {size():.0f})"),
                f"It reserves space and travels with the words, {DROP} px below the baseline."),
        carried(3, "A range picked out", lambda: stressed, "font_weight=700, background=…",
                "Weight and a highlight over a range of the letters."),
    ), note=f"Under each word is its width. The large number is where “{NEXT}” begins, "
            f"{follows(plain):.1f} px where nothing is changed.",
        code=f"layout(PASSAGE, spans=[({RUN[0]}, {RUN[1]}, …)])")


def heading(distance):
    """How steeply the curve climbs at a distance along it, in degrees."""
    return -degrees(BASELINE.point_at_length(distance)[2])


def journeys():
    """The story in its two frames, the thread between them, and at which word it changes frame for every width."""
    first = text(span(STORY[0], initial_letter=3, letter_spacing=5), STORY[1:], classes="story",
                 flow_into="story", flow_from="story", paragraph_spacing=LEADING / 2)
    second = text(flow_from="story", classes="story")
    join, seams, widths, counted = signal(1), signal([], equals=eq), signal((0, 0)), signal((0, 0))
    found = signal([(NARROWEST, 1), (SHARED - NARROWEST, 1)])

    def share(width):
        """Give the first frame this width and the second the rest, both no deeper than the story needs, and find the join."""
        first.width, second.width = width, SHARED - width
        for depth in range(6 * LEADING, 14 * LEADING, LEADING // 2):
            first.height = second.height = depth
            if second.text.overflow_start is None:
                break
        start = second.text.lines[0].start
        return start, len(STORY[:start].split()) + STORY[start - 1].isspace()

    @on_mount
    def sweep():
        stood = first.width
        found.set([(width, share(width)[1]) for width in range(NARROWEST, SHARED - NARROWEST + 1)])
        share(stood)

    @use_frame
    def trade(frame: Frame):
        width = round(SHARED / 2 + (SHARED / 2 - NARROWEST) * swing(frame.time))
        start, word = share(width)
        join.set(word)
        widths.set((width, SHARED - width))
        counted.set((len(first.text.lines), len(second.text.lines)))
        end = start + len(STORY[start:].split()[0])
        last = first.text.lines[-1]
        begins = last.start + STORY[last.start:last.end].rstrip().rfind(" ") + 1
        seams.set([field.to_local(spot.x, spot.y) + (spot.width, spot.height)
                   for spot in first.text_rects(begins, len(STORY[:last.end].rstrip())) + second.text_rects(start, end)])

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
        (left, top, wide, high), (into, under, _, low), across = seams()[0], seams()[-1], widths()[0] + 2 * MARGIN + GUTTER / 2
        pen.path(route.through([(left + wide, top + high / 2), (across, top + high / 2), (across, under + low / 2),
                                (into, under + low / 2)], corner_radius=10))

    field = box(row(box(first, classes="sheet"), box(second, classes="sheet"), gap=GUTTER),
                canvas(thread, position="absolute", inset=0, mix_blend_mode="multiply"), position="relative")
    marks = computed(lambda: [(RED if word == join() else INK if word < join() else kit.PALETTE.sky, length / max(LENGTHS))
                              for word, length in enumerate(LENGTHS, 1)])
    sides = computed(lambda: list(zip(("first", "second"), widths(), counted())))
    return kit.columns(
        kit.section("One story, two frames", kit.well(field, height=276, place="start", padding=14), kit.strip(marks, height=58),
                    note="The breaker chooses where they join. Below, every word by its length.", code='flow_from="story"'),
        kit.section("Where it changes frame",
                    kit.numeral(join, caption=f"Of {len(LENGTHS)} words, the one the second frame begins in.",
                                aside=kit.table(sides, heads=("frame", "px wide", "lines"))),
                    kit.figure(kit.chart(found, at=computed(lambda: widths()[0]), marked=True, curve="step-after", height=140),
                               caption="That word, for every width of the first frame in px. "
                                       "It steps back where both frames can be shallower.")),
        spans=(8, 4))


def baseline(time):
    """A run on the cubic with what the curve is drawn by, and the way it heads under each letter."""
    setting = layout(WORDS, font_family=FACE, font_size=LARGE, font_style="italic", font_variant_ligatures="none")
    length = BASELINE.length()
    (_, begins), (_, bends) = BASELINE.segments()
    points = [begins, bends[:2], bends[2:4], bends[4:]]
    start = computed(lambda: (length - setting.width) * (0.5 + 0.42 * swing(time(), PERIOD * 0.75)))
    letters = [glyph for glyph in setting.glyphs if not WORDS[glyph.character].isspace()]

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(HAIR)
        pen.lines([points[0] + points[1], points[2] + points[3]])
        pen.stroke(GREY)
        pen.path(BASELINE)
        pen.stroke(RED)
        for glyph in letters:
            x, y, angle = BASELINE.point_at_length(start() + glyph.x + glyph.advance / 2)
            pen.line(x, y, x - 14 * sin(angle), y + 14 * cos(angle))
        pen.no_stroke()
        pen.fill(INK)
        pen.text_on_path(setting, BASELINE, start())
        for x, y in points:
            pen.rect(x - 3, y - 3, 6, 6)

    def named():
        middles = {start() + glyph.x + glyph.advance / 2: WORDS[glyph.character] for glyph in letters}
        # A name stands off its dot to the side the line falls away from, the further the steeper it falls.
        return [dots({at: heading(at) for at in middles}, radius=3, fill=RED),
                *(label(letter, at, heading(at), offset=(50 * (heading(at) - heading(at + 1)), -11), font_family=FACE,
                        font_size=15, font_style="italic") for at, letter in middles.items())]

    return kit.columns(
        kit.section("A different baseline", kit.well(draw, height=312),
                    note="The words follow one cubic with their own advances. A tick marks the middle of each.",
                    code="pen.text_on_path(…)"),
        kit.section("How each letter is turned", kit.figure(
            kit.chart([(at, heading(at)) for at in range(0, int(length), 6)], computed(named), height=266),
            caption="How many degrees the curve climbs, along its length in px. Each letter has that turn.")),
        spans=(8, 4))


@sketch(size=(1200, 1270), capture_at=9.2)
def python_type_atelier():
    time = use_time()
    return kit.stage(
        runs(time), journeys(), baseline(time),
        title="Words, objects, and a place to go", subtitle="A typography atelier: named runs, paragraph rules and geometry.",
        footer="Edit the words, the type or the measures.", stylesheet=STYLESHEET)
