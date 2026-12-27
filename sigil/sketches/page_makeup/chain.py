"""Where each column begins: the head of every column, for every place of the whale, and a story whose first frame is drawn in and let out."""

from functools import cache
from itertools import pairwise
from operator import eq

from page_makeup import whale
from page_makeup.passages import count_to, paragraphs, spelled, word_at
from page_makeup.spread import FACE, FURTHEST, GREY, GROUND, INK, RED, ROSE, SET, counted, words
from sigil import Frame, Graphics, kit, route, use_frame
from sigil.elements import Element, Tree, box, canvas, rule, text
from sigil.motion import sine
from sigil.signals import computed, signal

ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth")
PLACES = range(FURTHEST + 1)

NARROWEST, WIDEST, DRAWN = 210, 320, 16          # what the measure of the small chain goes between, and in how many seconds it is back
LEADING, GUTTER, FIRST, REST = 16, 20, 10, 11    # and how many lines its first frame and its two columns have
STORY = paragraphs("tail", 4)

STYLESHEET = [
    rule(".chain", font_family=FACE, font_size=12.5, line_height=f"{LEADING}px", lang="en-US", text_align="justify",
         hanging_marks={",.;": (0, 0.6), "-": (0, 0.5)}, justification_limits=dict(word_spacing=(0.75, 1.4), letter_spacing=(-0.01, 0.03))),
]


def heads(place, seen) -> Element:
    """The word every column begins with, for each place of the whale, and every stretch of the page in the order it is read."""
    whole = words(SET)
    begins = {place: [count_to(whole, column.start) for column in counted(SET, place)[:6]] for place in PLACES}
    series = {ORDINALS[column]: {at: begins[at][column] for at in PLACES} for column in range(1, 6)}
    total, at_first = len(whole.split()), [column.start for column in counted(SET)[:6]]

    def rows():
        starts = seen().starts or at_first
        return [(ORDINALS[column], spelled(whole[start:].split(maxsplit=1)[0]), f"{count_to(whole, start)}") for column, start in enumerate(starts)]

    def marks():
        found, before = [], None
        for column, share, near in seen().stretches:
            found.append((RED if column != before else ROSE if near else INK if column % 2 == 0 else GREY, min(share, 1)))
            before = column
        return found or [(INK, 1)]
    return kit.section(
        "Where each column begins",
        kit.columns(
            kit.figure(kit.chart(series, at=place, curve="step-after", marked="fifth", x=(0, FURTHEST), height=250, y_ticks=5,
                                 x_ticks={0: "0", 24: "24", 48: "48", 72: "72", FURTHEST: f"{FURTHEST} px"}),
                       caption="The number of the word each column begins with, for every px the whale is drawn to the left of where it rests. It lies over the fourth and the "
                               "fifth, so the first four never begin elsewhere, and the fifth and the sixth take up the story wherever they are left it."),
            kit.table(computed(rows), heads=("column", "begins with", "word"), left=[1], marked=4, grid_template_columns="56px minmax(0, 1fr) auto"), spans=(8, 4)),
        kit.figure(kit.strip(computed(marks), height=64),
                   caption="Every stretch of type on the spread in the order it is read, as high as it is wide. In red, the first of each column, and in rose those beside the whale. "
                           "The other low ones end a paragraph, or stand beside the initial."),
        index=2, note=f"A story of {total} words runs one way, so nobody chooses the first word of a column",
        code="STORY[column.text.lines[0].start:]")


def rooms(measure: float) -> list[Element]:
    """A room with the flukes in it, and two columns that go on from it, all to one measure."""
    (outline, cuts), wide, high = flukes(86)

    def cut(pen: Graphics):
        pen.no_stroke()
        pen.fill(GROUND)
        pen.path(cuts)
    column = computed(lambda: (measure() - GUTTER) / 2) if callable(measure) else (measure - GUTTER) / 2
    left = computed(lambda: measure() * 0.56 - wide / 2) if callable(measure) else measure * 0.56 - wide / 2
    tail = box(canvas(cut, position="absolute", inset=0), position="absolute", left=left, top=34, width=wide, height=high, background=INK, border_shape=lambda w, h: outline,
               wrap_flow="both", shape_outside="border-box", shape_margin=8)
    first = text(STORY, key="first", classes="chain", flow_into="tail", flow_from="tail", width=measure, height=FIRST * LEADING, text_indent="12px each-line")
    after = [text(key=name, classes="chain", flow_from="tail", width=column, height=REST * LEADING) for name in ("second", "third")]
    return [box(tail, first, position="relative", width=measure), box(*after, display="flex", flex_direction="row", gap=GUTTER)]


@cache
def flukes(width: float):
    outline, cuts = whale.tail()
    white = type(outline)()
    for part in cuts:
        white.extend(part)
    (outline, white), wide, high = whale.set_down((outline, white), width * 5)
    return (outline, white), wide, high


@cache
def joins(measure: int) -> tuple[int, int]:
    """The number of the word that the second and the third frame begin with at a measure."""
    tree = Tree(400, 600, stylesheet=STYLESHEET)
    tree.render(box(*rooms(measure), gap=14, width=measure))
    tree.lay_out()
    return tuple(count_to(STORY, tree.find(key).text.lines[0].start) for key in ("second", "third"))


def measures(time) -> Element:
    """A story through three frames of one measure while that is drawn in and let out, with the thread between them and what came of it."""
    measure = computed(lambda: round(sine(time(), NARROWEST, WIDEST, period=DRAWN)))
    room, columns = rooms(measure)
    parts = [room.children[1], *columns.children]
    ends, found = signal([], equals=eq), signal([(1, "", 0)] * 3, equals=eq)

    @use_frame
    def follow(_: Frame):
        seams = []
        for before, after in pairwise(parts):
            last, start = before.text.lines[-1], after.text.lines[0].start
            end = last.start + len(STORY[last.start:last.end].rstrip())
            word, ahead = STORY.rfind(" ", 0, end) + 1, start + len(STORY[start:].split(maxsplit=1)[0])
            seams.append([[(*field.to_local(spot.x, spot.y), spot.width, spot.height) for spot in part.text_rects(first, past)]
                          for part, first, past in ((before, max(word, last.start), end), (after, start, ahead))])
        ends.set(seams)
        found.set([(count_to(STORY, part.text.lines[0].start), word_at(STORY, part.text.lines[0].start), len({round(line.top) for line in part.text.lines})) for part in parts])

    def under(pen: Graphics):
        pen.no_stroke()
        pen.fill(ROSE)
        for pair in ends():
            for spots in pair:
                for x, y, wide, high in spots:
                    pen.rect(x - 1, y, wide + 2, high)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.25)
        for leaves, enters in ends():
            if leaves and enters:
                (x, y, wide, high), (to, top, _, low) = leaves[-1], enters[0]
                foot = y + high + 7
                pen.path(route.through([(x + wide + 2, y + high / 2), (x + wide + 8, y + high / 2), (x + wide + 8, foot), (to - 10, foot),
                                        (to - 10, top + low / 2), (to - 2, top + low / 2)], corner_radius=4))
    field = box(canvas(under, position="absolute", inset=0), room, columns, position="relative", gap=14)
    every = {measure: joins(measure) for measure in range(NARROWEST, WIDEST + 1, 2)}
    return kit.section(
        "One story, one measure, three frames",
        kit.columns(
            kit.figure(kit.well(field, height=(FIRST + REST) * LEADING + 14 + 32, place="start center", padding=16),
                       code="text(STORY, flow_into=\"tail\", flow_from=\"tail\"), text(flow_from=\"tail\"), text(flow_from=\"tail\")",
                       caption="The room with the flukes in it and the columns under it are as wide as each other. Only the measure is changed."),
            kit.figure(kit.chart({"second": {at: both[0] for at, both in every.items()}, "third": {at: both[1] for at, both in every.items()}},
                                 at=measure, curve="step-after", marked="second", height=300, x=(NARROWEST, WIDEST),
                                 x_ticks={NARROWEST: f"{NARROWEST}", 240: "240", 280: "280", WIDEST: f"{WIDEST} px"}),
                       caption="The word each of the two columns begins with, for every other px of the measure. It goes on in jumps, since "
                               "a line that is let out takes a whole word more or none."),
            kit.table(computed(lambda: [(ORDINALS[at], word, f"{number}", lines) for at, (number, word, lines) in enumerate(found())]),
                      heads=("frame", "begins with", "word", "lines"), left=[1], marked=1, grid_template_columns="56px minmax(0, 1fr) auto auto"), spans=(4, 5, 3)),
        minor=True, note=computed(lambda: f"{measure()} px now"))
