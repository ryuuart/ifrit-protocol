"""One story threaded through three frames: a room with a disc in it, then two columns, at two measures.

The story is written once. Each frame shows what the one before had no room
for, so the width of the first decides which word the columns begin with, and
only the last ends in an ellipsis. Underneath, a story through two frames: a
paragraph broken wherever the first is full, beside one that keeps two lines
on either side of the break, and a closing block that follows on, beside one
that waits for the second frame.

EDIT THESE FIRST
  NARROW, WIDE — the two measures of the first frame. Further apart, and the columns begin further apart.
  DEPTH — how deep the first frame is. Shallower, and more of the story reaches the columns.
  KEPT_DEPTH — how deep the frames of the kept paragraph are. Shallower, and more of its lines go over.
"""

from sigil import kit, sketch
from sigil.elements import box, row, rule, span, text

NARROW, WIDE = 210, 320
DEPTH, COLUMN_DEPTH, INDENT = 162, 258, 16
# The room round the disc and between the columns, a hair under 9 and 24 so that one line more of each fills up.
MARGIN, GUTTER = 8.8, 23.8
KEPT_MEASURE, KEPT_DEPTH, CLOSE_DEPTH = 168, 158, 120

PAPER, INK, FAINT = "#f2f1ee", "#191b1e", "rgb(25 27 30 / 65%)"
MARK, DISC, PLATE = "#a44f28", "rgb(164 79 40 / 16%)", "rgb(255 255 255 / 60%)"

SERIF = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
SANS = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"

STORY = "\n".join((
    "A frame is not a paragraph and not a column: it is a piece of geometry a story is filled into, and a story is "
    "filled into as many of them as it is given. The first frame begins at the first word. Every frame after it begins "
    "wherever the one before it ran out of room, which is a word index and nothing more — the same number the pass "
    "before it reported as its remainder.",
    "That is the whole mechanism, and everything a reader recognises about a threaded text follows from it. Narrow the "
    "first frame and the cut moves earlier in the story, so every frame after it holds different words; widen it and "
    "the cut moves further along. Nothing re-shapes: the story is one analysed, shaped text and each frame reads the "
    "same warm word list.",
    "A frame's own geometry is its business. This one flows round a disc, and an exclusion shortens its lines exactly "
    "as it shortens any other text's, because a frame is an ordinary text leaf with an ordinary flow.",
    "Western columns are not a geometry either. Three columns of one story are three frames side by side, threaded in "
    "order — which is why the vertical writing mode keeps the word column for the thing it already meant, a line "
    "turned a quarter turn. The last frame of a chain is the only one that may cut: every frame before it overflows by "
    "design, and a marker there would say the text ended when it was only continued.",
))

OPENING = span("THE FIRST BLOCK\n", color=MARK)
LONG = ("A widow stands at the head of the next frame and an orphan at the foot of this one, so both are settled where "
        "the boundary is rather than while the lines are being chosen, and the rest is overflow.")
SHORT = "A widow stands at the head of the next frame."
CLOSE = "The last block closes the story."

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family=SANS, font_size=12, line_height=1.18),
    rule(".title", font_size=26, letter_spacing=0.2),
    rule(".lead", color=FAINT, letter_spacing=0.1),
    rule(".heading", font_size=11, color=MARK, letter_spacing=1.4),
    rule(".aside", font_size=11, color=FAINT),
    rule(".footer", font_size=9.5, color=FAINT, letter_spacing=0.2),
    rule(".figure", gap=8, min_width=300),
    rule(".label", font_size=11, color=MARK, letter_spacing=1.7),
    rule(".code", font_size=11, color=FAINT, letter_spacing=0.1, margin_bottom=4),
    rule(".plate", background=PLATE, border_radius=3, font_family=SERIF, font_size=13, line_height="normal"),
]


def chain(name: str, measure: float):
    """The story through a frame with a disc in it and then two columns, by a flow of its own name."""
    # A text has one indent and one room between paragraphs, so the heading, which has others, is a text beside it.
    disc = box(position="absolute", left=0.45 * measure, top=58, width=74, height=74, background=DISC,
               border_radius=37, wrap_flow="both", shape_outside="border-box", shape_margin=MARGIN)
    story = text(STORY, flow_into=name, flow_from=name, text_indent=f"{INDENT}px each-line", paragraph_spacing=7,
                 text_overflow="ellipsis", orphans=1, widows=1, flex_grow=1, flex_basis=0, min_height=0)

    def column():
        # A line that carries a paragraph on takes no indent, so an empty float as wide as one starts each column in.
        return box(box(float="left", width=INDENT, height=1), text(flow_from=name, height=COLUMN_DEPTH),
                   width=(measure - GUTTER) / 2)

    return box(
        box(disc, text("WHERE A STORY IS CUT", font_size=16, margin_bottom=12), story,
            classes="plate", position="relative", padding=14, width=measure + 28, height=DEPTH + 28),
        row(column(), column(), classes="plate", padding=14, gap=GUTTER, width=measure + 28),
        gap=12)


def pair(first, second, depth: float):
    """Two texts on plates side by side, both ``depth`` deep."""
    return row((box(words, classes="plate", padding=12, width=KEPT_MEASURE + 24, height=depth + 24)
                for words in (first, second)), gap=16)


def threaded(name: str, *words, depth: float, lines: int = 1):
    """A story through two frames that leaves ``lines`` of a paragraph at least on either side of the break."""
    return pair(text(*words, flow_into=name, flow_from=name, paragraph_spacing=6, orphans=lines, widows=lines,
                     height=depth),
                text(flow_from=name, height=depth), depth)


@sketch(size=(1180, 1260), capture_at=0.4)
class ThreadedStory:
    def setup(self):
        return box(
            box(text("One story, three frames", classes="title"),
                text("Change the first frame's width. The same story continues from a different word in each column.",
                     classes="lead"),
                position="absolute", left=56, top=42, gap=5),
            row(kit.figure(chain("narrow", NARROW), label="NARROW FIRST FRAME",
                           code="Less fits before the columns.\nThey continue earlier in the story."),
                kit.figure(chain("wide", WIDE), label="WIDE FIRST FRAME",
                           code="More fits before the columns.\nThey continue later in the story."),
                position="absolute", left=56, top=128, gap=44),
            box(text("READ THE CONTINUATION", classes="heading"),
                text("Start at the top frame, then read down the left column and down the right. Each frame receives "
                     "the words its predecessor could not hold."),
                text("Compare the first word below each upper frame. The wider frame holds more of the opening, so its "
                     "continuation begins later."),
                text("Only the last column has an ellipsis. An intermediate frame continues; it does not end the "
                     "story.", classes="aside"),
                position="absolute", left=850, top=128, width=246, gap=14),
            box(text("KEEPS AT THE CUT", classes="heading"),
                row(kit.figure(threaded("free", OPENING, LONG, "\n", CLOSE, depth=KEPT_DEPTH),
                               label="FILL TO THE FOOT", code="No keep options."),
                    kit.figure(threaded("kept", OPENING, LONG, "\n", CLOSE, depth=KEPT_DEPTH, lines=2),
                               label="CARRY A PAIR", code="widows=2 · orphans=2"), gap=44),
                row(kit.figure(threaded("follows", OPENING, SHORT, "\n", CLOSE, depth=CLOSE_DEPTH),
                               label="CONTINUE IN PLACE", code="A shorter story; the close uses the room left."),
                    kit.figure(pair(text(OPENING, SHORT, paragraph_spacing=6), text(CLOSE), CLOSE_DEPTH),
                               label="START A NEW FRAME", code="The close starts in the next frame."),
                    gap=44),
                position="absolute", left=56, top=720, gap=22),
            text("a Western column is a FRAME; the vertical writing mode keeps the word for the thing it already meant",
                 classes="footer", position="absolute", left=56, top=1228),
            stylesheet=STYLESHEET)
