"""Text that is asked how it is set: a marker behind a phrase, ink for the ground it is on, a box that opens to its words.

The words are set anew in every frame, as a stone drifts through them or their room is made
wider. Where a phrase then is, how many lines there are and how tall they would be is asked
of the text itself, after what was written before, so what is put there is right in that
picture.

EDIT THESE FIRST
  STORY — the words.
  MARKED — the phrases in it that are marked.
"""

from math import sin, tau
from operator import eq

from sigil import Frame, Graphics, kit, sketch, use_frame
from sigil.elements import Element, box, canvas, rule, text
from sigil.signals import signal

PALETTE = kit.PALETTE

STORY = (
    "A frame is not a paragraph and not a column. It is a room, and a text is poured into as many rooms as it is "
    "given. The first begins at the first word, and each one after it begins at the word the one before had no room "
    "for. Nothing is copied from one to the next: the words are written once, and where one room ends and another "
    "begins is found again whenever a room is made wider or shorter, or a stone is put down in it. A line that meets "
    "the stone stops short of it, or parts and goes on at its other side. The last room is as tall as what is left."
)
MARKED = ["a text is poured into as many rooms", "a stone is put down in it"]

STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", background=PALETTE.background),
    rule(".body", font_size=12, line_height=1.45, color=PALETTE.ash),
    rule(".stone", background=PALETTE.warm, border_radius="999px", width=84, height=84),
    rule(".frame", background=PALETTE.cell, padding=10),
    rule(".field", width="100%", position="relative"),
    rule(".marker", position="absolute", background=PALETTE.rule, border_radius=3),
    rule(".card", background=PALETTE.cell, padding=14, height=84, flex_grow=1, transition="background 1.6s ease-in-out"),
    rule(".card.lit", background=PALETTE.warm),
    rule(".ring", border=(14, "solid", PALETTE.cell), border_radius="999px", width=84, height=84, flex_shrink=0),
]


def marked(words: Element, *beside: Element) -> Element:
    """The words over a marker behind each phrase, one for each line that a phrase is on."""
    markers = [box(classes="marker") for _ in range(4 * len(MARKED))]
    field = box(markers, words, *beside, classes="field")

    @use_frame
    def mark(frame: Frame):
        spots = [spot for phrase in MARKED
                 for spot in words.text_rects(STORY.index(phrase), STORY.index(phrase) + len(phrase))]
        for index, marker in enumerate(markers):
            marker.display = "block" if index < len(spots) else "none"
            if index < len(spots):
                spot = spots[index]
                marker.left, marker.top = field.to_local(spot.x - 3, spot.y)
                marker.width, marker.height = spot.width + 6, spot.height

    return field


@sketch(size=(1200, 720), capture_at=2.6)
def flowing_text():
    stone = box(classes="stone", position="absolute", top=60, wrap_flow="both", shape_outside="border-box", shape_margin=8)

    @use_frame
    def drift(frame: Frame):
        stone.left = 20 + 100 * (1 + sin(frame.time * tau / 8))

    # A card that is on its way to another colour, and what takes the one it has come to.
    name = text("The ink is the darker or the lighter one, whichever is read.", font_size=12, line_height=1.45)
    card, ring = box(name, classes="card"), box(classes="ring")
    said = text("", classes="body")

    @use_frame
    def follow(frame: Frame):
        card.classes = "card lit" if frame.time % 6 > 1.8 else "card"
        look = card.computed_style
        red, green, blue, _ = look.background
        name.color = PALETTE.background if red + green + blue > 1.2 else PALETTE.foreground
        ring.border_color = look.background
        said.content = f"red {red:.2f}, green {green:.2f}, blue {blue:.2f}"

    # A box that opens to the height its words want.
    inside = text(STORY, classes="body")
    lid = box(inside, classes="frame", overflow="hidden", width="100%")
    tall = text("", classes="body")

    @use_frame
    def unfold(frame: Frame):
        _, height = inside.measure(lid.place.inner.width)
        lid.height = 20 + 18 + (height - 18) * (0.5 + 0.5 * sin(frame.time * tau / 8))
        tall.content = f"open to {lid.place.inner.height:.0f} of {height:.0f} units"

    # The lines of a text whose room is made wider and narrower.
    ruled = text(STORY, classes="body", margin_left=30)
    lines = signal([], equals=eq)  # drawn again only where a line is another

    @use_frame
    def count(frame: Frame):
        ruled.width = 370 + 100 * sin(frame.time * tau / 8)
        lines.set(ruled.text.lines)

    def rules(pen: Graphics):
        pen.stroke_width(1)
        for number, line in enumerate(lines(), start=1):
            pen.stroke(PALETTE.rule)
            pen.line(30, line.baseline + 3, 30 + line.width, line.baseline + 3)
            pen.no_stroke()
            pen.fill(PALETTE.warm)
            pen.text(f"{number:02}", 0, line.baseline, font_family=kit.MONO, font_size=10)

    return kit.stage(
        kit.comparison(
            kit.figure(marked(text(STORY, classes="body"), stone), label="A marker behind a phrase",
                       code="words.text_rects(start, end)", caption="One for each line the phrase is on, wherever it breaks."),
            kit.figure(box(card, ring, flex_direction="row", gap=12, width="100%"), said, label="The colour a card has come to",
                       code="ring.border_color = card.computed_style.background",
                       caption="A rule states it and a transition is on its way there."),
            kit.figure(box(lid, tall, gap=8, height=222, width="100%"), label="As tall as its words", code="inside.measure(width)",
                       caption="How tall they would be is asked, and opened to."),
        ),
        kit.comparison(
            kit.figure(marked(text(STORY, classes="body", column_count=3, column_gap=24,
                                   column_rule=(1, PALETTE.rule), width="100%")),
                       label="In columns", code="words.text_rects(start, end)",
                       caption="From the foot of one column to the head of the next."),
            kit.figure(box(canvas(rules, position="absolute", inset=0), ruled, classes="field"),
                       label="Line by line", code="words.text.lines", caption="Each by its number and its width."),
            grid_template_columns="1fr 1fr",
        ),
        title="Flowing text", subtitle="One paragraph, and what follows how it is set", stylesheet=STYLESHEET)
