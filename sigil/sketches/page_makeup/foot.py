"""At the foot of a column: what a paragraph may not leave alone there, and what nothing keeps from being left."""

from functools import cache

from page_makeup.passages import PASSAGES
from page_makeup.spread import FACE, INK, RED, ROSE
from sigil import Frame, Graphics, kit, on_mount, use_frame
from sigil.elements import Element, Tree, box, canvas, row, rule, span, text
from sigil.signals import computed, signal
from sigil.text import hyphenate, layout

MEASURE, WIDER, LEADING, GAP = 144, 203, 16, 14          # the two measures, px from line to line, and between two frames
KEEPS = (1, 2, 3)
ROOMS, HELD_FOR = (4, 3, 2, 1, 5), 3.4           # how many lines are left at the foot, one after another, and for how long each
ABOVE = 2                                           # lines of another paragraph over them
APART = 0.09                                        # of a line, between two stairs of the chart

BEFORE = "Therein no fairy\u2019s arm can transcend it.\n"
# Whole sentences of the chapter on the tail and of the first lowering, chosen for how many lines they come to.
PARAGRAPHS = [
    "\u201cThere go flukes!\u201d was now the cry from Tashtego; and the whales disappeared.",
    "At its utmost expansion in the full grown whale, the tail will considerably exceed twenty feet across.",
    "In no living thing are the lines of beauty more exquisitely defined than in the crescentic borders of these flukes.",
    "Scroll-wise coiled forwards beneath the body, and then rapidly sprung backwards, it is this which gives that singular darting, leaping motion to "
    "the monster when furiously swimming.",
]
CATHEDRAL = ("But I now leave my cetological System standing thus unfinished, even as the great Cathedral of Cologne was left, with the crane still standing "
             "upon the top of the uncompleted tower.\n")
CLOSE = hyphenate("God keep me from ever completing anything.")
TYPES = "As the type of the FOLIO I present the Sperm Whale; of the OCTAVO, the Grampus; of the DUODECIMO, the Porpoise.\n"
CROSSHEAD = "BOOK I. (Folio)\n"
FOLIO = ("This whale, among the English of old vaguely known as the Trumpa whale, and the Physeter whale, and the Anvil Headed whale, is the present "
         "Cachalot of the French.")

TYPE = dict(font_family=FACE, font_size=12.5, line_height=f"{LEADING}px", lang="en-US", text_align="justify")
STYLESHEET = [rule(".foot", **TYPE)]


@cache
def lines_of(words: str, width: float = MEASURE) -> int:
    return len(layout(hyphenate(words), width=width, **TYPE).lines)


def frames(name: str, *words, height, further=None, width=MEASURE, **said) -> list[Element]:
    """A story in a frame and the one after it."""
    return [text(*words, key="first", classes="foot", flow_into=name, flow_from=name, width=width, height=height, **said),
            text(key="second", classes="foot", flow_from=name, width=width, height=further or height)]


def cell(name: str, paragraph: str, keep: int, left) -> Element:
    """One paragraph that comes to a foot with so many lines left there, under one rule of how few may be left alone."""
    first, second = frames(name, BEFORE, hyphenate(paragraph), height=computed(lambda: (ABOVE + left()) * LEADING), further=lines_of(paragraph) * LEADING + 1,
                           orphans=keep, widows=keep)
    stayed, many = signal(0), lines_of(paragraph)

    @use_frame
    def look(_: Frame):
        stayed.set(sum(line.start >= len(BEFORE) for line in first.text.lines))

    def draw(pen: Graphics):
        pen.no_stroke()
        foot = (ABOVE + left()) * LEADING
        pen.fill(ROSE)
        if stayed() == 1:
            pen.rect(-3, ABOVE * LEADING, MEASURE + 6, LEADING)
        if many - stayed() == 1:
            pen.rect(MEASURE + GAP - 3, 0, MEASURE + 6, LEADING)
        # A line that the rule sent over is a line the first frame had room for.
        pen.fill(RED)
        for line in range(ABOVE + stayed(), ABOVE + min(left(), many)):
            pen.rect(0, line * LEADING + LEADING - 4, MEASURE, 1)
        pen.fill(INK)
        pen.rect(0, foot + 3, MEASURE, 1)
    field = box(canvas(draw, position="absolute", inset=0), row(first, second, gap=GAP), position="relative", width=2 * MEASURE + GAP, height="100%")

    def said():
        over = many - stayed()
        lonely = stayed() == 1 or over == 1
        return [span(f"{stayed()} + {over}" if over else "It fits", font_weight=600, color=RED if lonely else INK),
                ": alone at the foot" if stayed() == 1 else ": alone at the head" if over == 1 else
                ": it goes over whole" if stayed() == 0 else "" if not over else ": lines went over early" if stayed() < left() else ""]
    return kit.figure(kit.well(field, height=(ABOVE + max(ROOMS)) * LEADING + 24, padding=10, place="start"), text(computed(said), classes="caption"), gap=6)


@cache
def stays(paragraph: str, keep: int, left: int) -> int:
    """How many lines of a paragraph stay at a foot with so much room, asked of a page of its own."""
    tree = Tree(400, 400, stylesheet=STYLESHEET)
    tree.render(row(*frames("asked", BEFORE, hyphenate(paragraph), height=(ABOVE + left) * LEADING, orphans=keep, widows=keep), gap=GAP))
    tree.lay_out()
    return sum(line.start >= len(BEFORE) for line in tree.find("first").text.lines)


def pair(first, second, lines: int, caption: str, name: str, code: str, marks=(), parted_at: int = 0) -> Element:
    """Two frames side by side in a well, with a tint behind some lines, each as its frame and its number, or behind a word that is parted."""
    halves = signal([])

    @on_mount
    def find():
        if parted_at:
            whole, start = first.text.text, second.text.lines[0].start
            spots = first.text_rects(whole.rfind(" ", 0, start) + 1, start), second.text_rects(start, whole.index(" ", start))
            halves.set([(*field.to_local(spot.x, spot.y), spot.width, spot.height) for side in spots for spot in side])

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(ROSE)
        for frame, line in marks:
            pen.rect(frame * (WIDER + GAP) - 3, line * LEADING, WIDER + 6, LEADING)
        for x, y, wide, high in halves():
            pen.rect(x - 1, y, wide + 2, high)
        pen.fill(INK)
        pen.rect(0, lines * LEADING + 3, WIDER, 1)
        pen.rect(WIDER + GAP, lines * LEADING + 3, WIDER, 1)
    field = box(canvas(draw, position="absolute", inset=0), row(first, second, gap=GAP), position="relative", width=2 * WIDER + GAP, height="100%")
    return kit.figure(kit.well(field, height=7 * LEADING + 28, padding=10, place="start"), label=name, code=code, caption=caption)


def parted(words: str) -> int:
    """After how many lines of it, five at the least, a text has a line that ends inside a word."""
    return next(count for count, line in enumerate(layout(words, width=WIDER, **TYPE).lines, 1) if count > 3 and words[line.end - 1] == "\u00ad")


def section(time) -> Element:
    left = computed(lambda: ROOMS[int(time() / HELD_FOR) % len(ROOMS)])
    crossing = [kit.section(
        f"orphans={keep}, widows={keep}",
        kit.comparison(*(cell(f"keep {keep} {at}", paragraph, keep, left) for at, paragraph in enumerate(PARAGRAPHS))),
        minor=True, gap=8, note=("Filled to the foot", "Two at least on either side, as it is unless you say otherwise", "Three at least")[keep - 1]) for keep in KEEPS]
    longest = PARAGRAPHS[2]
    many = lines_of(longest)
    # Where two rules agree their stairs would hide each other, so each is drawn a little under the last.
    stairs = {f"{keep} and {keep}": {room: stays(longest, keep, room) - (keep - 1) * APART for room in range(1, many + 2)} for keep in KEEPS}
    follow = frames("follows", CATHEDRAL, span(CLOSE, font_style="italic"), height=7 * LEADING, width=WIDER)
    waits = [text(CATHEDRAL.strip(), classes="foot", width=WIDER, height=7 * LEADING), text(CLOSE, classes="foot", font_style="italic", width=WIDER, height=7 * LEADING)]
    over_it, under_it = lines_of(TYPES.strip(), WIDER), lines_of(PARAGRAPHS[2], WIDER)
    head = frames("head", hyphenate(TYPES), span(CROSSHEAD, font_weight=700), hyphenate(FOLIO), height=(over_it + 1) * LEADING, width=WIDER)
    running = hyphenate(PASSAGES["cetology"][4])
    broken = parted(running)
    word = frames("word", running, height=broken * LEADING, width=WIDER)
    letter = frames("letter", hyphenate(PARAGRAPHS[2]) + "\n", span("A", initial_letter=3), hyphenate(PARAGRAPHS[1])[1:], height=(under_it + 1) * LEADING, width=WIDER)
    return kit.section(
        "What may stand alone at a foot",
        *crossing,
        kit.columns(
            kit.figure(kit.chart(stairs, at=left, x=(1, many + 1), y=(-0.2, many), marked="2 and 2", curve="step-after", height=170, x_ticks=many + 1, y_ticks=tuple(range(many + 1))),
                       label=f"The paragraph of {many} lines", 
                       caption="Lines of it that stay, for each number of lines that are left. A stair under a rule lacks the treads that would part it badly. Where they agree they are drawn a little apart."),
            pair(*follow, 7, "The last block uses the room that is left.", "It follows on", "text(…, CLOSE, flow_into=…)"),
            pair(*waits, 7, "The last block waits for the next column. It takes two texts, since a text says nothing of one of its paragraphs.", "It waits", "text(…), text(CLOSE)"),
            spans=(4, 4, 4)),
        kit.section("What nothing keeps", kit.comparison(
            pair(*head, over_it + 1, "A heading may not stand at a foot without two lines of its text. This one does.", "A crosshead",
                 'span("BOOK I. (Folio)\\n", …)', [(0, over_it)]),
            pair(*letter, under_it + 1, "It needs as many lines as it is tall, and one was left. It hangs out of the column, and the rest of its lines are not let in beside it.", "An initial",
                 'span("A", initial_letter=3)', [(0, under_it)]),
            pair(*word, broken, "The last line ends inside a word, whose other half opens the next column. At the foot of a right-hand page, a reader turns the page for it.", "A word",
                 "hyphenate(…)", parted_at=broken)), minor=True, note="Three faults of a foot that no word forbids"),
        index=3, note=computed(lambda: f"Room for {left()} more under {ABOVE} lines of another paragraph. A red line is one that was left empty by the rule, and rose is a line alone"),
        code="text(…, orphans=2, widows=2)")
