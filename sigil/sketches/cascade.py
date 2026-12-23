"""What flows down a tree: one card whose number, outline and square all take their colour from the card.

The card states a type and an ink, and what is in it states only what it
changes. A third of a second in, the card's ink turns from warm to cool
and all that inherits it eases over together. Under it words take the
ink of the box they are put in, a swatch takes the accent nearest it,
and two drawings stand side by side, one drawn afresh in every frame and
one that keeps its pixels.

EDIT THESE FIRST
  WARM, COOL — the card's ink before the change and after it.
  SWITCH_AT, FADE — when the ink changes, and how it gets there.
  SHEET — the type each class of text is set in.
"""

from math import cos, sin

from sigil import Graphics, kit, sketch
from sigil.color import with_alpha
from sigil.compositor import layer, previous, solid, stack
from sigil.elements import Tree, box, image, paint, row, rule, span, text

PALE = (0.90, 0.93, 0.97)
TEAL = (0.38, 0.85, 0.80)
WARM = (1.00, 0.67, 0.28)
COOL = (0.44, 0.64, 1.00)
UNBOUND = (0.42, 0.45, 0.52)
PANEL = (0.05, 0.07, 0.10)
SWITCH_AT = 0.30
FADE = "900ms quad-out"
WIDTH, HEIGHT = 501, 178
SANS = "SF Pro Text, system-ui"

SHEET = [
    kit.sheet(plain=True),
    rule(":root", family=SANS, size=11, line_height=1.18),
    rule(".header", gap=8),
    rule(".title", line_height="normal", letter_spacing=-0.4),
    rule(".comparison", gap=18),
    rule(".label", ink=kit.PALETTE.ink),
    rule(".eyebrow", ink=kit.PALETTE.ink),
    rule(".output", family=SANS, letter_spacing=0.5),
]
CARD = [
    rule(".label", letter_spacing=1.3),
    rule(".number", size=48, letter_spacing=-0.6),
    rule(".panel", fill=PANEL, padding=12, border_width=0, border_radius=0),
]


def inked(graphics, placed):
    """Fills an element with the ink it inherits."""
    paint.fill(placed.ink)(graphics, placed)


def property_row(words, accent):
    return row(box(width=24, height=24, paint=inked), text(words), classes="panel", ink=accent, gap=12,
               align_items="center")


def relative(size):
    return box(text("1 em"), size=size, padding="1em", fill=PANEL)


def card(ink):
    return kit.well(
        text("FLOW THROUGH A TREE", classes="label"),
        row(text("18.4", classes="number"),
            box(text("units / second", size=16), text("same inherited ink"), gap=5),
            box(flex_grow=1),
            box(width=42, height=42, stroke="currentcolor", stroke_width=1.5),
            box(width=42, height=42, paint=inked),
            gap=18, align_items="center"),
        text("The base inherits. ", span("This run changes only color. ", ink=TEAL),
             span("A whole style stands alone.", family="Helvetica", size=12, ink=PALE)),
        row(property_row("Parent accent", TEAL), property_row("Nearer override", WARM), gap=22),
        row(relative(9), relative(17), text("1.5 em of 14 px", size="1.5em"), gap=20, align_items="center"),
        width=660, height=328, padding=24, gap=18, size=14, ink=ink, transition=FADE, sheet=CARD)


def reading():
    values = {"Base type": "14 px", "Figure class": "48 px", "Parent ink": "warm → cool", "Transition": "900 ms",
              "Gutter property": "12 px", "Relative type": "21 px"}
    lines = [part for name, value in values.items()
             for part in (box(height=1, fill=kit.PALETTE.rule), kit.output({name: value}))]
    return kit.well(
        text("WHAT THE CARD INHERITS", classes="eyebrow"),
        box(lines[1:], gap=5),
        text("Watch the number, outline and filled square ease together. Their color comes from one ancestor.",
             classes="caption"),
        width=332, height=328, padding=22, gap=24)


def adoption():
    built_first = box(text("Built before its parent"), text("Adopted into this tree"), gap=12)
    swatch = box(width=38, height=38, fill=WARM)
    return kit.well(
        built_first,
        row(swatch, text("The figure color is read where it lands.", size=13), gap=14, align_items="center"),
        height=152, padding=24, gap=22, size=15, ink=TEAL)


def nesting():
    def line(words, accent=UNBOUND):
        return row(box(width=36, height=22, margin=3, fill=accent), text(words), gap=16, align_items="center")

    return kit.well(
        line("No binding: the component's default"),
        line("An outer property reaches through four boxes", TEAL),
        line("An inner property shadows the outer value", WARM),
        height=152, padding=20, gap=10, size=14, ink=PALE)


def scopes(pen, placed):
    """Draws in the ink and the type of the element it stands in, but for one state of its own."""
    pen.no_stroke()
    pen.fill(placed.ink)
    pen.text_style(family=placed.inherited["family"], size=placed.inherited["size"])
    pen.circle(48, 48, 38)
    pen.text("The node supplies ink and type", 84, 53)
    with pen.state():
        pen.fill(WARM)
        pen.circle(48, 120, 38)
        pen.text("A push / pop gives one local scope", 84, 125)
    pen.circle(455, 120, 24)


@sketch(size=(1100, 1150), capture_at=0.70)
class Cascade:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.dot = Graphics(WIDTH, HEIGHT)

    def trail(self):
        angle = self.context.clock.time * 3
        self.dot.clear()
        self.dot.no_stroke()
        self.dot.fill(TEAL)
        self.dot.circle(WIDTH / 2 + cos(angle) * 58, HEIGHT / 2 + sin(angle) * 58, 16)
        return stack(previous(), solid(with_alpha(PANEL, 14 / 255)), self.dot)

    def draw(self):
        self.tree.render(kit.stage(
            row(card(WARM if self.context.clock.time < SWITCH_AT else COOL), reading(), gap=28),
            kit.comparison(
                kit.figure(adoption(), label="THE TREE CARRIES THE INK", code="Build first, adopt later",
                           caption="The words take their new parent's ink, and the swatch the figure color its new "
                                   "parent sets."),
                kit.figure(nesting(), label="THE NEAREST PROPERTY WINS", code="Element::var",
                           caption="A property set above reaches every box under it; one set nearer shadows it."),
            ),
            kit.comparison(
                kit.figure(box(height=HEIGHT, fill=PANEL, size=14, ink=TEAL, paint=[paint.box, scopes]),
                           label="DRAW AGAIN", code="compose::pen",
                           caption="Fresh shapes inherit the node's type and ink; the final dot shows the restored "
                                   "scope."),
                kit.figure(image(self.trail(), height=HEIGHT), label="KEEP THE PIXELS", code="compose::graphics",
                           caption="A translucent ground leaves a trail. This same retained surface survives the "
                                   "card's color update."),
            ),
            title="What flows through a composition",
            subtitle="One card, one parent voice · local declarations change only the fields they name",
            footer="Type, ink, classes and properties resolve through the mounted tree, wherever the code that built "
                   "a node ran.",
            ruled=True,
        ))
        # A still draws the frames before it only when the composition of the whole frame reads the last one, and
        # the trail, read inside the tree, needs every one of them.
        return stack(self.tree, layer(previous(), opacity=0))
