"""The spread: a story threaded through six columns of two pages, round a whale that is slowly dragged across them.

``frames`` says where the columns stand for a ``Makeup``, and ``story`` and ``picture`` make the texts and the whale.
The page that is shown, the charts and every remedy are made by those three, so what is counted is what is drawn.
The whale is at rest over the gutter, where no line is left too narrow and the story ends at the foot of the last column.
A place is how many px it has been drawn to the left of that, into the fourth column.
"""

from dataclasses import dataclass
from functools import cache
from itertools import groupby, pairwise
from operator import eq
from typing import NamedTuple

from page_makeup import whale
from page_makeup.passages import BOOKS, HEADLINE, PULLED, ROMAN, end_of_words, paragraphs
from sigil import Frame, Graphics, color, kit, motion, route, use_frame
from sigil.elements import Element, Tree, box, canvas, rule, span, text
from sigil.motion import keyframes
from sigil.signals import computed, signal
from sigil.text import layout

INK, RED, ROSE, GREY, HAIR, GROUND = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "rule", "cell"))
FACE = "'Hoefler Text', Baskerville, Georgia, serif"

PAGE, HIGH = 680, 930                       # each of the two pages
OUTER, INNER, FOOT = 44, 36, 874            # the margins at the edge and at the fold, and where every column ends
MEASURE = PAGE - OUTER - INNER
VOICE = 3                                   # how many words small capitals carry the eye from the initial
SLIVER = 70                                 # a stretch narrower than this holds a word, or two far apart
ROUND = 36.0                                # seconds until the whale is back where it was
FURTHEST = 96                               # px, and there it stands in the middle of the fourth column
DRAG = keyframes([(0, 0), (12, 0), (22, FURTHEST), (25, FURTHEST), (34, 0), (ROUND, 0)], easing="ease-in-out")


@dataclass(frozen=True)
class Makeup:
    """Everything a sub-editor may turn to bring copy to length."""

    size: float = 14
    leading: float = 18
    gutter: float = 24
    standoff: float = 10
    whale: float = 535
    lines: tuple[int, ...] = (22, 22, 8, 45, 45, 38)
    phrase: bool = True
    paragraphs: int = 9
    tracking: float = 0
    hyphens: bool = True


SET = Makeup()


class Room(NamedTuple):
    x: float
    y: float
    width: float
    height: float


def frames(makeup: Makeup) -> list[Room]:
    """Where the six columns stand. How deep one is, is said in the lines of the spread as it is, whatever the lines of the makeup are."""
    each = (MEASURE - 2 * makeup.gutter) / 3
    found = []
    for column, lines in enumerate(makeup.lines):
        page, place = divmod(column, 3)
        left = page * PAGE + (INNER if page else OUTER) + place * (each + makeup.gutter)
        # The third begins level with the two before it and ends over the contents. All the others end on one line.
        head = FOOT - SET.lines[0 if column == 2 else column] * SET.leading
        if column == 5 and not makeup.phrase:
            head, lines = found[4].y, SET.lines[4]
        found.append(Room(left, head, each, lines * SET.leading))
    return found


@cache
def words(makeup: Makeup) -> str:
    # A tab to a stop starts each paragraph in but the first, which text_indent, being said of all of them, would start in too.
    return paragraphs("cetology", makeup.paragraphs, makeup.hyphens).replace("\n", "\n\t")


def story(makeup: Makeup, name: str = "cetology", open_ended: bool = False, **said) -> list[Element]:
    """The columns of a makeup, each a text that shows what the one before had no room for. The last of them may be as deep as it needs."""
    whole, said = words(makeup), {"text_overflow": "ellipsis", **said}
    voiced = end_of_words(whole, VOICE)
    parts = []
    for place, room in enumerate(frames(makeup)):
        stood = dict(key=place, position="absolute", left=room.x, top=room.y, width=room.width, classes="story", flow_from=name)
        if place < 5 or not open_ended:
            stood["height"] = room.height
        parts.append(text(**stood) if place else text(
            span(whole[0], initial_letter=4, letter_spacing=3), span(whole[1:voiced], font_variant_caps="small-caps", letter_spacing=0.3), whole[voiced:],
            flow_into=name, font_size=makeup.size, line_height=f"{makeup.leading}px", letter_spacing=makeup.tracking, **stood, **said))
    return parts


def picture(makeup: Makeup, place, *content, **said) -> Element:
    """The whale, head down, drawn so far to the left of the gutter it rests over. What is filled is what the type keeps clear of."""
    (outline, white, black), wide, high = whale.sounding(makeup.whale, WHALE_TURN)

    def cut(pen: Graphics):
        pen.no_stroke()
        pen.fill(GROUND)
        pen.path(white)
        pen.fill(INK)
        pen.path(black)
    rest = at_rest(makeup)
    left = computed(lambda: rest - place()) if callable(place) else rest - place
    return box(canvas(cut, position="absolute", inset=0), *content, position="absolute", left=left, top=MIDDLE[1] - high / 2, width=wide, height=high, background=INK,
               border_shape=lambda w, h: outline, wrap_flow="both", shape_outside="border-box", shape_margin=makeup.standoff, **said)


# Leaning so far and with its middle there, the whale leaves both columns lines of a useful width all the way down.
WHALE_TURN = -0.2213
MIDDLE = 905.5, 506.1


def at_rest(makeup: Makeup) -> float:
    return MIDDLE[0] - whale.sounding(makeup.whale, WHALE_TURN)[1] / 2


@cache
def girth(makeup: Makeup) -> dict[int, tuple[float, float]]:
    """How far left and how far right of its own left edge the whale goes, for each eight px from its top."""
    (outline, *_), _, _ = whale.sounding(makeup.whale, WHALE_TURN)
    found, long = {}, outline.length()
    for step in range(1200):
        x, y, *_ = outline.point_at_length(long * step / 1200)
        low, high = found.get(int(y // 8), (x, x))
        found[int(y // 8)] = min(low, x), max(high, x)
    return found


def beside(makeup: Makeup, room: "Room", line, place: float) -> bool:
    """Whether the whale reaches into a column at the height of one of its lines."""
    _, wide, high = whale.sounding(makeup.whale, WHALE_TURN)
    left, top, off = at_rest(makeup) - place - room.x, room.y - MIDDLE[1] + high / 2, makeup.standoff
    return any(left + low - off < room.width and left + far + off > 0
               for step, (low, far) in girth(makeup).items() if line.top + top - off < step * 8 + 8 and step * 8 < line.bottom + top + off)


STYLESHEET = [
    rule(".story", font_family=FACE, text_align="justify", lang="en-US", initial_letter_wrap="first", tab_stops=[14],
         hanging_marks={",.;": (0, 0.6), "-": (0, 0.5), "\u201c": (0.6, 0), "\u201d": (0, 0.6)},
         justification_limits=dict(word_spacing=(0.75, 1.4), letter_spacing=(-0.01, 0.03), horizontal_scale=(0.98, 1.02))),
    rule(".spread", background=GROUND, position="relative", width=2 * PAGE, height=HIGH, font_family=FACE, color=INK),
    rule(".head", font_size=12),
]


class Column(NamedTuple):
    """What one column came to: the first character of every line it has, and how many stretches of them are too narrow."""

    starts: tuple[int, ...]
    narrow: int

    @property
    def lines(self) -> int:
        return len(self.starts)

    @property
    def start(self) -> int:
        return self.starts[0] if self.starts else -1


def rows(made) -> list[list]:
    """The lines of a text by their height, since one that a picture parts is two or three to it."""
    return [list(row) for _, row in groupby(made.lines if made else (), lambda line: round(line.top))]


def slivers(made, whole: str) -> list:
    """The stretches of a column that hold a word or little more, though its paragraph goes on, and the halves of a word that is broken over a picture."""
    found = []
    for row in rows(made):
        split = False
        for at, line in enumerate(row):
            broken = at + 1 < len(row) and whole[line.end - 1] == "\u00ad"
            if line.width < SLIVER and "\n" not in whole[line.start:line.end + 1] or broken or split:
                found.append(line)
            split = broken
    return found


def told(made, whole: str) -> Column:
    return Column(tuple(row[0].start for row in rows(made)), len(slivers(made, whole)))


@cache
def counted(makeup: Makeup, place: float = 0) -> list[Column]:
    """Every column of a makeup with the whale at a place, asked of a page of its own, and last what no column had room for."""
    tree = Tree(2 * PAGE + 400, 4000, stylesheet=STYLESHEET)
    parts = story(makeup)
    each = frames(makeup)[0].width
    rest = text(key="rest", flow_from="cetology", position="absolute", left=2 * PAGE + 100, top=0, width=each, classes="story")
    tree.render(box(picture(makeup, place), *parts, rest, position="relative", width=2 * PAGE + 400, height=4000))
    tree.lay_out()
    return [told(tree.find(key).text, words(makeup)) for key in (*range(len(parts)), "rest")]


def over(makeup: Makeup, place: float = 0) -> int:
    """How many lines of the copy have no room."""
    return counted(makeup, place)[-1].lines


def even():
    """The headline, its lines made even."""
    return layout(HEADLINE, width=MEASURE, text_wrap="balance", font_family=FACE, font_size=72, line_height="69px", letter_spacing=-1.6)


def headline() -> Element:
    return canvas(lambda pen: pen.text(even(), 0, even().baseline), position="absolute", left=OUTER, top=62, width=MEASURE, height=even().height + 10, color=INK)


def drawn_on(time) -> Element:
    """The headline, whose words are drawn on stroke by stroke one after another and then filled."""
    set_ = even()
    letters = [(at, glyph, outline, outline.length()) for at, word in enumerate(set_.words) for glyph in word
               if HEADLINE[glyph.character] != " " for outline in (set_.outline(glyph),)]
    since = computed(lambda: min(time() % ROUND, 4.0))

    def draw(pen: Graphics):
        for at, glyph, outline, long in letters:
            begun = since() - motion.stagger(at, "110ms", 0.1)
            if begun <= 0:
                continue
            with pen.state():
                pen.translate(glyph.x, glyph.y)
                pen.no_stroke()
                pen.fill(color.with_alpha(INK, motion.clamp((begun - 0.7) / 0.6)))
                pen.path(outline)
                if begun < 1.3:
                    pen.no_fill()
                    pen.stroke(RED)
                    pen.stroke_width(1.2)
                    pen.stroke_dasharray([long * motion.clamp(begun / 0.9), long], 0)
                    pen.path(outline)
    return canvas(draw, position="absolute", left=OUTER, top=62, width=MEASURE, height=set_.height + 10)


def contents() -> Element:
    """The whales by the size of the book, numbers ranged at their right in a margin that no other line enters."""
    third = frames(SET)[2]
    lines = []
    for book, whales in BOOKS:
        lines.append(span(book.upper() + "\n", font_size=9.5, letter_spacing=1.1, line_height="15px"))
        lines += [f"\t{ROMAN[number]}.\t{name}\n" for number, name in enumerate(whales)]
    lines[-1] = lines[-1].rstrip()
    top = third.y + third.height + 12
    return box(text("The whales, by the size of the book", font_style="italic", font_size=14, line_height="17px"),
               text(*lines, tab_stops=[(17, "right"), (24, "left")], text_indent="24px hanging each-line", font_size=11.25, line_height="12px"),
               position="absolute", left=third.x, top=top, width=third.width, height=FOOT - top, gap=3, border_top=(1, "solid", INK),
               padding_top=5)


def furniture(makeup: Makeup = SET) -> list[Element]:
    """What stands on the pages besides the story: running heads, folios, the standfirst, the contents and the pulled phrase."""
    right, last = PAGE + INNER, frames(SET)[5]
    small = dict(position="absolute", font_size=11, letter_spacing=0.4)
    return [
        text("MOBY-DICK; OR, THE WHALE", left=OUTER, top=30, **small),
        text("CHAPTER 32. CETOLOGY", right=OUTER, top=30, **small),
        text("148", left=OUTER, top=FOOT + 16, **{**small, "font_size": 13}), text("149", right=OUTER, top=FOOT + 16, **{**small, "font_size": 13}),
        text("In which Ishmael, some days out from land, sorts every whale there is as a printer sorts books: by the size of the sheet.",
             position="absolute", left=OUTER, top=366, width=2 * last.width + SET.gutter, font_style="italic", font_size=20, line_height="26px", text_wrap="balance"),
        *([text(PULLED, position="absolute", left=last.x, top=FOOT - SET.lines[4] * SET.leading - 3, width=last.width, font_size=27, line_height="29px",
             letter_spacing=-0.4, hanging_marks={"\u201c": (1, 0), "\u201d": (0, 1)})] if makeup.phrase else []),
        contents(),
        box(position="absolute", left=PAGE, top=0, width=1, height=HIGH, background=HAIR),
    ]


def whale_tag() -> Element:
    """The number of the part that speaks of the whale, between its flukes."""
    _, wide, _ = whale.sounding(SET.whale, WHALE_TURN)
    return kit.tag(4, position="absolute", left=wide * 0.575, top=0)


def tags() -> list[Element]:
    """The numbers of the parts of the sheet that speak of what they stand beside. That of the whale goes with it."""
    width, fifth = frames(SET)[0].width, frames(SET)[4]
    return [kit.tag(number, position="absolute", left=x, top=y) for number, x, y in (
        (6, OUTER - 24, FOOT - 22 * SET.leading + 3), (2, OUTER + width + SET.gutter, FOOT - 23 * SET.leading - 5), (3, fifth.x, FOOT + 14),
        (8, OUTER + 74, FOOT - 23 * SET.leading - 5), (7, OUTER - 24, FOOT - 21 * SET.leading + 5), (9, 2 * PAGE - OUTER + 5, FOOT - 17))]


class Seen(NamedTuple):
    """What the page shows of itself in a frame: the joins of the columns, the slivers, the lines a rule left empty at a foot, and every stretch as it is read."""

    joins: list
    slivers: list
    left_empty: list
    stretches: list
    starts: list


def spread(time, place):
    """The two pages, live, and a signal of what was seen on them. ``place`` is told where the whale is."""
    whole, held, seen = words(SET), signal(None), signal(Seen([], [], [], [], []), equals=eq)
    parts = story(SET)
    where = computed(lambda: DRAG(time() % ROUND) if held() is None else held())
    grip = [0.0, False]

    def take(event):
        event.set_pointer_capture()
        grip[:] = page.to_local(event.x, event.y)[0] + where(), False

    def move(event):
        if event.pressed:
            grip[1] = True
            held.set(max(0, min(FURTHEST, grip[0] - page.to_local(event.x, event.y)[0])))

    def let_go(event):
        # Pressed without being moved, it goes on by itself.
        if not grip[1]:
            held.set(None)
    fish = picture(SET, where, whale_tag(), on_pointer_down=take, on_pointer_move=move, on_pointer_up=let_go)

    @use_frame
    def look(_: Frame):
        place.set(where())
        joins, narrow, empty, stretches, starts = [], [], [], [], []
        for before, after in pairwise(parts):
            last, start = before.text.lines[-1], after.text.lines[0].start
            start += whole[start] == "\t"
            end = last.start + len(whole[last.start:last.end].rstrip())
            word = max(whole.rfind(" ", 0, end), whole.rfind("\t", 0, end)) + 1
            ahead = start + len(whole[start:].split(maxsplit=1)[0])
            joins.append([[(*page.to_local(spot.x, spot.y), spot.width, spot.height) for spot in part.text_rects(first, past)]
                          for part, first, past in ((before, max(word, last.start), end), (after, start, min(ahead, after.text.lines[0].end)))])
        for column, (part, room) in enumerate(zip(parts, frames(SET))):
            lines = part.text.lines
            starts.append(lines[0].start)
            stretches += [(column, line.width / room.width, beside(SET, room, line, where())) for line in lines]
            narrow += [(room.x + line.left - 2, room.y + line.top, line.width + 4, line.bottom - line.top) for line in slivers(part.text, whole)]
            if column < 5:
                empty += [(room.x, room.y + line * SET.leading - 4, room.width) for line in range(round(lines[-1].bottom / SET.leading) + 1, SET.lines[column] + 1)]
        seen.set(Seen(joins, narrow, empty, stretches, starts))

    def under(pen: Graphics):
        pen.no_stroke()
        pen.fill(ROSE)
        for spot in seen().slivers:
            pen.rect(*spot)
        for ends in seen().joins:
            for spots in ends:
                for x, y, wide, high in spots:
                    pen.rect(x - 1, y, wide + 2, high)

    def thread(pen: Graphics):
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.25)
        for x, y, wide in seen().left_empty:
            pen.line(x, y, x + wide, y)
        for (leaves, enters), room, onto in zip(seen().joins, frames(SET), frames(SET)[1:]):
            if not leaves or not enters:
                continue
            x, y, wide, high = leaves[-1]
            to, top, _, low = enters[0]
            foot = room.y + room.height + 8
            pen.path(route.through([(x + wide + 2, y + high / 2), (x + wide + 9, y + high / 2), (x + wide + 9, foot), (onto.x - 12, foot),
                                    (onto.x - 12, top + low / 2), (to - 2, top + low / 2)], corner_radius=5))
    over_all = dict(position="absolute", inset=0, pointer_events="none")
    page = box(canvas(under, **over_all), drawn_on(time), *furniture(), *tags(), canvas(thread, **over_all), fish, *parts, classes="spread")
    return page, seen
